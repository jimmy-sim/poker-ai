"""Synthetic, private-safe tests for the localhost screenshot review workspace."""

from __future__ import annotations

import json
import os
import sys
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import poker_now_workspace as review  # noqa: E402
from poker_now_reader import Field  # noqa: E402

PNG = b"\x89PNG\r\n\x1a\n" + b"synthetic image bytes"


def token(text: str, x: float, y: float) -> dict[str, object]:
    return {"text": text, "x": x, "y": y, "w": 0.04, "h": 0.025}


def card(
    rank: str, color: str, ratio: float, x: float, region: str = "board"
) -> dict[str, object]:
    return {
        "region": region,
        "x": x,
        "y": 0.38 if region == "board" else 0.71,
        "w": 0.08,
        "h": 0.15,
        "rankReads": [rank],
        "suitColor": color,
        "upperWidthRatio": ratio,
        "darkened": False,
    }


def observation() -> dict[str, object]:
    return {
        "tokens": [
            token("MULTI-TABLE TOURNAMENT", 0.78, 0.07),
            token("NLH ~ 2 / 4 (A: 1)", 0.78, 0.10),
            token("50", 0.48, 0.29),
            token("North", 0.20, 0.25),
            token("100", 0.20, 0.28),
            token("South", 0.63, 0.74),
            token("90", 0.63, 0.77),
            token("FOLD", 0.18, 0.32),
        ],
        "cards": [
            card("T", "black", 0.52, 0.28),
            card("7", "black", 0.83, 0.37),
            card("2", "red", 1.18, 0.46),
            card("9", "red", 0.32, 0.54, "visible_hole"),
        ],
        "dealerMarkers": [],
    }


def workspace(tmp_path: Path, calls: list[int] | None = None) -> review.Workspace:
    def recognize(data: bytes, suffix: str) -> dict[str, Any]:
        assert data == PNG and suffix == ".png"
        if calls is not None:
            calls.append(1)
        return observation()

    return review.Workspace(tmp_path / "unused-helper", tmp_path / "states", recognize)


def request_data(draft_id: str, **updates: object) -> dict[str, object]:
    request: dict[str, object] = {
        "draft_id": draft_id,
        "edits": [],
        "user_seat": None,
        "already_folded": None,
        "turn_owner": "unknown",
        "retain_image": False,
    }
    request.update(updates)
    return request


def test_import_correct_save_reopen_without_ocr(tmp_path: Path) -> None:
    calls: list[int] = []
    app = workspace(tmp_path, calls)
    imported = app.import_image(PNG, "new-table.png")
    assert calls == [1]
    assert imported["state"]["pot"]["value"] == 50  # type: ignore[index]
    saved = app.save(
        request_data(
            str(imported["draft_id"]),
            edits=[
                {"field": "pot", "value": "60"},
                {"field": "seat.2.cards", "value": "9d Ah"},
            ],
            user_seat=2,
            already_folded=True,
        )
    )
    path = Path(str(saved["path"]))
    assert path.parent == tmp_path / "states"
    assert os.stat(path).st_mode & 0o777 == 0o600
    payload = json.loads(path.read_text())
    assert payload["observed"]["pot"]["value"] == 50
    assert payload["confirmed"]["pot"]["value"] == 60
    assert payload["confirmed"]["action_status"]["value"] == "No current action needed"
    assert payload["user_supplied"]["user_seat"] == 2
    assert payload["corrections"][0] == {"field": "pot", "value": "60"}
    assert payload["image"]["copy"] is None
    reopened = app.open_state(path.name)
    assert calls == [1]
    assert reopened["state"]["pot"]["value"] == 60  # type: ignore[index]
    assert reopened["image_available"] is False
    assert reopened["corrections"] == payload["corrections"]
    assert app.list_states() == [path.name]
    again = app.save(
        request_data(
            str(reopened["draft_id"]),
            edits=[{"field": "ante", "value": "2"}],
            user_seat=2,
            already_folded=True,
        )
    )
    assert again["name"] != path.name
    assert calls == [1]
    second = json.loads(Path(str(again["path"])).read_text())
    assert len(second["corrections"]) == 3
    assert second["observed"]["pot"]["value"] == 50


def test_explicit_image_retention_and_missing_copy(tmp_path: Path) -> None:
    app = workspace(tmp_path)
    imported = app.import_image(PNG, "synthetic.png")
    saved = app.save(request_data(str(imported["draft_id"]), retain_image=True))
    payload = json.loads(Path(str(saved["path"])).read_text())
    copy_name = payload["image"]["copy"]
    assert copy_name.startswith("image-")
    copy_path = tmp_path / "states" / copy_name
    assert copy_path.read_bytes() == PNG
    assert os.stat(copy_path).st_mode & 0o777 == 0o600
    reopened = app.open_state(str(saved["name"]))
    assert reopened["image_available"] is True
    assert app.draft_image(str(reopened["draft_id"])) == (PNG, "image/png")
    copy_path.unlink()
    missing = app.open_state(str(saved["name"]))
    assert missing["image_available"] is False
    assert missing["image_missing"] is True
    assert missing["state"]["pot"]["value"] == 50  # type: ignore[index]


