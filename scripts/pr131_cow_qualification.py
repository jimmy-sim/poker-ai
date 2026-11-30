"""One-time operator for the published PR #134 copy-on-write qualification.

The exact historical source is checked out separately; this operator never
modifies it or any original interpreter, environment, cache, or prior result.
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

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/runs/pr131-cow-qualification-20261129"
WORK = Path("/private/tmp/pr131-cow-qualification-20261129")
HISTORICAL_HEAD = "8cd3a8a89c49eeebd45385d48ffd194898aff339"
PROTOCOL_HEAD = "618f77b171b15c927044576877d2ed59f1872271"
LOCK_SHA = "db5529861ae56225daaf8a18513013e52bee88ef667227855b719a7e1364250c"
TEST_SHA = "1b65cfd03c27c0a6e2337c79cb3fdb90b03e7e9241c65d6a42b3219a3b05ada1"
SOURCE_SHA = "1c466473beb5452c05048fea2521da4a8da0f7f9bded5ebd95f0fb98eeae49a9"
LICENSE_SHA = "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30"
SETUP_LIMIT = 1200
SUITE_LIMIT = 2400
WHOLE_LIMIT = 4500
DISK_LIMIT = 5 * 1024**3


class DeadlineExceeded(BaseException):
    """Stop the owned stage even if a synchronous copy helper is blocked."""


def deadline_alarm(_signum: int, _frame: object) -> None:
    raise DeadlineExceeded("whole-stage wall-time cap")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_once(path: Path, value: object) -> None:
    with path.open("x") as stream:
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())


def utc() -> str:
    return datetime.now(UTC).isoformat()


def command_output(command: list[str], cwd: Path, timeout: float = 30) -> str:
    result = subprocess.run(
        command, cwd=cwd, check=True, capture_output=True, text=True, timeout=timeout
    )
    return result.stdout.strip()


def terminate_group(process: subprocess.Popen[bytes]) -> None:
    if process.poll() is not None:
        return
    os.killpg(process.pid, signal.SIGTERM)
    try:
        process.wait(timeout=3)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.wait(timeout=3)


def observe_processes(process: subprocess.Popen[bytes], number: int) -> None:
    """Retain read-only process, open-file and stack evidence during a stall."""
    folder = OUT / f"observer-{number:02d}"
    folder.mkdir()
    try:
        listing = subprocess.run(
            ["ps", "-axo", "pid=,ppid=,etime=,time=,rss=,command="],
            capture_output=True,
            text=True,
            timeout=10,
        )
        rows: dict[int, tuple[int, str]] = {}
        for line in listing.stdout.splitlines():
            fields = line.split(maxsplit=2)
            if len(fields) == 3 and fields[0].isdigit() and fields[1].isdigit():
                rows[int(fields[0])] = (int(fields[1]), line)
        selected = [process.pid]
        for pid, (ppid, _) in rows.items():
            if ppid in selected and pid not in selected:
                selected.append(pid)
        (folder / "ps.txt").write_text(
            "\n".join(rows[pid][1] for pid in selected if pid in rows) + "\n"
        )
        (folder / "ps.exit").write_text(f"{listing.returncode}\n")
    except Exception as error:
        selected = [process.pid]
        (folder / "ps.error").write_text(repr(error) + "\n")
    for pid in selected[-3:]:
        commands = {
            f"lsof-{pid}": ["lsof", "-p", str(pid)],
            f"sample-{pid}": ["sample", str(pid), "1"],
        }
        for name, command in commands.items():
            try:
                result = subprocess.run(command, capture_output=True, timeout=10)
                (folder / f"{name}.txt").write_bytes(
                    result.stdout + b"\n[stderr]\n" + result.stderr
                )
                (folder / f"{name}.exit").write_text(f"{result.returncode}\n")
            except Exception as error:
                (folder / f"{name}.error").write_text(repr(error) + "\n")


def run_logged(
    name: str,
    command: list[str],
    cwd: Path,
    deadline: float,
    env: dict[str, str] | None = None,
    observe: bool = False,
) -> int:
    """Run one owned process group and stop it before the whole-stage deadline."""
    log = OUT / f"{name}.log"
    with log.open("x") as stream:
        stream.write(
            json.dumps({"command": command, "cwd": str(cwd), "utc": utc()}) + "\n"
        )
        stream.flush()
        process = subprocess.Popen(
            command,
            cwd=cwd,
            env=env,
            stdout=stream,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        start = time.monotonic()
        write_once(
            OUT / f"{name}-pid.json",
            {"pid": process.pid, "command": command, "utc": utc(), "log": str(log)},
        )
        last_size = log.stat().st_size
        last_progress = time.monotonic()
        last_sample = 0.0
        samples = 0
        try:
            while process.poll() is None:
                if time.monotonic() >= deadline - 2:
                    raise TimeoutError(f"{name} whole-stage deadline")
                if observe:
                    current_size = log.stat().st_size
                    now = time.monotonic()
                    if current_size != last_size:
                        last_size = current_size
                        last_progress = now
                    if (
                        samples < 12
                        and now - last_progress >= 20
                        and now - last_sample >= 30
                        and deadline - now > 40
                    ):
                        observe_processes(process, samples + 1)
                        samples += 1
                        last_sample = time.monotonic()
                try:
                    process.wait(
                        timeout=min(2, max(0.1, deadline - time.monotonic() - 2))
                    )
                except subprocess.TimeoutExpired:
                    continue
        except BaseException:
            terminate_group(process)
            raise
        stream.flush()
        os.fsync(stream.fileno())
    write_once(
        OUT / f"{name}-result.json",
        {
            "returncode": process.returncode,
            "elapsed_seconds": time.monotonic() - start,
            "ended_utc": utc(),
            "log_sha256": digest(log),
        },
    )
    if process.returncode:
        raise RuntimeError(f"{name} exited {process.returncode}; see {log}")
    return process.returncode


def disk_bytes() -> int:
    return int(command_output(["du", "-sk", str(WORK)], ROOT).split()[0]) * 1024


def setup_guard(deadline: float) -> None:
    if time.monotonic() >= deadline - 2:
        raise TimeoutError("setup whole-stage deadline")
    size = disk_bytes()
    if size > DISK_LIMIT:
        raise RuntimeError(f"setup disk cap exceeded: {size} > {DISK_LIMIT}")
    print(json.dumps({"utc": utc(), "work_bytes_du": size}), flush=True)


def rebind(old_env: Path, new_env: Path, checkout: Path) -> list[dict[str, str]]:
    """Repoint copied wrappers and editable path; retain exact before/after bytes."""
    old_python = ROOT.parent / "python/cpython-3.12.15-macos-aarch64-none"
    new_python = WORK / "python"
    changes: list[dict[str, str]] = []
    link = new_env / "bin/python"
    old_target = str(link.readlink())
    if not link.is_symlink() or not old_target.startswith(str(old_python)):
        raise RuntimeError("copied Python link did not match the pinned original")
    new_target = str(new_python / "bin/python3.12")
    link.unlink()
    link.symlink_to(new_target)
    changes.append(
        {"path": str(link), "old_target": old_target, "new_target": new_target}
    )
    swaps = (
        (str(old_env).encode(), str(new_env).encode()),
        (str(old_python).encode(), str(new_python).encode()),
        (str(ROOT / "src").encode(), str(checkout / "src").encode()),
    )
    candidates = list((new_env / "bin").iterdir())
    candidates += list((new_env / "lib/python3.12/site-packages").glob("*.pth"))
    candidates += [new_env / "pyvenv.cfg"]
    for path in candidates:
        if not path.is_file() or path.is_symlink():
            continue
        original = path.read_bytes()
        if b"\x00" in original or len(original) > 200_000:
            continue
        changed = original
        for old, new in swaps:
            changed = changed.replace(old, new)
        if changed != original:
            path.write_bytes(changed)
            changes.append(
                {
                    "path": str(path),
                    "old_sha256": hashlib.sha256(original).hexdigest(),
                    "new_sha256": hashlib.sha256(changed).hexdigest(),
                }
            )
    if not any(x["path"].endswith("pyvenv.cfg") for x in changes):
        raise RuntimeError("copied pyvenv.cfg was not rebound")
    if not any(x["path"].endswith("_editable_impl_poker_ai.pth") for x in changes):
        raise RuntimeError("copied editable poker_ai path was not rebound")
    return changes


def isolated_env() -> dict[str, str]:
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    env.update(
        UV_PROJECT_ENVIRONMENT=str(WORK / "env"),
        UV_CACHE_DIR=str(WORK / "cache"),
        UV_PYTHON_INSTALL_DIR=str(WORK / "python"),
        UV_PYTHON="3.12.15",
        UV_OFFLINE="1",
        PATH=str(WORK / "bin") + os.pathsep + env.get("PATH", ""),
    )
    return env


def exact_guard(checkout: Path, env: dict[str, str], deadline: float) -> None:
    if command_output(["git", "rev-parse", "HEAD"], checkout) != HISTORICAL_HEAD:
        raise RuntimeError("historical checkout HEAD mismatch")
    if command_output(["git", "status", "--porcelain=v1"], checkout):
        raise RuntimeError("historical checkout dirty")
    if digest(checkout / "uv.lock") != LOCK_SHA:
        raise RuntimeError("historical lock mismatch")
    code = (
        "import pathlib,sys;sys.path.insert(0,'scripts');"
        "from turn_dcfr_template_transfer.gate import source_fingerprint;"
        "print(source_fingerprint(pathlib.Path.cwd()))"
    )
    value = command_output(
        [str(WORK / "env/bin/python"), "-c", code],
        checkout,
        min(60, max(1, deadline - time.monotonic() - 2)),
    )
    if value != SOURCE_SHA:
        raise RuntimeError("historical source fingerprint mismatch")


def setup(head: str) -> None:
    if WORK.exists() or (OUT / "setup-started.json").exists():
        raise RuntimeError("one-time setup already exists; inspect before proceeding")
    if command_output(["git", "rev-parse", "HEAD"], ROOT) != head:
        raise RuntimeError("operator HEAD changed")
    if command_output(["git", "status", "--porcelain=v1"], ROOT):
        raise RuntimeError("operator worktree dirty")
    if (
        command_output(["git", "merge-base", PROTOCOL_HEAD, "HEAD"], ROOT)
        != PROTOCOL_HEAD
    ):
        raise RuntimeError("published protocol is not an ancestor")
    if digest(ROOT / "uv.lock") != LOCK_SHA:
        raise RuntimeError("lock mismatch")
    if digest(ROOT / "configs/pr131-optional312-io-tests.json") != TEST_SHA:
        raise RuntimeError("fixed test list mismatch")
    old_python = ROOT.parent / "python/cpython-3.12.15-macos-aarch64-none"
    old_env = (
        ROOT / "results/runs/guarded-skip-requalification-20261118/envs/optional312"
    )
    old_cache = ROOT.parent / "uv-cache"
    old_uv = ROOT.parent / "bootstrap/bin/uv"
    devices = {os.stat(p).st_dev for p in (old_python, old_env, old_cache, WORK.parent)}
    if len(devices) != 1:
        raise RuntimeError("source and destination are on different filesystems")
    mountpoint = (
        command_output(["df", "-P", str(WORK.parent)], ROOT)
        .splitlines()[-1]
        .split()[-1]
    )
    mounts = command_output(["mount"], ROOT).splitlines()
    if not any(f" on {mountpoint} (apfs," in line for line in mounts):
        raise RuntimeError("source/destination device is not mounted as APFS")
    start = time.monotonic()
    deadline = start + SETUP_LIMIT
    OUT.mkdir(parents=True, exist_ok=True)
    write_once(
        OUT / "setup-started.json",
        {
            "utc": utc(),
            "owner_pid": os.getpid(),
            "operator_head": head,
            "historical_head": HISTORICAL_HEAD,
            "work": str(WORK),
            "command": (
                f"python3 scripts/pr131_cow_qualification.py setup --head {head}"
            ),
            "deadline_seconds": SETUP_LIMIT,
            "disk_cap_bytes": DISK_LIMIT,
            "device_id": next(iter(devices)),
            "env_original": {
                k: os.environ.get(k)
                for k in ("HOME", "TMPDIR", "LANG", "LC_ALL", "LC_CTYPE")
            },
        },
    )
    previous_handler = signal.signal(signal.SIGALRM, deadline_alarm)
    signal.setitimer(signal.ITIMER_REAL, SETUP_LIMIT - 2)
    try:
        WORK.mkdir()
        common = Path(
            command_output(["git", "rev-parse", "--git-common-dir"], ROOT)
        ).resolve()
        run_logged(
            "clone",
            [
                "git",
                "clone",
                "--shared",
                "--no-checkout",
                str(common),
                str(WORK / "checkout"),
            ],
            WORK,
            deadline,
        )
        run_logged(
            "checkout",
            ["git", "checkout", "--detach", HISTORICAL_HEAD],
            WORK / "checkout",
            deadline,
        )
        setup_guard(deadline)
        for name, original in (
            ("python", old_python),
            ("env", old_env),
            ("cache", old_cache),
        ):
            run_logged(
                f"clone-{name}",
                ["cp", "-cR", str(original), str(WORK / name)],
                WORK,
                deadline,
            )
            setup_guard(deadline)
        (WORK / "bin").mkdir()
        run_logged(
            "clone-uv", ["cp", "-c", str(old_uv), str(WORK / "bin/uv")], WORK, deadline
        )
        changes = rebind(old_env, WORK / "env", WORK / "checkout")
        write_once(OUT / "path-changes.json", changes)
        setup_guard(deadline)
        env = isolated_env()
        preflight_lines = (
            "import hashlib, importlib.metadata as m, json, pathlib, sys",
            "import pytest, mypy, numpy, numba, poker_ai",
            "import earlier_source_profile_support, inspect_archive_reader",
            "r=pathlib.Path.cwd(); d=pathlib.Path(sys.prefix)",
            "e=pathlib.Path(sys.executable)",
            f"assert e==d/'bin/python' and d==pathlib.Path({str(WORK / 'env')!r})",
            "assert sys.version_info[:3]==(3,12,15)",
            "assert pytest.__version__=='9.2.0' and m.version('mypy')=='1.20.2'",
            "assert numpy.__version__=='2.5.4' and numba.__version__=='0.68.1'",
            "assert m.version('open-spiel')=='2.0.2'",
            "for p in (pytest.__file__,mypy.__file__,numpy.__file__,numba.__file__):",
            "    assert pathlib.Path(p).is_relative_to(d),p",
            "for p in (poker_ai.__file__,earlier_source_profile_support.__file__,",
            "          inspect_archive_reader.__file__):",
            "    assert pathlib.Path(p).is_relative_to(r),p",
            "for tool in ('pytest','mypy'):",
            "    assert str(d/'bin/python') in (d/'bin'/tool).read_text()[:500]",
            "license=d/'lib/python3.12/site-packages/'",
            "license=license/'open_spiel-2.0.2.dist-info/licenses/LICENSE'",
            f"assert hashlib.sha256(license.read_bytes()).hexdigest()=={LICENSE_SHA!r}",
            "print(json.dumps(dict(executable=sys.executable,prefix=sys.prefix,",
            "    pytest=pytest.__file__,mypy=mypy.__file__,",
            "    numpy=numpy.__file__,numba=numba.__file__,",
            "    poker_ai=poker_ai.__file__,",
            "    reader=earlier_source_profile_support.__file__,",
            "    archive_reader=inspect_archive_reader.__file__,",
            "    open_spiel=m.version('open-spiel'),",
            f"    license_sha256={LICENSE_SHA!r}),sort_keys=True))",
        )
        code = "import sys;sys.path.insert(0,'scripts')\n" + "\n".join(preflight_lines)
        run_logged(
            "direct-preflight",
            [str(WORK / "env/bin/python"), "-c", code],
            WORK / "checkout",
            deadline,
            env,
        )
        run_logged(
            "uv-preflight",
            [
                str(WORK / "bin/uv"),
                "run",
                "--locked",
                "--all-extras",
                "python",
                "-c",
                code,
            ],
            WORK / "checkout",
            deadline,
            env,
        )
        exact_guard(WORK / "checkout", env, deadline)
        setup_guard(deadline)
        write_once(
            OUT / "setup-result.json",
            {
                "status": "passed",
                "utc": utc(),
                "elapsed_seconds": time.monotonic() - start,
                "work_bytes_du": disk_bytes(),
                "historical_head": HISTORICAL_HEAD,
                "operator_head": head,
                "path_changes": len(changes),
            },
        )
    except BaseException as exc:
        write_once(
            OUT / "setup-failure.json",
            {
                "status": "failed",
                "utc": utc(),
                "error_type": type(exc).__name__,
                "reason": str(exc),
                "elapsed_seconds": time.monotonic() - start,
                "work_bytes_du": disk_bytes() if WORK.exists() else None,
            },
        )
        raise
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous_handler)


def suite(head: str) -> None:
    result = json.loads((OUT / "setup-result.json").read_text())
    if result["status"] != "passed" or result["operator_head"] != head:
        raise RuntimeError("setup receipt not passed for this operator head")
    if (OUT / "suite-started.json").exists():
        raise RuntimeError("one complete suite already started; no retry")
    if command_output(["git", "rev-parse", "HEAD"], ROOT) != head:
        raise RuntimeError("operator HEAD changed")
    if command_output(["git", "status", "--porcelain=v1"], ROOT):
        raise RuntimeError("operator worktree dirty")
    tests = json.loads((ROOT / "configs/pr131-optional312-io-tests.json").read_text())
    if not isinstance(tests, list) or len(tests) != 82 or len(set(tests)) != 82:
        raise RuntimeError("fixed 82-file list mismatch")
    env = isolated_env()
    start = time.monotonic()
    deadline = start + SUITE_LIMIT
    write_once(
        OUT / "suite-started.json",
        {
            "utc": utc(),
            "owner_pid": os.getpid(),
            "head": head,
            "command": [
                str(WORK / "bin/uv"),
                "run",
                "--locked",
                "--all-extras",
                "pytest",
                "-q",
                *tests,
            ],
            "deadline_seconds": SUITE_LIMIT,
            "log": str(OUT / "optional312-full.log"),
        },
    )
    previous_handler = signal.signal(signal.SIGALRM, deadline_alarm)
    signal.setitimer(signal.ITIMER_REAL, SUITE_LIMIT - 2)
    try:
        exact_guard(WORK / "checkout", env, deadline)
        run_logged(
            "optional312-full",
            [
                str(WORK / "bin/uv"),
                "run",
                "--locked",
                "--all-extras",
                "pytest",
                "-q",
                *tests,
            ],
            WORK / "checkout",
            deadline,
            env,
            observe=True,
        )
        exact_guard(WORK / "checkout", env, deadline)
        text = (OUT / "optional312-full.log").read_text()
        passed = re.search(r"(\d+) passed", text)
        skipped = re.search(r"(\d+) skipped", text)
        if (
            passed is None
            or skipped is None
            or int(passed[1]) + int(skipped[1]) != 2601
        ):
            raise RuntimeError(
                "complete suite count does not match 2601 historical tests"
            )
        write_once(
            OUT / "suite-result.json",
            {
                "status": "passed",
                "utc": utc(),
                "elapsed_seconds": time.monotonic() - start,
                "passed": int(passed[1]),
                "skipped": int(skipped[1]),
                "source_fingerprint": SOURCE_SHA,
            },
        )
    except BaseException as exc:
        write_once(
            OUT / "suite-failure.json",
            {
                "status": "failed",
                "utc": utc(),
                "error_type": type(exc).__name__,
                "reason": str(exc),
                "elapsed_seconds": time.monotonic() - start,
            },
        )
        raise
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous_handler)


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
