"""The grocery haul must match the household, not the recipe's default.

    python tests/test_serves.py          # stdlib only, no corpus needed

A couple and a family of six eat the same week, so the shopping list is the only thing that may change.
What this asserts, and why each assertion exists:

1. **The week is identical.** Same seed, different `--serves`, same dish_ids. If scaling the shop changed
   the selection, the two numbers would not be comparable and a "family size" control would be a lottery.
2. **Quantities scale linearly.** 2 → 4 doubles, 4 → 6 multiplies by 1.5. This is the whole feature; a
   silent factor of 1 is exactly the bug the feature exists to fix (`--serves` used to be a label that
   reached the contract and nothing else).
3. **Counts buy whole items.** 4.5 cans cannot be bought, so the list says 5 and the row carries
   `quantity_rounded_up`. Volume and weight keep their fraction.
4. **Each dish uses its own serving count.** The factor is serves ÷ that dish's `servings`, per dish, so a
   week mixing a 2-serving and a 6-serving recipe is not scaled by one week-wide number.
5. **The validator still passes at every household size.** Scaling must not be able to break C1.
6. **A stated serving count is never overridden.** `--assume-servings` exists only for the 38% of real pool
   rows that state none; the example pool states all of them, so the fallback must move nothing here.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
POOL = "examples/example_pool.json"
OUT = ROOT / "out/_test"
FAILURES: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    print(f"  {'PASS' if cond else 'FAIL'}  {name}" + (f"  — {detail}" if detail and not cond else ""))
    if not cond:
        FAILURES.append(name)


def plan(serves: int) -> dict:
    out = OUT / f"serves{serves}.json"
    r = subprocess.run([PY, "tools/plan_week_fc.py", "--pool", POOL,
                        "--cuisines", "indian,mexican,thai", "--serves", str(serves),
                        "--contract", "--out", str(out.relative_to(ROOT))],
                       cwd=ROOT, capture_output=True, text=True)
    check(f"serves={serves} generates", r.returncode == 0, (r.stderr or r.stdout)[-300:])
    p = json.loads(out.read_text(encoding="utf-8"))
    v = subprocess.run([PY, "tools/validate_week.py", str(out.with_suffix(".contract.json").relative_to(ROOT))],
                       cwd=ROOT, capture_output=True, text=True)
    check(f"serves={serves} validates", v.returncode == 0, v.stdout[-200:])
    return p


def qty(p: dict, ing: str) -> str:
    return next(r["quantity"] for r in p["grocery_haul"] if r["ingredient"] == ing)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    two, four, six = plan(2), plan(4), plan(6)

    names = [[d["dish_id"] for d in p["dishes"]] for p in (two, four, six)]
    check("same week at every household size", names[0] == names[1] == names[2], str(names))
    check("serves recorded on the plan", [p["serves"] for p in (two, four, six)] == [2, 4, 6])

    # Weight scales exactly: the corpus row and the example pool both state servings.
    check("chicken 2 people = 3.3 lb", qty(two, "chicken thigh") == "3.3 lb", qty(two, "chicken thigh"))
    check("chicken 4 people = 6.6 lb", qty(four, "chicken thigh") == "6.6 lb", qty(four, "chicken thigh"))
    check("chicken 6 people = 9.9 lb", qty(six, "chicken thigh") == "9.9 lb", qty(six, "chicken thigh"))

    # Volume keeps its fraction; counts round up and say so.
    check("rice scales 2 / 4 / 6 cups",
          [qty(p, "rice") for p in (two, four, six)] == ["2 cups", "4 cups", "6 cups"],
          str([qty(p, "rice") for p in (two, four, six)]))
    cans = [qty(p, "coconut milk") for p in (two, four, six)]
    check("cans round up to whole items", cans == ["2 can", "3 can", "5 can"], str(cans))
    row6 = next(r for r in six["grocery_haul"] if r["ingredient"] == "coconut milk")
    check("rounding is flagged on the row", row6["quantity_rounded_up"] is True, str(row6))
    row2 = next(r for r in two["grocery_haul"] if r["ingredient"] == "chicken thigh")
    check("an exact line is not flagged", row2["quantity_rounded_up"] is False, str(row2))

    # Per-dish factor, not one week-wide number.
    factors = {d["servings"]: d["scale_factor"] for d in six["dishes"]}
    check("factor = serves / dish servings", all(abs(f - 6 / s) < 1e-6 for s, f in factors.items()
                                                if s), str(factors))

    # Every dinner says where its serving count came from, and a stated count is never overridden by
    # --assume-servings: the fallback exists only for rows that state nothing (38% of the real Element pool).
    check("every dish carries a scale basis",
          all(d.get("scale_basis") for d in six["dishes"]), str([d.get("scale_basis") for d in six["dishes"]]))
    check("the example pool is all stated counts",
          all(d["scale_basis"] == "stated" for d in six["dishes"]),
          str(sorted({d["scale_basis"] for d in six["dishes"]})))
    forced = OUT / "assume9.json"
    subprocess.run([PY, "tools/plan_week_fc.py", "--pool", POOL, "--cuisines", "indian,mexican,thai",
                    "--serves", "6", "--assume-servings", "9", "--out", str(forced.relative_to(ROOT))],
                   cwd=ROOT, capture_output=True, text=True)
    forced_plan = json.loads(forced.read_text(encoding="utf-8"))
    check("--assume-servings does not touch a stated count",
          all(abs(a["scale_factor"] - b["scale_factor"]) < 1e-9
              for a, b in zip(six["dishes"], forced_plan["dishes"])),
          str([d["scale_factor"] for d in forced_plan["dishes"]]))

    if FAILURES:
        print(f"\n{len(FAILURES)} FAILURE(S): {FAILURES}")
        return 1
    print("\nALL CHECKS PASS — the haul follows the household")
    return 0


if __name__ == "__main__":
    sys.exit(main())
