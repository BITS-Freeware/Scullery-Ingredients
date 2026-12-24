# Checkpoint 03: Phase 0, at the gate

- **Date:** 2026-12-24
- **Covers:** pull requests 18 to 37, merged since checkpoint 02.
- **Held because:** the schedule, at the Phase 0 gate.

## Verdict

Phase 0 is sound, and no entry has changed. Phase 1 may start, with its table and Produce, but it can’t finish as planned: in a trial, 87 seed entries have no basis the rules allow. One threshold could also hide an allergen: a full survey clears harissa although 1 of its 13 labels lists wheat (question 2).

## Audit of the sample

The lines are `random.Random(3).sample(rows, 20)` over the rows of `tests/lines/cooks/*.tsv` in file order. The entries are `random.Random(3).sample(ingredients, 10)` in the order of `index.json`. Allergens were judged from knowledge.

| Drawn | Result |
| --- | --- |
| 20 test lines | No fault in an expectation. The app misses a class in three, and warns of more in one. |
| The nine lines in `differ.tsv` | Each reason is right. None of the seven stand-in and choice lines passes as correct. |
| `lentil`, `porcini`, `marjoram`, `ground-chicken` | Pass the parent test. `whole`. |
| `cheddar`, `peanut-butter` | Pass. `defined`, by a federal standard. |
| `sun-dried-tomato` | Fails under tomato. A made food: 2 of 13 labels in the trial list milk, and the seed says nothing. |
| `hot-sauce` | Passes. `surveyed`. Soy is just under 5% in the pilot, and just over it once the alias “sriracha” is a term. |
| `cotija` | Passes. A made food with 2 labels, so no survey. |
| `beer` | Passes. No survey may clear it, and no allowed standard covers it (question 3). |

The style guide has three stale passages: example 2 says a curly apostrophe ends a word, “Where an entry goes” quotes a roadmap sentence since corrected, and example 6 leaves open what rule 3 now answers.

## Counts

| Measure | Since the last checkpoint | In all |
| --- | --- | --- |
| Entries changed | 0 | 0 |
| Faults caught by a check | None recorded | 0 |
| Faults caught by the reviewer | 7 hidden expectations, and several in the survey tool (no total recorded) | Those, and the counts in reports 01 and 02 |
| Faults caught by the maintainer | None recorded | 0 |
| Score, public test lines | 672 of 1,200 correct; 741 read but for preparation words | 673 before “plain bagels” was corrected |
| Score, hidden test lines | 19 of 300 correct; 34 read but for preparation words | The same |
| Entries left `unknown` | 0 | 0 |
| `mayContain` items added on belief | 0 | 0 |
| Items sent to the maintainer | 16 questions from checkpoints 01 and 02, all answered | Those, and merging |
| Time and cost per batch | Never recorded | |

Run again: 232 tests pass; the checker gives 0 errors, 45 warnings, and 702 known faults; and the app reads all 1,455 names as expected.

**A trial for Phase 1.** Sorted by judgment, 313 of the 605 ingredients are made foods, not “about 200”. Of those, 82 probably have a federal standard, 17 are alcoholic drinks, and 214 need a survey. `tools/survey.py` ran 209 of them in about 4 minutes, with each entry’s own names as terms. With the pilot’s terms where it had them, 211 foods gave 110 full surveys, 47 thin ones, and 54 with none. This is a first guess: terms matter (imitation crab found 3 labels here and 23 in the pilot), and Codex wasn’t tried.

## Lessons

The 12 open lines, in order:

| Line | Becomes |
| --- | --- |
| 1: a survey that loses a warning by growing | Question 2 |
| 2: “wheat-free tamari” | Dropped: the tests have it |
| 3, 4: patterns that drop words, and labels’ own statements | Rule H |
| 5: which labels count | Rule I |
| 6: the two sets’ forms | Dropped: settled by checkpoint 02’s question 2 |
| 7: preparation words fit the first set | Stays open until the first checkpoint of Phase 3. A longer list loosens that gate, so it will need the maintainer. |
| 8: “one or two eggs” | A report to the app, with “half & half” |
| 9: the direction of an excuse | Dropped: `reader` checks it |
| 10: any page in the standards’ parts counts | Change 4 |
| 11: open pull requests that collide | Rule J |
| 12: a test that can’t reach its rule | Rule K |

## The rules

None was broken. For “How to work”:

- **H:** “A change to `tools/labels.py` is run over every label in the download against the version before, and the reviewer reads the lost classes.”
- **I:** “The reviewer reads a survey’s terms, and tries others when the survey isn’t full or clears a food.”
- **J:** “Try all open pull requests together before calling any ready.”
- **K:** “Break a new rule on purpose, and see its test fail.”

