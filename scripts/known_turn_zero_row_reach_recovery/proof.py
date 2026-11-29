"""Fictional-only four-child PR128 row-diagnostic proof."""

import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from known_turn_clipped_transfer.native import save

from known_turn_zero_row_reach_recovery.gate import (
    clean_head,
    require_source,
    source_fingerprint,
)


def run(root: Path, output: Path) -> None:
    """Check toy rank/identity in four distinct serial Python processes."""
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_source(root, fingerprint)
    output.mkdir(parents=True, exist_ok=False)
    start = time.perf_counter()
    pids: list[int] = []
    code = """import os,sys,numpy as np
sys.path.insert(0,'scripts')
from known_turn_zero_row_reach.math import changed_rows,fixed_selection
from known_turn_zero_row_reach_recovery.child import selected_identity
from unittest.mock import patch
a=np.array([[.5,.5],[.25,.75]])
b=np.array([[.8,.2],[.25,.75]])
changed,zero,tv=changed_rows(a,b,b,np.array([[0.,0.],[1.,1.]]),np.ones((2,2)))
assert changed.tolist()==[True,False] and zero.tolist()==[True,False]
selected,extra=fixed_selection(changed,['TURN','RIVER'],tv,np.array([.2,0.]),np.zeros(2),np.zeros(2),np.zeros(2))
assert selected==[0] and extra==[]
fake={'exact_info':0,'board':['As','Jc','5d','3h'],'legal_actions':['fold','call']}
target='known_turn_zero_row_reach_recovery.child.full_row_identity'
with patch(target,return_value=fake):
    identity=selected_identity(None,0)
assert dict(exact_info=0,**identity)['exact_info']==0
assert 'exact_info' not in identity and identity['legal_actions']==['fold','call']
print(os.getpid())
"""
    for index in range(4):
        result = subprocess.run(
            [sys.executable, "-c", code],
            cwd=root,
            check=True,
            capture_output=True,
            text=True,
            timeout=30,
        )
        pid = int(result.stdout.strip())
        if pid in pids:
            raise ArithmeticError("toy serial child PID reused")
        pids.append(pid)
        save(
            output / f"toy{index:02d}.json",
            dict(pid=pid, stdout=result.stdout, stderr=result.stderr),
        )
    record: dict[str, Any] = dict(
        status="proof_passed",
        head=head,
        source_fingerprint=fingerprint,
        child_pids=pids,
        elapsed_seconds=time.perf_counter() - start,
        real_policy_opened=False,
        real_score_opened=False,
        reference_called=False,
    )
    if record["elapsed_seconds"] >= 180:
        raise TimeoutError("fictional proof exceeded fixed whole cap")
    save(output / "result.json", record)
