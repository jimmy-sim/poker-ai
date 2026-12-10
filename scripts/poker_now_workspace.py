"""Localhost review of one manually selected Poker Now image; no move advice."""

from __future__ import annotations

import argparse
import copy
import json
import os
import re
import secrets
import stat
import subprocess
import tempfile
import threading
import webbrowser
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, cast
from urllib.parse import parse_qs, unquote, urlsplit
from uuid import uuid4

from poker_now_reader import (
    DEFAULT_OUTPUT_DIR,
    Field,
    Seat,
    TableState,
    apply_edit,
    parse_observations,
    save_json,
    validate_state,
)

MAX_IMAGE_BYTES = 15_000_000
MAX_JSON_BYTES = 64_000
MAX_SAVED_BYTES = 2_000_000
STATE_NAME = re.compile(r"table-state-[0-9]{8}-[0-9]{6}-[a-f0-9]{32}\.json\Z")
IMAGE_NAME = re.compile(r"image-[a-f0-9]{32}\.(?:png|jpg)\Z")
ALLOWED_EDIT = re.compile(
    r"(?:game_type|street|board|pot|small_blind|big_blind|ante|dealer|"
    r"unassociated_cards|seat\.[1-9][0-9]*\.(?:label|stack|status|cards))\Z"
)


def image_kind(data: bytes) -> tuple[str, str]:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png", "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg", "image/jpeg"
    raise ValueError("Select a PNG or JPEG screenshot")


def _field(raw: object) -> Field:
    if not isinstance(raw, dict):
        raise ValueError("saved field is malformed")
    value = raw.get("value")
    if value is not None and (
        isinstance(value, bool) or not isinstance(value, (str, int))
    ):
        raise ValueError("saved field value is malformed")
    source, text, note = raw.get("source"), raw.get("raw"), raw.get("note")
    if not isinstance(source, str) or any(
        item is not None and not isinstance(item, str) for item in (text, note)
    ):
        raise ValueError("saved field provenance is malformed")
    return Field(value, source, text, note)


def state_from_dict(raw: object) -> TableState:
    """Load reader dataclasses without OCR or trusting JSON types."""
    if not isinstance(raw, dict):
        raise ValueError("saved state is malformed")
    try:
        board_raw, seats_raw = raw["board"], raw["seats"]
        unassociated_raw, notes = raw["unassociated_cards"], raw["notes"]
        if not all(
            isinstance(items, list)
            for items in (board_raw, seats_raw, unassociated_raw, notes)
        ):
            raise ValueError("saved state lists are malformed")
        seats: list[Seat] = []
        for entry in seats_raw:
            if not isinstance(entry, dict) or not isinstance(
                entry.get("occupied"), bool
            ):
                raise ValueError("saved seat is malformed")
            cards = entry["visible_cards"]
            if not isinstance(cards, list):
                raise ValueError("saved seat cards are malformed")
            x, y = entry["x"], entry["y"]
            if (
                isinstance(x, bool)
                or isinstance(y, bool)
                or not isinstance(x, (int, float))
                or not isinstance(y, (int, float))
            ):
                raise ValueError("saved seat coordinates are malformed")
            seats.append(
                Seat(
                    entry["occupied"],
                    _field(entry["label"]),
                    _field(entry["stack"]),
                    _field(entry["hand_status"]),
                    [_field(item) for item in cards],
                    float(x),
                    float(y),
                )
            )
        if not all(isinstance(note, str) for note in notes):
            raise ValueError("saved notes are malformed")
        return TableState(
            _field(raw["game_type"]),
            _field(raw["street"]),
            [_field(item) for item in board_raw],
            _field(raw["pot"]),
            _field(raw["small_blind"]),
            _field(raw["big_blind"]),
            _field(raw["ante"]),
            seats,
            _field(raw["dealer"]),
            _field(raw["action_status"]),
            [_field(item) for item in unassociated_raw],
            list(notes),
        )
    except (KeyError, TypeError) as error:
        raise ValueError("saved state is missing required fields") from error


