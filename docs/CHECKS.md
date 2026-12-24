# The checks, and how to run them

[ROADMAP.md](ROADMAP.md) says what the checks are for. This page says how they are built and run. Everything is Python 3, standard library only.

```
python3 tools/check.py                 check the catalogue
python3 tools/build.py                 build the app's files into dist/
python3 -m unittest discover -s tests  run the tools' own tests
python3 tools/report.py --base DIR     say what changed since the copy of main in DIR
python3 tools/reader.py                run the built catalogue through the app's reader
```

## What is where

| Path | What it does |
| --- | --- |
| `tools/check.py` | Reads every file, then runs the rules about files, IDs, and the tree |
| `tools/rules.py` | The rules about what entries say: basis, sources, surveys, names, aisles, swaps, and trade names |
| `tools/catalogue.py` | Reads and writes the files, folds names, and works out contents and allergens as the app does |
| `tools/schema.py` | A small JSON Schema validator. It refuses a schema that uses a keyword it doesn’t know. |
| `tools/build.py` | Writes the three files the app ships, each with its SHA-256 |
| `tools/report.py` | The change report: what a pull request adds, moves, and loosens |
| `tools/reader.py` | Runs every name through the app’s own reader and compares the answers |
| `.github/workflows/` | The checks that run on a pull request: `validate`, `shrank`, `reader`, and `serial comma` |
| `tools/migrate_seed.py` | Moved `seed/` into `catalogue/` once, changing nothing. It is kept as the record. |
| `schemas/` | One schema per kind of file. The order of a schema’s properties is the order of the file’s keys. |
| `tests/fixture/` | A small, made-up catalogue that passes every check |
| `tests/broken/` | One file per way of breaking the fixture, with the rule that must refuse it and why |
| `tests/allowed/` | Ordinary edits to the fixture that must pass, so no rule cries wolf |
| `tests/seed-faults.json` | The rules the untouched starting data breaks |

## Rules and their broken examples

Every rule has a short code, such as `source-missing`, which the checker prints with the entry it found. Each file in `tests/broken/` names a rule, says why it matters, and lists the edits that break the fixture. The tests refuse a rule that has no broken example, and a broken example that fails for any rule but its own.

To add a rule: write the broken example first, watch the test fail, then write the rule. Then try the rule on a copy of the real catalogue with a fault planted in it, since the fixture is small. When a rule refuses something it should allow, add that edit to `tests/allowed/` with the fix.

## The checks on a pull request

Three workflows run on GitHub’s hosted Linux runner, with read-only permissions and the checkout action pinned to a commit. Each checks out the pull request and, beside it, `main` as the pull request found it.

**`validate`** runs the tools’ own tests, then `tools/check.py --base` with the copy of `main`, then the build. Given `--base`, the checker also:

- refuses a fault added to `tests/seed-faults.json`;
- refuses any change under `seed/`, since every later check measures against it;
- prints only the warnings that the copy of `main` doesn’t give under the same rules, so a new one isn’t lost among those that stood before. The pull request gives the reason for each.

**`shrank`** runs `tools/report.py --approval`. The report builds both catalogues and lists:

- every ingredient whose contents or allergens shrank, worked out as the app does;
- every name that read as one thing and now reads as another that holds less. This covers a new name or alias, read as the last build read it, and a name whose entry or alias went away;
- every ingredient that leaves the build, because its `basis` became `unknown`. Its own lines go unread, and a line that names it beside another word reads as that word alone;
- for reading, not approval: entries and names added, moved, retired, and removed, allergens that grew, names that read differently, and weights that moved by more than 10%.

The first three are loosenings. While the report lists one, the check fails until the pull request carries the label the report names, such as `loosening approved 1a2b3c4d5e6f`. The maintainer adds it. The last word is a fingerprint of the list, so the approval stops counting when the list changes. It is a label and not a review because GitHub doesn’t let the author of a pull request approve it, and not a line in the description because the author of a pull request can edit that. Only someone who may write to the repository can add a label.

The workflow runs `main`’s copy of `tools/report.py`, so a pull request can’t change the judge of its own data. A pull request that changes the report is tested by the report’s own tests.

A more exact name always rules something out. With “egg bread” added as a name for brioche, the line no longer may be a bagel, and the report lists that as a loosening. It is listed because a wrong narrowing is how a warning gets lost.

**`reader`** runs `tools/reader.py`. It downloads the app’s reader program at a pinned SHA-256, gives it the built tree and allergen table, and has it read every name and alias of every ingredient the build keeps. It fails when the program refuses the tree, when a name doesn’t read as its own entry or leaves a word over, or when the program and `tools/catalogue.py` find different allergens in a line. The test lines of Phase 0, step 4 will go through the same run. A retired entry’s names are left out, since the program doesn’t know `status` yet.

Making the three checks required is a repository setting, and only the maintainer can change it.

## The order of the files

`catalogue/ingredients/index.json` lists the ingredient files in the order the build reads them. Within that order every entry comes after its parents, because the app reads the tree from the top. Entries under one parent keep the order they have there, and the app lists them in that order. A file that the index doesn’t list fails the check.

## The starting data’s faults

The untouched seed breaks some rules: no entry has a `basis`, six aliases are trade names, two groups sit in `exactMayNodes`, 77 claims have no source, and ten substitution notes name an ingredient the swap doesn’t list. `tests/seed-faults.json` lists each one by entry, rule, and the part of the entry that breaks the rule. The checker lets exactly those through.

- A fault that is fixed must come off the list, or the check fails.
- Nothing may be added. `--base-faults` compares the list with an older copy and fails when it has grown. The `validate` workflow passes it the copy from `main`.
- A listed fault covers one part of one entry. A new unsourced claim on the same entry still fails.

The list is empty at the end of Phase 1.

`seed/densities.json` has no place in the new layout, so it stays in `seed/` alone. Phase 2 replaces its figures with sourced weights on the entries.

## What the checker can’t see yet

- **A quiet loosening.** Taking an entry out of an allergen class, or dropping a `contains`, passes `tools/check.py`. The `shrank` check in Phase 0, step 2 is what catches it, by comparing the built catalogue with the last one on `main`. Until it exists, the reviewer does.
- **A brand name it hasn’t been told about.** `brand-name` knows the names in `tools/rules.py` and in `catalogue/trade-names.json`. A reviewer who meets another adds it there.
- **A made food marked `whole`.** Nothing but a label survey on file says an entry is a made food.

## Allergens

`catalogue.Tree.allergens` works out what a line holds from the entries it names, as the app does. It doesn’t read lines: how a line splits into ingredients is the app’s business, and the app’s own reader program is the authority on it (see “The app’s own reader” in the roadmap).

An entry left out of the build should leave its lines unread. It doesn’t when another name matches inside its own: with soy milk left out, “soy milk” reads as milk. The `unknown-misread` rule reads each left-out name against the built names, and fails when what it reads as lacks a warning the entry would give.

The rules that compare an entry with a survey or a trade name’s label work on the entries the build keeps. An entry whose basis is `unknown` is left out of the built files, so nothing is credited with a warning that only such an entry would bring.

One thing to know: a plain parent may hold a class only when an entry in the class’s `nodes` sits under it. Three kinds of child don’t reach their parent:

- a child that holds the class through `contains` alone;
- a child listed in the class’s `mayNodes`;
- a child whose only tie to the class is a second parent.

Plain “oil” may hold peanuts because peanut oil is listed under peanuts. Plain “bread” gives no egg warning, though brioche contains egg, until bread says `mayContain`.
