# Status

- **Phase:** 0, Foundation ([docs/ROADMAP.md](docs/ROADMAP.md)). Step 1 is done.
- **Last done:** Phase 0, step 1. The seed is in `catalogue/`, moved by `tools/migrate_seed.py` with nothing changed. The schemas, `tools/check.py`, `tools/build.py`, and their tests are written, with a broken example for each rule in `tests/broken/`. [docs/CHECKS.md](docs/CHECKS.md) says how they fit together.
- **Next step:** the checkpoint due after step 1, then Phase 0, step 2: the `validate`, `shrank`, and `reader` workflows, and the change report.
- **Waiting on the maintainer:** the license, the contribution terms, and the wording about allergens. The data work goes ahead without them. Pull requests from outside contributors and the first release wait. Also waiting: making `validate`, `reader`, and `shrank` required checks once they exist, and a place outside this repository for the 300 hidden test lines.
- **Checkpoints:** the last was [01](docs/checkpoints/01-phase-0-step-1.md), held 2026-12-23. The next is due after Phase 0, step 4.

## Phase 0 so far

Step 1, run on 2026-12-23:

- `python3 tools/build.py` on the moved seed writes an `ingredient-taxonomy.json` that is the seed’s file byte for byte (SHA-256 `7143e321094d83b3219c2ce0c32e2e59f7bd089120b32f887b83dde9ddea043b`), a `substitutions.json` that is too, and an `allergen-table.json` with the same data in the standard layout. A test repeats this from `seed/` on every run.
- `python3 tools/check.py` ends with `0 errors, 59 warnings, 702 known faults of the starting data`. The faults are in `tests/seed-faults.json`: 605 entries with no `basis`, 77 claims with no source, 10 substitution notes that name an ingredient the swap doesn’t list, 6 trade names, and 4 listings of 2 groups in `exactMayNodes`. The warnings are 37 names with a hyphen and no spaced spelling, and 22 plurals.
- `python3 -m unittest discover -s tests` runs 42 tests, among them 108 broken examples that are each refused for the rule they name and no other, and 9 ordinary edits that must pass.
- A reviewer who didn’t write the change checked it twice before it was merged. The seed move was exact. The two reviews found eleven ways past the checker, each now closed with a broken example. The most serious: an `unknown` entry could leave dangling references in the built files, or leave its line reading as a food with fewer warnings; a survey on file was ignored for an entry with no basis; and a narrower `mayContain` on a child could drop its parent’s warning.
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
| 01 | 2026-12-23 | [Phase 0, after step 1](docs/checkpoints/01-phase-0-step-1.md) | No |

The next is due after Phase 0, step 4.

## Entries left `unknown`

None listed yet.

## `mayContain` items added on belief

None listed yet.

## Open questions

For the first checkpoint to put to the maintainer, each with a recommendation:

- `catalogue/ingredients/index.json` is a file the roadmap’s layout doesn’t show. It fixes the order the build reads the files in, which is what keeps the seed’s order.
- The shape of the records in `evidence/` is set by `schemas/evidence-survey.schema.json` and `schemas/evidence-label.schema.json`, ahead of `tools/survey.py`. A trade name’s label is kept as `evidence/fdc-<number>.json`.
- A `defined` entry needs no standard when its own name names everything it contains, as “peanut butter” does. The roadmap’s table allows this, and rule 5 could be read as asking for more.
- Where a source may come from is listed in `tools/rules.py`: the standards of identity at ecfr.gov, Codex standards at fao.org, and the pages of the FDA and two USDA agencies. Only a standard of identity or a Codex standard makes an entry `defined`. A FoodData Central page is refused as a source of contents.
- A `whole` entry and a group need no source to be listed under an allergen. A survey backs a `contains` only when the labels all but always declare what the item holds and the item brings nothing else.
- A substitution’s note may name the ingredient it replaces and a broader word for what it uses. The roadmap’s wording allows only `use` and `with`.
- A new entry under a parent that says `mayContain` must restate each item. The roadmap also lets it cite a source that rules the item out, and no field can say that yet. That needs the maintainer, since it is a new kind of claim.
- A survey with 10 or more labels from 3 or 4 makers is neither full nor thin by the thresholds as written, so the checker treats it as no survey.
- A weight’s `form` is one of chopped, packed, or sifted. Phase 2 will meet others, such as sliced and grated.
- A plain parent doesn’t warn about what a child holds through `contains` alone (see [docs/CHECKS.md](docs/CHECKS.md)). Bread, pasta, and fish are affected in the seed.
- On GitHub, only links to this project’s public home and to GitHub’s own actions pass the private-link rule.
- The allergen table keeps its own `version`, 1, apart from the catalogue’s.
- The two warnings are noisy on the seed: 59 in all, many for words nobody writes that way.