def validate_review(
    state: TableState, user_seat: int | None, folded: bool | None, turn_owner: str
) -> None:
    validate_state(state)
    if user_seat is not None and not 1 <= user_seat <= len(state.seats):
        raise ValueError("choose a listed user seat or unknown")
    if turn_owner not in ("unknown", "user", "other"):
        raise ValueError("turn status must be unknown, user, or another player")
    if (
        isinstance(state.small_blind.value, int)
        and isinstance(state.big_blind.value, int)
        and state.small_blind.value > state.big_blind.value
    ):
        raise ValueError("small blind cannot exceed big blind")
    if folded is True and turn_owner == "user":
        raise ValueError("a folded user cannot also be acting")
    if turn_owner == "user" and user_seat is None:
        raise ValueError("identify your seat before reporting that you are acting")
    if user_seat is not None:
        status = state.seats[user_seat - 1].hand_status.value
        if folded is False and status == "folded":
            raise ValueError(
                "your selected seat is marked folded; correct the seat or report"
            )
        if turn_owner == "user" and status == "folded":
            raise ValueError("a folded seat cannot be acting")
    for seat in state.seats:
        if seat.hand_status.value not in (None, "folded", "in hand"):
            raise ValueError("seat status must be folded, in hand, or unknown")
    dealer = state.dealer.value
    if dealer is not None and (
        not isinstance(dealer, str)
        or not re.fullmatch(r"seat [1-9][0-9]*", dealer)
        or int(dealer.split()[1]) > len(state.seats)
    ):
        raise ValueError("dealer must be a listed seat number or unknown")
    all_cards = state.board + state.unassociated_cards
    all_cards += [card for seat in state.seats for card in seat.visible_cards]
    for card in all_cards:
        if card.value is not None and (
            not isinstance(card.value, str)
            or not re.fullmatch(r"[2-9TJQKA][cdhs?]|\?[cdhs]", card.value)
        ):
            raise ValueError("visible card has an invalid rank or suit")
    known = [
        card.value
        for card in all_cards
        if isinstance(card.value, str) and "?" not in card.value
    ]
    if len(known) != len(set(known)):
        raise ValueError("duplicate visible card, including unassociated cards")


