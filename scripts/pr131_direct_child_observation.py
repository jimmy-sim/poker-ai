"""One-time diagnostic of historical Python 3.12 test children.

This operator never modifies the pinned interpreter or optional environment.
It is not a source-qualification substitute for the stopped PR #131 protocol.
"""

import argparse
import hashlib
import json
import os
import re
import signal
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/runs/pr131-direct-child-20261130"
CHECKOUT = OUT / "checkout"
HISTORICAL_HEAD = "8cd3a8a89c49eeebd45385d48ffd194898aff339"
PROTOCOL_HEAD = "0c830738b8f1b782a14ae61683af227f32bc31bf"
LOCK_SHA = "db5529861ae56225daaf8a18513013e52bee88ef667227855b719a7e1364250c"
TEST_SHA = "1b65cfd03c27c0a6e2337c79cb3fdb90b03e7e9241c65d6a42b3219a3b05ada1"
SOURCE_SHA = "1c466473beb5452c05048fea2521da4a8da0f7f9bded5ebd95f0fb98eeae49a9"
LICENSE_SHA = "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30"
PYTHON = (
    ROOT
    / "results/runs/guarded-skip-requalification-20261118/envs/optional312/bin/python"
)
EXPECTED_PYTHON = (
    ROOT.parent / "python/cpython-3.12.15-macos-aarch64-none/bin/python3.12"
)
SETUP_CAP = 600
SUITE_CAP = 2400
DISK_CAP = 4 * 1024**3
TARGETS = (
    "earlier_source_profile_support as reader",
    "inspect_archive_reader as reader",
)
SAMPLE_TIMES = (20, 50, 80, 110)


class StageTimeout(BaseException):
    """Active whole-stage deadline, independent of the original child watchdog."""


def now() -> str:
    return datetime.now(UTC).isoformat()


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_once(path: Path, value: object) -> None:
    with path.open("x") as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())


def output(command: list[str], cwd: Path, timeout: float = 30) -> str:
    return subprocess.check_output(command, cwd=cwd, text=True, timeout=timeout).strip()


def disk_bytes() -> int:
    return int(output(["du", "-sk", str(OUT)], ROOT).split()[0]) * 1024


def terminate_group(process: subprocess.Popen[bytes]) -> None:
    if process.poll() is not None:
        return
    os.killpg(process.pid, signal.SIGTERM)
    try:
        process.wait(timeout=2)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.wait(timeout=2)


def alarm(_signum: int, _frame: object) -> None:
    raise StageTimeout("active whole-stage deadline")


def set_deadline(seconds: int) -> object:
    previous = signal.signal(signal.SIGALRM, alarm)
    signal.setitimer(signal.ITIMER_REAL, seconds - 5)
    return previous


def clear_deadline(previous: object) -> None:
    signal.setitimer(signal.ITIMER_REAL, 0)
    signal.signal(signal.SIGALRM, previous)  # type: ignore[arg-type]