**Merging and deciding.** Pull requests are now merged for the maintainer, so a merge no longer shows a decision. Proposed for “Checkpoints” (question 5):

- “A checkpoint proposes and never decides. The maintainer decides, in his own words and recorded in `STATUS.md`: anything on the ‘Stop and ask’ list, any change that lets through what a rule or a check stops today, and every question a report asks. Any other proposed change may be merged once a reviewer who didn’t write it agrees that it is none of these.”
- “At a gate, the next phase waits until the report is merged and the maintainer has answered each question that phase rests on. A merge by anyone else is never an answer, and the approval label stays his alone.”

**One-ingredient foods.** The wording isn’t clear. `whole` covers “a plain cut or form”, yet the checker refuses it on any entry with a `contains`. So rice flour can be `whole` and almond flour can’t, and an egg yolk moved out from under egg would need a label survey (question 4). Fourteen ground, pressed, or rendered entries are affected. Lard has a standard. Of the other 13, five have a full survey, almond flour among them, four a thin one, and four none.

## The plan

**Before the first entry changes:**

1. `version.json` goes to 3.
2. The table is approved and on `main` as a tab-separated file: entry, parent now, new parent, second parents, what it stops holding, each warning the old parent loses, the new `contains`, and the test lines that change. By judgment 64 entries fail: 24 in Pantry, 20 in Meat, 6 in Seafood, 5 each in Produce and Drinks, and 4 elsewhere.
3. The change report reads that table, and has been attacked.

**Order and size.** Up to 75 entries in a pull request of mostly whole foods, and up to 30 where most are made foods.

1. Vegetables (72), then fruit and herbs (49). Only 5 are made foods.
2. Flours and sweeteners (26), moved up from Pantry, so the first checkpoint sees standards, surveys, and moves.
3. Meat (71) and Seafood (34), then Dairy and Eggs (57) and Nuts and Seeds (19).
4. The rest of Pantry (208), with a checkpoint halfway: Pantry and Spices together pass the limit of 250.
5. Spices (47), then Drinks (22).

**Surveys first.** In 49 test lines the app reads the food and misses a class: soy in 27, wheat in 22, milk in 13, sesame in 8, and egg in 7. Survey those foods before their batch, even where a standard exists: breads, crackers, chocolates, tortillas, stocks, imitation crab, gochujang, oyster sauce, chili oil, and za’atar. Add a `mayContain` on belief where the survey isn’t full.

**The next checkpoint** looks first at foods a survey cleared, then at the terms behind them, then at entries with no basis. Record each batch’s time and cost.

## Questions for the maintainer

1. **What happens to a seed entry with no basis the rules allow?** The trial has 87: 70 foods, such as pancetta, cotija, and garam masala, and 17 drinks. The checker refuses `unknown` for 62 of them, because their lines would lose a warning or read as other foods. The other 25 would stop being read. Recommend: build the catalogue’s half of the approved mark now, so that an `unknown` entry stays in the build, marked, with its names and warnings. The first release then waits until the app knows the mark.
2. **In a full survey of fewer than 20 labels, should a class that any label declares stay a `mayContain`?** Recommend yes. One label there is already over 5%, and only the two-maker rule drops it. This adds a warning to 13 of the trial’s 27 such foods, and to harissa (wheat). It only tightens.
3. **May 27 CFR parts 4 and 5, the federal standards of identity for wine and spirits, count as standards?** Recommend yes. Counsel says a label survey can’t clear an alcoholic drink, so all 17 are stuck today. Beer isn’t in those parts and would stay `unknown`.
4. **May a plain part of one food be `whole` and still say what it contains?** Recommend yes, for a part that is only cut, separated, or dried, such as egg yolk or chicken liver, with one `contains` that is itself `whole`. Ground, pressed, and rendered foods, such as almond flour, keep needing a standard or a survey.
5. **Does the wording under “Merging and deciding” keep for you what you want to decide?** Recommend yes.

## Changes proposed

Each to be opened as its own pull request. No answer needed:

1. `docs/ROADMAP.md`: rules H to K.
2. `docs/ROADMAP.md`: the Phase 1 order, sizes, extra checkpoint, and count of made foods.
3. `docs/STYLE.md`: the three stale passages.
4. `tools/check.py`: a `defined` entry’s source names its section or Codex standard, and a general part is refused.
5. `catalogue/version.json`: to 3.
6. `tools/report.py`: read the Phase 1 table. The table itself needs approval.
7. `docs/LESSONS.md`: settle the lines above, all but line 7.

Needs an answer, each in the roadmap and the tools it touches:

8. The mark on `unknown` entries (question 1).
9. The small-survey rule (question 2).
10. 27 CFR parts 4 and 5 (question 3).
11. `whole` with one `contains` (question 4).
12. Who decides and who merges (question 5).