def test_corrupt_retained_image_does_not_discard_confirmed_state(
    tmp_path: Path,
) -> None:
    app = workspace(tmp_path)
    draft_id = str(app.import_image(PNG, "synthetic.png")["draft_id"])
    saved = app.save(request_data(draft_id, retain_image=True))
    payload = json.loads(Path(str(saved["path"])).read_text())
    (app.state_dir / payload["image"]["copy"]).write_bytes(b"altered image")
    opened = app.open_state(str(saved["name"]))
    assert opened["image_missing"] is True
    assert opened["state"]["pot"]["value"] == 50  # type: ignore[index]


@pytest.mark.parametrize(
    "edits,context,match",
    [
        ([{"field": "board", "value": "Ts Ts 2h"}], {}, "duplicate"),
        ([{"field": "street", "value": "river"}], {}, "board length"),
        ([{"field": "pot", "value": "-1"}], {}, "nonnegative"),
        ([{"field": "seat.2.cards", "value": "Ts"}], {}, "duplicate"),
        ([{"field": "seat.2.status", "value": "mystery"}], {}, "seat status"),
        ([{"field": "dealer", "value": "seat 99"}], {}, "dealer"),
        ([{"field": "unassociated_cards", "value": "banana"}], {}, "invalid rank"),
        ([{"field": "small_blind", "value": "5"}], {}, "small blind"),
        ([], {"already_folded": True, "turn_owner": "user"}, "folded user"),
        ([], {"already_folded": False, "user_seat": 1}, "marked folded"),
        ([], {"turn_owner": "user"}, "identify your seat"),
    ],
)
def test_validation_rejects_conflicts_without_discarding_draft(
    tmp_path: Path,
    edits: list[dict[str, str]],
    context: dict[str, object],
    match: str,
) -> None:
    app = workspace(tmp_path)
    draft_id = str(app.import_image(PNG, "a.png")["draft_id"])
    with pytest.raises(ValueError, match=match):
        app.save(request_data(draft_id, edits=edits, **context))
    assert draft_id in app.drafts
    assert not app.list_states()


def test_unreadable_and_unassociated_cards_can_be_corrected(tmp_path: Path) -> None:
    raw = observation()
    cards = raw["cards"]
    assert isinstance(cards, list)
    cards.append(card("J", "black", 0.49, 0.93, "visible_hole"))
    app = review.Workspace(
        tmp_path / "helper", tmp_path / "states", lambda _data, _suffix: raw
    )
    draft_id = str(app.import_image(PNG, "unreadable.png")["draft_id"])
    app.drafts[draft_id].base.unassociated_cards = [Field("J?", "unknown")]
    saved = app.save(
        request_data(
            draft_id,
            edits=[
                {"field": "unassociated_cards", "value": "?"},
                {"field": "seat.2.cards", "value": "9d Jh"},
            ],
        )
    )
    confirmed = json.loads(Path(str(saved["path"])).read_text())["confirmed"]
    assert confirmed["unassociated_cards"] == []
    assert [card["value"] for card in confirmed["seats"][1]["visible_cards"]] == [
        "9d",
        "Jh",
    ]


def test_malformed_saved_json_and_traversal_are_rejected(tmp_path: Path) -> None:
    app = workspace(tmp_path)
    app.state_dir.mkdir()
    malformed = app.state_dir / ("table-state-20261209-123456-" + "a" * 32 + ".json")
    malformed.write_text('{"schema":1,"confirmed":{}}')
    with pytest.raises(ValueError, match="saved state"):
        app.open_state(malformed.name)
    with pytest.raises(ValueError, match="invalid saved-state name"):
        app.open_state("../unrelated.json")
    bad_link = app.state_dir / ("table-state-20261209-123456-" + "b" * 32 + ".json")
    bad_link.symlink_to(malformed)
    with pytest.raises(OSError):
        app.open_state(bad_link.name)