def _read_regular(path: Path, limit: int) -> bytes:
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    with os.fdopen(descriptor, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
            raise ValueError("saved file is not a supported regular file")
        data = stream.read(limit + 1)
        if len(data) > limit:
            raise ValueError("saved file exceeds its local size limit")
        return data


def _write_private(path: Path, data: bytes) -> None:
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


@dataclass
class Draft:
    observed: TableState
    base: TableState
    corrections: list[dict[str, str]]
    supplied: dict[str, object]
    image: bytes | None
    image_name: str | None
    image_kind: str | None


class Workspace:
    def __init__(
        self,
        vision_binary: Path,
        state_dir: Path = DEFAULT_OUTPUT_DIR,
        recognizer: Callable[[bytes, str], Mapping[str, Any]] | None = None,
    ) -> None:
        self.vision_binary = vision_binary
        self.state_dir = state_dir
        self.recognizer = recognizer
        self.token = secrets.token_urlsafe(32)
        self.drafts: dict[str, Draft] = {}
        self.lock = threading.Lock()

    def _recognize(self, data: bytes, suffix: str) -> Mapping[str, Any]:
        if self.recognizer is not None:
            return self.recognizer(data, suffix)
        if not self.vision_binary.is_file():
            raise ValueError("local Apple Vision helper is unavailable")
        with tempfile.NamedTemporaryFile(suffix=suffix) as image_file:
            os.chmod(image_file.name, 0o600)
            image_file.write(data)
            image_file.flush()
            try:
                result = subprocess.run(
                    [str(self.vision_binary), image_file.name],
                    capture_output=True,
                    text=True,
                    check=True,
                    timeout=90,
                )
            except subprocess.TimeoutExpired as error:
                raise ValueError(
                    "local recognition exceeded its 90-second limit"
                ) from error
            except subprocess.CalledProcessError as error:
                raise ValueError(
                    "local Apple Vision could not read this image"
                ) from error
        try:
            parsed = json.loads(result.stdout)
        except json.JSONDecodeError as error:
            raise ValueError(
                "local recognition returned malformed observations"
            ) from error
        if not isinstance(parsed, dict):
            raise ValueError("local recognition returned malformed observations")
        return cast(dict[str, Any], parsed)

    def import_image(self, data: bytes, name: str) -> dict[str, object]:
        if not data or len(data) > MAX_IMAGE_BYTES:
            raise ValueError("image must be nonempty and at most 15 MB")
        suffix, _ = image_kind(data)
        observations = self._recognize(data, suffix)
        try:
            state = parse_observations(observations)
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError("recognition observations are malformed") from error
        draft_id = secrets.token_hex(16)
        draft = Draft(
            copy.deepcopy(state),
            copy.deepcopy(state),
            [],
            {},
            data,
            Path(name).name[:200],
            suffix,
        )
        with self.lock:
            self.drafts[draft_id] = draft
        return {
            "draft_id": draft_id,
            "state": asdict(state),
            "supplied": {},
            "image_available": True,
            "image_name": draft.image_name,
        }

    def _state_path(self, name: str) -> Path:
        if not STATE_NAME.fullmatch(name):
            raise ValueError("invalid saved-state name")
        return self.state_dir / name

    def list_states(self) -> list[str]:
        if not self.state_dir.exists():
            return []
        names = [
            path.name
            for path in self.state_dir.iterdir()
            if STATE_NAME.fullmatch(path.name)
            and path.is_file()
            and not path.is_symlink()
        ]
        return sorted(names, reverse=True)[:100]

    def open_state(self, name: str) -> dict[str, object]:
        path = self._state_path(name)
        payload = json.loads(_read_regular(path, MAX_SAVED_BYTES))
        if not isinstance(payload, dict) or payload.get("schema") != 1:
            raise ValueError("saved state has an unsupported schema")
        observed = state_from_dict(payload.get("observed"))
        confirmed = state_from_dict(payload.get("confirmed"))
        supplied = payload.get("user_supplied")
        corrections = payload.get("corrections")
        if (
            not isinstance(supplied, dict)
            or not isinstance(corrections, list)
            or any(
                not isinstance(item, dict)
                or not isinstance(item.get("field"), str)
                or not isinstance(item.get("value"), str)
                for item in corrections
            )
        ):
            raise ValueError("saved provenance is malformed")
        user_seat = supplied.get("user_seat")
        folded = supplied.get("already_folded")
        turn_owner = supplied.get("turn_owner", "unknown")
        if user_seat is not None and (
            isinstance(user_seat, bool) or not isinstance(user_seat, int)
        ):
            raise ValueError("saved user seat is malformed")
        if folded is not None and not isinstance(folded, bool):
            raise ValueError("saved folded report is malformed")
        if not isinstance(turn_owner, str):
            raise ValueError("saved turn report is malformed")
        validate_review(confirmed, user_seat, folded, turn_owner)
        image_bytes: bytes | None = None
        image_kind_name: str | None = None
        image_info = payload.get("image")
        if image_info is not None:
            if not isinstance(image_info, dict):
                raise ValueError("saved image metadata is malformed")
            image_label = image_info.get("name")
            if image_label is not None and not isinstance(image_label, str):
                raise ValueError("saved image name is malformed")
            copy_name = image_info.get("copy")
            if copy_name is not None:
                if not isinstance(copy_name, str) or not IMAGE_NAME.fullmatch(
                    copy_name
                ):
                    raise ValueError("saved image reference is malformed")
                try:
                    image_bytes = _read_regular(
                        self.state_dir / copy_name, MAX_IMAGE_BYTES
                    )
                    image_kind_name, _ = image_kind(image_bytes)
                except (OSError, ValueError):
                    image_bytes = None
        draft_id = secrets.token_hex(16)
        draft = Draft(
            observed,
            confirmed,
            cast(list[dict[str, str]], corrections),
            cast(dict[str, object], supplied),
            image_bytes,
            cast(str | None, image_info.get("name"))
            if isinstance(image_info, dict)
            else None,
            image_kind_name,
        )
        with self.lock:
            self.drafts[draft_id] = draft
        return {
            "draft_id": draft_id,
            "state": asdict(confirmed),
            "observed": asdict(observed),
            "supplied": supplied,
            "corrections": corrections,
            "image_available": image_bytes is not None,
            "image_retained": image_bytes is not None
            and isinstance(image_info, dict)
            and image_info.get("copy") is not None,
            "image_name": draft.image_name,
            "image_missing": isinstance(image_info, dict)
            and image_info.get("copy") is not None
            and image_bytes is None,
        }

    def draft_image(self, draft_id: str) -> tuple[bytes, str]:
        with self.lock:
            draft = self.drafts.get(draft_id)
        if draft is None or draft.image is None or draft.image_kind is None:
            raise FileNotFoundError(
                "saved image is unavailable; state remains editable"
            )
        return draft.image, image_kind(draft.image)[1]

    def save(self, request: Mapping[str, Any]) -> dict[str, object]:
        draft_id = request.get("draft_id")
        if not isinstance(draft_id, str):
            raise ValueError("no imported or reopened state is selected")
        with self.lock:
            draft = self.drafts.get(draft_id)
        if draft is None:
            raise ValueError("draft expired; reopen the saved state or import again")
        changes = request.get("edits")
        if not isinstance(changes, list) or len(changes) > 100:
            raise ValueError("corrections are malformed")
        state = copy.deepcopy(draft.base)
        corrections = list(draft.corrections)
        for entry in changes:
            if (
                not isinstance(entry, dict)
                or not isinstance(entry.get("field"), str)
                or not isinstance(entry.get("value"), str)
            ):
                raise ValueError("correction is malformed")
            path, value = entry["field"], entry["value"].strip()
            if not ALLOWED_EDIT.fullmatch(path) or len(value) > 200:
                raise ValueError("correction field or value is unsupported")
            if path == "unassociated_cards":
                state.unassociated_cards = (
                    []
                    if value == "?"
                    else [Field(card, "user_correction") for card in value.split()]
                )
            else:
                apply_edit(state, path, value)
            corrections.append({"field": path, "value": value})
        user_seat, folded, turn_owner = (
            request.get("user_seat"),
            request.get("already_folded"),
            request.get("turn_owner"),
        )
        if user_seat is not None and (
            isinstance(user_seat, bool) or not isinstance(user_seat, int)
        ):
            raise ValueError("user seat must be a listed number or unknown")
        if folded is not None and not isinstance(folded, bool):
            raise ValueError("folded report must be yes, no, or unknown")
        if not isinstance(turn_owner, str):
            raise ValueError("turn report is malformed")
        if folded is True:
            if user_seat is not None:
                status = (
                    state.seats[user_seat - 1].hand_status.value
                    if 1 <= user_seat <= len(state.seats)
                    else None
                )
                if status not in (None, "folded"):
                    raise ValueError("selected seat conflicts with your folded report")
                if 1 <= user_seat <= len(state.seats):
                    state.seats[user_seat - 1].hand_status = Field(
                        "folded", "user_report"
                    )
            state.action_status = Field("No current action needed", "user_report")
        elif turn_owner == "user":
            state.action_status = Field("User to act (user report)", "user_report")
        elif turn_owner == "other":
            state.action_status = Field(
                "Another player to act (user report)", "user_report"
            )
        else:
            state.action_status = Field(
                None,
                "unknown",
                note="action controls do not establish whose turn it is",
            )
        validate_review(state, user_seat, folded, turn_owner)
        keep_image = request.get("retain_image")
        if not isinstance(keep_image, bool):
            raise ValueError("image retention choice is required")
        if keep_image and (draft.image is None or draft.image_kind is None):
            raise ValueError("the original image is unavailable; save without a copy")
        self.state_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        stem = f"table-state-{datetime.now():%Y%m%d-%H%M%S}-{uuid4().hex}"
        destination = self.state_dir / f"{stem}.json"
        image_copy: str | None = None
        if keep_image and draft.image is not None and draft.image_kind is not None:
            image_copy = f"image-{uuid4().hex}{draft.image_kind}"
            _write_private(self.state_dir / image_copy, draft.image)
        supplied: dict[str, object] = {
            "user_seat": user_seat,
            "already_folded": folded,
            "already_folded_source": "user_report" if folded is not None else "unknown",
            "turn_owner": turn_owner,
            "turn_owner_source": "user_report"
            if turn_owner != "unknown"
            else "unknown",
        }
        payload = {
            "schema": 1,
            "observed": asdict(draft.observed),
            "user_supplied": supplied,
            "corrections": corrections,
            "confirmed": asdict(state),
            "image": {"name": draft.image_name, "copy": image_copy},
        }
        try:
            save_json(payload, destination)
        except OSError:
            destination.unlink(missing_ok=True)
            if image_copy is not None:
                (self.state_dir / image_copy).unlink(missing_ok=True)
            raise
        with self.lock:
            self.drafts[draft_id] = Draft(
                draft.observed,
                state,
                corrections,
                supplied,
                draft.image,
                draft.image_name,
                draft.image_kind,
            )
        return {
            "name": destination.name,
            "path": str(destination),
            "state": asdict(state),
            "supplied": supplied,
            "corrections": corrections,
            "image_retained": image_copy is not None,
        }


class ReviewServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, workspace: Workspace) -> None:
        super().__init__(("127.0.0.1", 0), ReviewHandler)
        self.workspace = workspace


