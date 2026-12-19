# cooking-project

**Five weeknight dinners, one grocery haul, one prep day — generated, then checked against five
structural gates.**

Zoe Barrie's ["Ingredient Prep"](https://restaurantdropout.substack.com) method, quantified. She runs it by
hand every week: shop once, prep once, finish each dinner on its own night, and let as many ingredients as
possible appear in more than one dinner. This repository is that procedure written down as constraints, a
generator that searches a real recipe corpus for a week that satisfies them, and a validator that refuses a
week that doesn't.

**Nothing here has been cooked.** The gates are structural checks on a generated plan. They are not a claim
that the food is good — see [What these numbers mean](#what-these-numbers-mean).

**Not a programmer?** There is a plain-English tour with a generated week at
<https://rubinonico.github.io/portfolio/cooking.html>.

**Size it to the household.** `--serves 2` for a couple, `--serves 6` for a family: every quantity is
multiplied by `serves ÷ that dish's own serving count`, per dish. The week is identical at every size; the
shopping list is not. Counts round up to whole items and the row says so (`quantity_rounded_up`). See
`docs/PIPELINE.md`.

---

## Run it in two commands

No corpus, no downloads, no dependencies beyond Python 3.9+. `examples/example_pool.json` is a synthetic
pool — every row in it was written for this demo, so it ships.

```bash
python tools/plan_week_fc.py --pool examples/example_pool.json \
    --cuisines indian,mexican,thai --contract --out out/demo/week.json

python tools/validate_week.py out/demo/week.contract.json
```

Expected: five dinners, an aisle-grouped grocery list with quantities, and

```
C1 PASS   one haul
C2 PASS   day-1 Element on every dish that needs one
C3 PASS   serving-day finish on every dish
C4b PASS  shared ingredient pool
C5 PASS   cuisine span
ALL CONSTRAINTS PASS
```

The committed output of exactly that run is in [`examples/week-example.md`](examples/week-example.md), so
you can read the result without running anything.

**The real pipeline** replaces the example pool with a filtered Food.com corpus. That corpus carries no
licence and is not in this repository (`docs/PUBLISHING.md` explains why), so the three-command pipeline in
[`docs/PIPELINE.md`](docs/PIPELINE.md) needs it supplied locally first:

```
tools/build_fc_pool.py      # 490,457 rows → 429 Element + 2,911 decompress dinners
tools/plan_week_fc.py       # searches the pool: overlap, cuisine span, protein cap, one quick dinner
tools/validate_week.py      # the gate ladder; exit 0 or the week is rejected
```

## The five gates

| | Gate | Fails when |
|---|---|---|
| **C1** | One grocery haul | the week needs a second trip or a special order |
| **C2** | Day-1 Element in every dish | a dish is start-to-finish on its serving day |
| **C3** | Serving-day finish in every dish | a dish can only be cooked entirely in advance |
| **C4** | Shared ingredient pool | five dinners use five disjoint ingredient sets |
| **C5** | Cuisine span | the week collapses to one cuisine |

C2 and C3 are Barrie's Element / Full-Meal split. C4 is her *"several ingredients get used more than
once"*, measured with an IDF-weighted objective so sharing `salt` earns nothing and sharing `fish sauce`
earns a lot. The `notes` field of every contract restates the scope, and C2 is skipped only for a dish that
declares `day1_required: false` — the quick comfort dinner — and never for the whole week.

## What was measured, and what the numbers are

| Result | Value |
|---|---|
| Corpus filtered to real day-1 work | **429** Element dinners (prep ≥ 4 h, cook ≤ 45 m) |
| Quick comfort pool | **2,911** decompress dinners (prep ≤ 20 m, cook ≤ 30 m, ≤ 12 ingredients) |
| Generated week, 4 braises + 1 quick dinner | 5 dinners · 5 cuisines · **48 haul lines** (45 to buy + 3 assumed staples) · overlap **16.7%** |
| The same generator, 5 braises and no quick dinner | 41 haul lines · overlap **26.8%** |
| Cuisine span vs overlap (20-cuisine corpus) | K=2 → 0.536 · K=3 → 0.393 · K=4 → 0.279 |

Two findings survived every rebuild. **Overlap halves from two cuisines to four** — cuisines are close to
disjoint, so a multi-cuisine week buys variety by paying for it in shopping, which is why the generator caps
rather than maximises span. And the **quick comfort dinner is expensive**: trading one braise for a
20-minute dish dropped overlap from 26.8% to 16.7%. That is a real trade for the night it exists to fix,
not a regression.

## What these numbers mean

| Published as | **Not** published as |
|---|---|
| "the generated week satisfies five stated structural constraints" | "the meal plan works" |
| "26.8% of the week's ingredients are used by more than one dinner" | "efficient shopping" |
| "day-1 and serving-day phases derived from preparation and cooking times" | "verified instructions" |
| "the pool contains N dinners meeting stated filters" | "N recipes tested" |

**No dish has been cooked and tasted.** A green gate table describes structure. Whether the food is good is
a separate test that has not been run, and no amount of refactoring substitutes for it.

`docs/BUILD-LOG.md` carries this honestly, defects included: the eleven-entry defect ledger, and the claims
that were **withdrawn** with the numbers that refuted them — including one where I asserted that capping
ingredients improves overlap, which the next measurement contradicted.

## Layout

| Path | What it is |
|---|---|
| `PROJECT.md` | The requirements, pinned — including the original brief, verbatim and immutable |
| `docs/PIPELINE.md` | Runbook: four commands, what each stage may claim |
| `docs/BUILD-LOG.md` | The publishable narrative: what was measured, what broke, what stays unclaimed |
| `docs/CHANGELOG.md` | Dated change record + the defect ledger + withdrawn claims |
| `docs/PUBLISHING.md` | What may leave the machine, and why — written before anything was published |
| `larder/` | Library: corpus loaders, name normalisation, quantities, pantry, meal classification, decompress |
| `schema/week.schema.json` | The week contract the validator enforces — tracked, because the gates have to be runnable off this machine |
| `tools/` | Runners. `validate_week.py` is the gate implementation |
| `tests/` | Pipeline test, validator fixtures, and the synthetic demo run |
| `examples/` | The synthetic pool and its committed output |

Every module in `larder/` self-tests on import. That is deliberate: ingredient-name normalisation was the
single largest source of wrong numbers in this build — seven separate incidents — so a module that cannot
normalise refuses to print a number.

## Attribution

- The **method** — one grocery haul, a day-1 prep pass, serving-day finishing, shared ingredients — is
  **Zoe Barrie's** ("Restaurant Dropout", *Ingredient Prep*). This project quantifies and automates her
  procedure. It does not invent it, and it does not reproduce her paid material.
- The **stockable-form and trunk→branch taxonomy** are the author's own design, from a private working
  cookbook that is not part of this repository.
- [`epicure-mcp`](https://github.com/KAIKAKU-AI/epicure-mcp) (KAIKAKU.AI, MIT) supplied the independent
  cuisine-axis cross-check used in the research phase.

## What is not in this repository

`data/`, `sources/` and `out/` are excluded. Three of the four corpora carry **no stated licence** and one
is a **copyrighted book**, so no recipe rows, no pool files and no real week outputs are published here —
only code, aggregate statistics, and the synthetic example. `docs/PUBLISHING.md` is the rule set that
decided it.

## Licence

MIT — see [`LICENSE`](LICENSE). It covers the code and documentation here, not any corpus.