def test_image_type_limit_and_failed_recognition_preserve_prior_draft(
    tmp_path: Path,
) -> None:
    app = workspace(tmp_path)
    first = app.import_image(PNG, "first.png")
    with pytest.raises(ValueError, match="PNG or JPEG"):
        app.import_image(b"plain text", "bad.png")
    with pytest.raises(ValueError, match="15 MB"):
        app.import_image(PNG + b"x" * review.MAX_IMAGE_BYTES, "large.png")
    assert str(first["draft_id"]) in app.drafts
    broken = review.Workspace(
        tmp_path / "helper",
        tmp_path / "other",
        lambda _data, _suffix: {"tokens": "bad"},
    )
    with pytest.raises(ValueError, match="malformed"):
        broken.import_image(PNG, "broken.png")


@contextmanager
def running_server(app: review.Workspace) -> Iterator[tuple[review.ReviewServer, str]]:
    server = review.ReviewServer(app)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server, f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
        assert not thread.is_alive()


def fetch(
    url: str,
    token_value: str | None = None,
    *,
    data: bytes | None = None,
    content_type: str | None = None,
    origin: str | None = None,
) -> tuple[int, bytes]:
    headers = {}
    if token_value is not None:
        headers["X-Review-Token"] = token_value
    if content_type is not None:
        headers["Content-Type"] = content_type
    if origin is not None:
        headers["Origin"] = origin
    request = Request(url, data=data, headers=headers)
    with urlopen(request, timeout=5) as result:
        return result.status, result.read()


def test_http_full_flow_security_and_clean_shutdown(tmp_path: Path) -> None:
    calls: list[int] = []
    app = workspace(tmp_path, calls)
    with running_server(app) as (_, base):
        status, page = fetch(base + "/")
        assert status == 200 and b"poker-review" in page and app.token.encode() in page
        assert fetch(base + "/workspace.js")[0] == 200
        assert fetch(base + "/workspace.css")[0] == 200
        with pytest.raises(HTTPError) as missing:
            fetch(base + "/api/list")
        assert missing.value.code == 403
        with pytest.raises(HTTPError) as cross_origin:
            fetch(base + "/api/list", app.token, origin="https://example.invalid")
        assert cross_origin.value.code == 403
        _, imported_bytes = fetch(
            base + "/api/import", app.token, data=PNG, content_type="image/png"
        )
        imported = json.loads(imported_bytes)
        assert calls == [1]
        _, image = fetch(base + "/api/image?draft=" + imported["draft_id"], app.token)
        assert image == PNG
        request = request_data(
            imported["draft_id"],
            edits=[{"field": "pot", "value": "64"}],
            retain_image=True,
        )
        _, saved_bytes = fetch(
            base + "/api/save",
            app.token,
            data=json.dumps(request).encode(),
            content_type="application/json",
        )
        saved = json.loads(saved_bytes)
        _, open_bytes = fetch(base + "/api/open?name=" + saved["name"], app.token)
        reopened = json.loads(open_bytes)
        assert reopened["state"]["pot"]["value"] == 64
        assert calls == [1]
        _, names_bytes = fetch(base + "/api/list", app.token)
        assert saved["name"] in json.loads(names_bytes)["names"]


def test_failed_save_keeps_existing_file_and_private_data_local(tmp_path: Path) -> None:
    app = workspace(tmp_path)
    draft_id = str(app.import_image(PNG, "local-name.png")["draft_id"])
    prior = app.save(request_data(draft_id))
    original = Path(str(prior["path"])).read_bytes()
    with pytest.raises(ValueError, match="unsupported"):
        app.save(
            request_data(draft_id, edits=[{"field": "../../secret", "value": "x"}])
        )
    assert Path(str(prior["path"])).read_bytes() == original
    assert (
        b"local-name.png" in original
    )  # filename only; no original path or image bytes
    assert PNG not in original


def test_file_error_keeps_draft_and_removes_partial_copy(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app = workspace(tmp_path)
    draft_id = str(app.import_image(PNG, "local.png")["draft_id"])

    def fail_save(_payload: object, path: Path) -> None:
        path.write_text("partial")
        raise OSError("simulated full disk")

    monkeypatch.setattr(review, "save_json", fail_save)
    with pytest.raises(OSError, match="full disk"):
        app.save(request_data(draft_id, retain_image=True))
    assert draft_id in app.drafts
    assert not list(app.state_dir.iterdir())


def test_reopen_preserves_old_cli_schema_without_image(tmp_path: Path) -> None:
    app = workspace(tmp_path)
    imported = app.import_image(PNG, "old.png")
    saved = app.save(request_data(str(imported["draft_id"])))
    path = Path(str(saved["path"]))
    payload = json.loads(path.read_text())
    payload.pop("image")
    payload["user_supplied"].pop("turn_owner")
    path.write_text(json.dumps(payload))
    opened = app.open_state(path.name)
    assert opened["state"]["pot"]["value"] == 50  # type: ignore[index]
    assert opened["image_available"] is False