def run_child(name: str, command: list[str], cwd: Path, deadline: float) -> None:
    log = OUT / f"{name}.log"
    with log.open("x") as stream:
        stream.write(
            json.dumps({"command": command, "cwd": str(cwd), "utc": now()}) + "\n"
        )
        stream.flush()
        process = subprocess.Popen(
            command,
            cwd=cwd,
            stdout=stream,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        write_once(
            OUT / f"{name}-pid.json",
            {"pid": process.pid, "utc": now(), "log": str(log)},
        )
        started = time.monotonic()
        last_disk_check = started
        try:
            while process.poll() is None:
                if time.monotonic() >= deadline - 4:
                    raise StageTimeout(f"{name} stage deadline")
                if time.monotonic() - last_disk_check >= 10:
                    size = disk_bytes()
                    if size > DISK_CAP:
                        raise RuntimeError(
                            f"setup disk cap exceeded: {size} > {DISK_CAP}"
                        )
                    last_disk_check = time.monotonic()
                try:
                    process.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    continue
        except BaseException:
            signal.setitimer(signal.ITIMER_REAL, 0)
            terminate_group(process)
            raise
        stream.flush()
        os.fsync(stream.fileno())
    write_once(
        OUT / f"{name}-result.json",
        {
            "returncode": process.returncode,
            "elapsed_seconds": time.monotonic() - started,
            "ended_utc": now(),
            "log_sha256": sha(log),
        },
    )
    if process.returncode:
        raise RuntimeError(f"{name} exited {process.returncode}")


def environment() -> dict[str, str]:
    env = dict(os.environ)
    env.update(
        PYTHONPATH=os.pathsep.join((str(CHECKOUT / "src"), str(CHECKOUT / "scripts"))),
        PYTHONDONTWRITEBYTECODE="1",
        XDG_CACHE_HOME=str(OUT / "xdg-cache"),
        MPLCONFIGDIR=str(OUT / "matplotlib-cache"),
        NUMBA_CACHE_DIR=str(OUT / "numba-cache"),
    )
    return env


def guards() -> dict[str, str]:
    if PYTHON.resolve() != EXPECTED_PYTHON.resolve():
        raise RuntimeError("optional312 interpreter target mismatch")
    if output(["git", "rev-parse", "HEAD"], CHECKOUT) != HISTORICAL_HEAD:
        raise RuntimeError("historical checkout HEAD mismatch")
    if output(["git", "status", "--porcelain=v1"], CHECKOUT):
        raise RuntimeError("historical checkout dirty")
    if sha(CHECKOUT / "uv.lock") != LOCK_SHA:
        raise RuntimeError("historical lock mismatch")
    if sha(ROOT / "configs/pr131-optional312-io-tests.json") != TEST_SHA:
        raise RuntimeError("fixed 82-file list mismatch")
    code = "\n".join(
        (
            "import hashlib,importlib.metadata as m,json,pathlib,sys",
            "import pytest,mypy,numpy,numba,poker_ai,"
            "earlier_source_profile_support,inspect_archive_reader",
            "from turn_dcfr_template_transfer.gate import source_fingerprint",
            "root=pathlib.Path.cwd(); prefix=pathlib.Path(sys.prefix)",
            f"assert pathlib.Path(sys.executable)==pathlib.Path({str(PYTHON)!r})",
            f"assert prefix==pathlib.Path({str(PYTHON.parent.parent)!r})",
            "assert sys.version_info[:3]==(3,12,15)",
            "assert pytest.__version__=='9.2.0' and m.version('mypy')=='1.20.2'",
            "assert numpy.__version__=='2.5.4' and numba.__version__=='0.68.1'",
            "assert m.version('open-spiel')=='2.0.2'",
            "for p in (pytest.__file__,mypy.__file__,numpy.__file__,numba.__file__):",
            " assert pathlib.Path(p).is_relative_to(prefix),p",
            "for p in (poker_ai.__file__,earlier_source_profile_support.__file__,"
            "inspect_archive_reader.__file__):",
            " assert pathlib.Path(p).is_relative_to(root),p",
            "license=prefix/'lib/python3.12/site-packages/open_spiel-2.0.2.dist-info/licenses/LICENSE'",
            f"assert hashlib.sha256(license.read_bytes()).hexdigest()=={LICENSE_SHA!r}",
            f"assert source_fingerprint(root)=={SOURCE_SHA!r}",
            "print(json.dumps(dict(executable=sys.executable,prefix=sys.prefix,"
            "poker_ai=poker_ai.__file__,reader=earlier_source_profile_support.__file__,"
            "archive_reader=inspect_archive_reader.__file__,source_fingerprint=source_fingerprint(root),"
            "python=sys.version.split()[0],numpy=numpy.__version__,pytest=pytest.__version__),sort_keys=True))",
        )
    )
    result = subprocess.run(
        [str(PYTHON), "-c", code],
        cwd=CHECKOUT,
        env=environment(),
        text=True,
        capture_output=True,
        timeout=120,
    )
    if result.returncode:
        raise RuntimeError(
            f"preflight exited {result.returncode}: {result.stdout} {result.stderr}"
        )
    return cast(dict[str, str], json.loads(result.stdout.splitlines()[-1]))


def setup(head: str) -> None:
    if OUT.exists():
        raise RuntimeError("one-time setup already exists; inspect before proceeding")
    if output(["git", "rev-parse", "HEAD"], ROOT) != head:
        raise RuntimeError("observer HEAD changed")
    if output(["git", "status", "--porcelain=v1"], ROOT):
        raise RuntimeError("observer worktree dirty")
    if output(["git", "merge-base", PROTOCOL_HEAD, "HEAD"], ROOT) != PROTOCOL_HEAD:
        raise RuntimeError("published plan is not an ancestor")
    if os.stat(ROOT).st_dev != os.stat(OUT.parent).st_dev:
        raise RuntimeError("historical checkout would change filesystem")
    started = time.monotonic()
    OUT.mkdir(parents=True)
    write_once(
        OUT / "setup-started.json",
        {
            "utc": now(),
            "owner_pid": os.getpid(),
            "head": head,
            "historical_head": HISTORICAL_HEAD,
            "setup_cap_seconds": SETUP_CAP,
            "disk_cap_bytes": DISK_CAP,
            "checkout": str(CHECKOUT),
        },
    )
    previous = set_deadline(SETUP_CAP)
    deadline = started + SETUP_CAP
    try:
        common = Path(output(["git", "rev-parse", "--git-common-dir"], ROOT)).resolve()
        run_child(
            "clone",
            ["git", "clone", "--shared", "--no-checkout", str(common), str(CHECKOUT)],
            OUT,
            deadline,
        )
        run_child(
            "checkout",
            ["git", "checkout", "--detach", HISTORICAL_HEAD],
            CHECKOUT,
            deadline,
        )
        size = disk_bytes()
        if size > DISK_CAP:
            raise RuntimeError(f"setup disk cap exceeded: {size} > {DISK_CAP}")
        preflight = guards()
        write_once(OUT / "preflight.json", preflight)
        write_once(
            OUT / "setup-result.json",
            {
                "status": "passed",
                "utc": now(),
                "elapsed_seconds": time.monotonic() - started,
                "disk_bytes": disk_bytes(),
                "head": head,
                "historical_head": HISTORICAL_HEAD,
            },
        )
    except BaseException as error:
        write_once(
            OUT / "setup-failure.json",
            {
                "status": "failed",
                "utc": now(),
                "elapsed_seconds": time.monotonic() - started,
                "error_type": type(error).__name__,
                "reason": str(error),
            },
        )
        raise
    finally:
        clear_deadline(previous)


def child_rows(parent: int) -> list[tuple[int, str]]:
    try:
        listing = subprocess.run(
            ["pgrep", "-P", str(parent)], capture_output=True, text=True, timeout=5
        )
        children: list[tuple[int, str]] = []
        for item in listing.stdout.split():
            if not item.isdigit():
                continue
            pid = int(item)
            detail = subprocess.run(
                ["ps", "-p", str(pid), "-o", "command="],
                capture_output=True,
                text=True,
                timeout=5,
            ).stdout
            for target in TARGETS:
                if target in detail:
                    children.append((pid, target))
                    break
        return children
    except Exception as error:
        with (OUT / "observer-errors.log").open("a") as stream:
            stream.write(f"{now()} child lookup: {error!r}\n")
        return []


def observe(pid: int, target: str, number: int) -> None:
    folder = OUT / f"observer-{number:02d}"
    folder.mkdir()
    write_once(folder / "identity.json", {"pid": pid, "target": target, "utc": now()})
    for name, command in (
        ("ps", ["ps", "-p", str(pid), "-o", "pid=,ppid=,etime=,time=,rss=,command="]),
        ("lsof", ["lsof", "-p", str(pid)]),
        ("sample", ["sample", str(pid), "1"]),
    ):
        try:
            result = subprocess.run(command, capture_output=True, timeout=10)
            (folder / f"{name}.txt").write_bytes(
                result.stdout + b"\n[stderr]\n" + result.stderr
            )
            (folder / f"{name}.exit").write_text(f"{result.returncode}\n")
        except Exception as error:
            (folder / f"{name}.error").write_text(repr(error) + "\n")


def suite(head: str) -> None:
    result = json.loads((OUT / "setup-result.json").read_text())
    if result["status"] != "passed" or result["head"] != head:
        raise RuntimeError("setup not admitted for this observer source")
    if (OUT / "suite-started.json").exists():
        raise RuntimeError("one complete suite already started; no retry")
    if output(["git", "rev-parse", "HEAD"], ROOT) != head:
        raise RuntimeError("observer HEAD changed")
    if output(["git", "status", "--porcelain=v1"], ROOT):
        raise RuntimeError("observer worktree dirty")
    tests = json.loads((ROOT / "configs/pr131-optional312-io-tests.json").read_text())
    if not isinstance(tests, list) or len(tests) != 82 or len(set(tests)) != 82:
        raise RuntimeError("fixed test list malformed")
    before = guards()
    write_once(OUT / "before-suite.json", before)
    command = [str(PYTHON), "-m", "pytest", "-q", *tests]
    started = time.monotonic()
    deadline = started + SUITE_CAP
    write_once(
        OUT / "suite-started.json",
        {
            "utc": now(),
            "owner_pid": os.getpid(),
            "head": head,
            "command": command,
            "cap_seconds": SUITE_CAP,
            "log": str(OUT / "optional312-full.log"),
        },
    )
    previous = set_deadline(SUITE_CAP)
    log = OUT / "optional312-full.log"
    with log.open("x") as stream:
        process = subprocess.Popen(
            command,
            cwd=CHECKOUT,
            env=environment(),
            stdout=stream,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        write_once(
            OUT / "optional312-full-pid.json",
            {"pid": process.pid, "utc": now(), "command": command, "log": str(log)},
        )
        seen: dict[int, tuple[str, float, int]] = {}
        samples = 0
        try:
            while process.poll() is None:
                if time.monotonic() >= deadline - 4:
                    raise StageTimeout("full-suite outer deadline")
                for pid, target in child_rows(process.pid):
                    first, _, index = seen.setdefault(
                        pid, (target, time.monotonic(), 0)
                    )
                    if first != target or index >= len(SAMPLE_TIMES) or samples >= 8:
                        continue
                    _, appeared, _ = seen[pid]
                    if time.monotonic() - appeared >= SAMPLE_TIMES[index]:
                        samples += 1
                        observe(pid, target, samples)
                        seen[pid] = (target, appeared, index + 1)
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    continue
        except BaseException as error:
            signal.setitimer(signal.ITIMER_REAL, 0)
            terminate_group(process)
            write_once(
                OUT / "suite-failure.json",
                {
                    "status": "failed",
                    "utc": now(),
                    "error_type": type(error).__name__,
                    "reason": str(error),
                    "elapsed_seconds": time.monotonic() - started,
                    "observer_sets": samples,
                },
            )
            raise
        finally:
            clear_deadline(previous)
        stream.flush()
        os.fsync(stream.fileno())
    write_once(
        OUT / "test-process-result.json",
        {
            "returncode": process.returncode,
            "ended_utc": now(),
            "elapsed_seconds": time.monotonic() - started,
            "log_sha256": sha(log),
            "observer_sets": samples,
        },
    )
    try:
        after = guards()
        write_once(OUT / "after-suite.json", after)
    except Exception as error:
        write_once(
            OUT / "postguard-failure.json",
            {"utc": now(), "error_type": type(error).__name__, "reason": str(error)},
        )
        raise
    body = log.read_text()
    passed = re.search(r"(\d+) passed", body)
    skipped = re.search(r"(\d+) skipped", body)
    failed = re.search(r"(\d+) failed", body)
    write_once(
        OUT / "suite-result.json",
        {
            "status": "completed",
            "utc": now(),
            "returncode": process.returncode,
            "elapsed_seconds": time.monotonic() - started,
            "passed": int(passed[1]) if passed else None,
            "skipped": int(skipped[1]) if skipped else None,
            "failed": int(failed[1]) if failed else None,
            "observer_sets": samples,
            "log_sha256": sha(log),
            "guards_equal": before == after,
        },
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("setup", "suite"))
    parser.add_argument("--head", required=True)
    args = parser.parse_args()
    if args.stage == "setup":
        setup(args.head)
    else:
        suite(args.head)


if __name__ == "__main__":
    main()