class ReviewHandler(BaseHTTPRequestHandler):
    server: ReviewServer

    def log_message(self, format: str, *args: object) -> None:
        """Do not log screenshot names, labels or request content."""

    def _send(self, status: HTTPStatus, body: bytes, kind: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if kind.startswith("text/html"):
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; img-src 'self' blob:; style-src 'self'; "
                "script-src 'self'; connect-src 'self'; base-uri 'none'; "
                "form-action 'none'",
            )
        self.end_headers()
        self.wfile.write(body)

    def _json(
        self, status: HTTPStatus, payload: Mapping[str, object] | list[str]
    ) -> None:
        self._send(
            status,
            json.dumps(payload).encode("utf-8"),
            "application/json; charset=utf-8",
        )

    def _guard(self, api: bool) -> None:
        expected = f"127.0.0.1:{self.server.server_port}"
        if self.headers.get("Host") != expected:
            raise PermissionError("request must target this local workspace")
        origin = self.headers.get("Origin")
        if origin is not None and origin != f"http://{expected}":
            raise PermissionError("cross-origin requests are not allowed")
        if api and not secrets.compare_digest(
            self.headers.get("X-Review-Token", ""), self.server.workspace.token
        ):
            raise PermissionError("local workspace token is missing")

    def _body(self, limit: int) -> bytes:
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError as error:
            raise ValueError("request length is required") from error
        if length < 1 or length > limit:
            raise ValueError("request is empty or exceeds the local size limit")
        body = self.rfile.read(length)
        if len(body) != length:
            raise ValueError("request ended before all bytes arrived")
        return body

    def _dispatch(self, post: bool) -> None:
        path = urlsplit(self.path)
        api = path.path.startswith("/api/")
        self._guard(api)
        app = self.server.workspace
        if not post and path.path == "/":
            page = Path(__file__).with_name("poker_now_workspace.html").read_text()
            self._send(
                HTTPStatus.OK,
                page.replace("__REVIEW_TOKEN__", app.token).encode(),
                "text/html; charset=utf-8",
            )
        elif not post and path.path == "/workspace.js":
            script = Path(__file__).with_name("poker_now_workspace.js").read_bytes()
            self._send(HTTPStatus.OK, script, "text/javascript; charset=utf-8")
        elif not post and path.path == "/workspace.css":
            style = Path(__file__).with_name("poker_now_workspace.css").read_bytes()
            self._send(HTTPStatus.OK, style, "text/css; charset=utf-8")
        elif not post and path.path == "/api/list":
            self._json(HTTPStatus.OK, {"names": app.list_states()})
        elif not post and path.path == "/api/open":
            name = parse_qs(path.query).get("name", [""])[0]
            self._json(HTTPStatus.OK, app.open_state(name))
        elif not post and path.path == "/api/image":
            draft_id = parse_qs(path.query).get("draft", [""])[0]
            image, kind = app.draft_image(draft_id)
            self._send(HTTPStatus.OK, image, kind)
        elif post and path.path == "/api/import":
            data = self._body(MAX_IMAGE_BYTES)
            name = unquote(self.headers.get("X-Image-Name", "selected image"))
            self._json(HTTPStatus.OK, app.import_image(data, name))
        elif post and path.path == "/api/save":
            if self.headers.get("Content-Type") != "application/json":
                raise ValueError("save request must be JSON")
            request = json.loads(self._body(MAX_JSON_BYTES))
            if not isinstance(request, dict):
                raise ValueError("save request is malformed")
            self._json(HTTPStatus.OK, app.save(request))
        else:
            self._json(HTTPStatus.NOT_FOUND, {"error": "route not found"})

    def _handle(self, post: bool) -> None:
        try:
            self._dispatch(post)
        except PermissionError as error:
            self._json(HTTPStatus.FORBIDDEN, {"error": str(error)})
        except FileNotFoundError as error:
            self._json(HTTPStatus.NOT_FOUND, {"error": str(error)})
        except (ValueError, KeyError, TypeError, json.JSONDecodeError) as error:
            self._json(HTTPStatus.BAD_REQUEST, {"error": str(error)})
        except OSError:
            self._json(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                {"error": "local file operation failed; draft is still open"},
            )

    def do_GET(self) -> None:
        self._handle(False)

    def do_POST(self) -> None:
        self._handle(True)


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="print the local URL without opening a browser",
    )
    parser.add_argument(
        "--vision-binary",
        type=Path,
        default=Path(__file__).with_name("poker_now_vision"),
        help=argparse.SUPPRESS,
    )
    arguments = parser.parse_args(argv)
    workspace = Workspace(arguments.vision_binary)
    server = ReviewServer(workspace)
    url = f"http://127.0.0.1:{server.server_port}/"
    print(f"Screenshot review workspace: {url}", flush=True)
    print(
        "Images stay local. Press Ctrl+C in this Terminal to close the workspace.",
        flush=True,
    )
    if not arguments.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever(poll_interval=0.2)
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        print("Workspace closed.", flush=True)


if __name__ == "__main__":
    main()
