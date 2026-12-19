"""The demo path must work on a machine with no corpus.

    python tests/test_example_run.py       # stdlib only

This is the reader's first command, so it is the one that has to be true. It builds a week from the
synthetic pool in `examples/` (invented rows only — nothing corpus-derived) and puts it through the
same validator the real pipeline uses. Two things are asserted that a shape-only test would miss:

1. **The contract cannot borrow the real corpus's provenance.** A demo run must name
   `examples/example_pool.json` as its source and say SYNTHETIC, or a published sample week reads as a
   real one.
2. **Gate results are recomputed, not read.** The validator is run as a subprocess and must exit 0 —
   a generator claiming PASS in its own output proves nothing (that was the week-001 defect).
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
POOL = ROOT / "examples/example_pool.json"
OUT = ROOT / "out/_test/week-example.json"
FAILURES: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    print(f"  {'PASS' if cond else 'FAIL'}  {name}" + (f"  — {detail}" if detail and not cond else ""))
    if not cond:
        FAILURES.append(name)


def main() -> int:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    ap = [PY, "tools/plan_week_fc.py", "--pool", str(POOL.relative_to(ROOT)),
          "--cuisines", "indian,mexican,thai", "--contract", "--out", str(OUT.relative_to(ROOT))]
    r = subprocess.run(ap, cwd=ROOT, capture_output=True, text=True)
    check("generator runs on the example pool", r.returncode == 0, (r.stderr or r.stdout)[-400:])

    contract = OUT.with_suffix(".contract.json")
    check("contract file written", contract.exists())
    if not contract.exists():
        print(f"\n{len(FAILURES)} FAILURE(S)")
        return 1

    doc = json.loads(contract.read_text(encoding="utf-8"))
    check("week has 5 dinners", doc["meals_per_week"] == 5 or len(doc["dishes"]) == 5,
          f"{doc.get('meals_per_week')} / {len(doc['dishes'])}")
    check("provenance names the example pool", "examples/example_pool.json" in doc["notes"])
    check("provenance says SYNTHETIC", "SYNTHETIC" in doc["notes"])
    check("no corpus claim leaked in", "Food.com" not in doc["notes"])

    v = subprocess.run([PY, "tools/validate_week.py", str(contract.relative_to(ROOT))],
                       cwd=ROOT, capture_output=True, text=True)
    check("validator exit 0", v.returncode == 0, (v.stdout or v.stderr)[-400:])
    for gate in ("C1", "C2", "C3", "C4b", "C5"):
        check(f"{gate} reported", gate in v.stdout)
    check("validator says all constraints pass", "ALL CONSTRAINTS PASS" in v.stdout, v.stdout[-300:])

    if FAILURES:
        print(f"\n{len(FAILURES)} FAILURE(S): {FAILURES}")
        return 1
    print("\nALL CHECKS PASS — the demo path runs with no corpus")
    return 0


if __name__ == "__main__":
    sys.exit(main())
