# Status

- **Phase:** 0, Foundation ([docs/ROADMAP.md](docs/ROADMAP.md)). Step 1 is done.
- **Last done:** Phase 0, step 1. The seed is in `catalogue/`, moved by `tools/migrate_seed.py` with nothing changed. The schemas, `tools/check.py`, `tools/build.py`, and their tests are written, with a broken example for each rule in `tests/broken/`. [docs/CHECKS.md](docs/CHECKS.md) says how they fit together.
- **Next step:** the checkpoint due after step 1, then Phase 0, step 2: the `validate`, `shrank`, and `reader` workflows, and the change report.
- **Waiting on the maintainer:** the license, the contribution terms, and the wording about allergens. The data work goes ahead without them. Pull requests from outside contributors and the first release wait. Also waiting: making `validate`, `reader`, and `shrank` required checks once they exist, and a place outside this repository for the 300 hidden test lines.
- **Checkpoints:** none held yet. The next is due now, after Phase 0, step 1.

## Phase 0 so far

Step 1, run on 2026-12-23:

- `python3 tools/build.py` on the moved seed writes an `ingredient-taxonomy.json` that is the seed’s file byte for byte (SHA-256 `7143e321094d83b3219c2ce0c32e2e59f7bd089120b32f887b83dde9ddea043b`), a `substitutions.json` that is too, and an `allergen-table.json` with the same data in the standard layout. A test repeats this from `seed/` on every run.
- `python3 tools/check.py` ends with `0 errors, 22 warnings, 701 known faults of the starting data`. The faults are in `tests/seed-faults.json`: 605 entries with no `basis`, 77 claims with no source, 9 substitution notes that name an ingredient the swap doesn’t list, 6 trade names, and 4 listings of 2 groups in `exactMayNodes`.
- `python3 -m unittest discover -s tests` runs 39 tests, among them 55 broken examples that are each refused for the rule they name and no other.
- Tried ahead of the gate: the app’s reader program accepts the built tree, reads each of the 605 seed ingredients’ names as that ingredient, and finds the same allergens for each as `tools/catalogue.py` does. The gate repeats this in the `reader` workflow.

## Gates

| Phase | Gate passed | Evidence |
| --- | --- | --- |
| 0. Foundation | No | |
| 1. Review the seed | No | |
| 2. Weights | No | |
| 3. New ingredients | No | |
| 4. Substitutions | No | |
| 5. First release | No | |

## Checkpoints

| No. | Held | Report | Merged |
| --- | --- | --- | --- |

None held yet.

## Entries left `unknown`

None listed yet.

## `mayContain` items added on belief

None listed yet.

## Open questions

For the first checkpoint to put to the maintainer, each with a recommendation:

- `catalogue/ingredients/index.json` is a file the roadmap’s layout doesn’t show. It fixes the order the build reads the files in, which is what keeps the seed’s order.
- The shape of the records in `evidence/` is set by `schemas/evidence-survey.schema.json` and `schemas/evidence-label.schema.json`, ahead of `tools/survey.py`. A trade name’s label is kept as `evidence/fdc-<number>.json`.
- A `defined` entry needs no standard when its own name names everything it contains, as “peanut butter” does. The roadmap’s table allows this, and rule 5 could be read as asking for more.
- The hosts a source may come from are listed in `tools/rules.py`: the federal standards and agency pages, FoodData Central, and Codex Alimentarius.
- A weight’s `form` is one of chopped, packed, or sifted. Phase 2 will meet others, such as sliced and grated.
- A plain parent doesn’t warn about what a child holds through `contains` alone (see [docs/LESSONS.md](docs/LESSONS.md)). Bread, pasta, and fish are affected in the seed.
- The allergen table keeps its own `version`, 1, apart from the catalogue’s.
