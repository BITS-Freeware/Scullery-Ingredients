# Checkpoint 02: Phase 0, after step 4

- **Date:** 2026-12-24
- **Covers:** pull requests 13 to 16: Phase 0, steps 2 to 4, and the repair of `shrank`.
- **Held because:** the schedule, after step 4.

## Verdict

The work is sound, and steps 5 and 6 may go on. The gate can’t pass as written: the tools and the app differ on 11 test lines, and nine of those come from ways of reading that the roadmap doesn’t describe. The tools also have a fault of their own at punctuation, which should be fixed before Phase 1.

## Audit of the sample

No entry has been written, so the draw is 20 test lines and 10 seed names. The lines are `random.Random(2).sample(rows, 20)` over the rows of `tests/lines/cooks/*.tsv` in file order. The names are `random.Random(2).sample(ids, 10)` over the 605 ingredient IDs in seed order. Allergens here were judged from knowledge, which is not a source.

| Drawn | Result |
| --- | --- |
| “plain bagels” | Expects wheat alone. “Sandwich bread” may hold milk, egg, soy, and sesame, and packaged bagels are much the same. The app’s sesame warning looks right and the line short. |
| “atta flour” | Wheat is right. `reads` could name `flour`. |
| The other 18 lines | No fault seen in the expectation. The app gets 6 of them wrong (Taleggio, black pudding, dark chocolate, dried red chiles, Thai bird chiles, and cream of chicken soup). |
| `bratwurst` | Reads as itself, with no warning. Belief: some hold milk or wheat. Phase 1 surveys it. |
| `masa-harina` | Reads as itself. Fails the parent test under flour. |
| The other 8 names | Each reads as itself with nothing left over: serrano, acorn squash, lime, berry, crab, blue cheese, wonton wrapper, and whiskey. |

No check could have caught the bagel line. It is listed under “warns of more”, which has 71 lines, and reading that list is what finds such lines.

## Counts

| Measure | Since the last checkpoint | In all |
| --- | --- | --- |
| Entries changed | 0 | 0 |
| Faults caught by a check | None recorded | 0 |
| Faults caught by the reviewer | 9 holes in step 2, 3 faults in step 3, and 95 lines corrected in step 4 | Those, and 11 holes in step 1 |
| Faults caught by the maintainer | None recorded | 0 |
| Score, public test lines | 673 of 1,200 (the first score) | 673 |
| Score, hidden test lines | None yet (step 5) | |
| Entries left `unknown` | 0 | 0 |
| `mayContain` items added on belief | 0 | 0 |
| Items sent to the maintainer | Checkpoint 01’s eight questions and six changes, all open | The same, and merging (answered yes) |
| Time and cost per batch | Not measured | |

Run again for this report: 139 tests pass, the checker gives 0 errors, and the app reads all 1,455 names as expected.

## Lessons

Checkpoint 01 dealt with the lines dated 2026-12-23, and its pull request for them is still open. The 20 lines dated 2026-12-24, in order:

| Open lines | Becomes |
| --- | --- |
| 1, 3: approvals, and judges a change can edit | Rule E |
| 2: exact names counted as loosenings | Question 6 |
| 4, 6, 8: names in longer lines, and fixes shaped like the attack | Dropped: `tests/fuzz_report.py` covers the first, and checkpoint 01’s rule C the rest |
| 5: fingerprint of a short form | Dropped: fixed, with a test |
| 7, 10: a test that shares the tool’s blind spot | Rule F |
| 9: marks inside a name | Change 1 |
| 11: a trigger the platform refused | Rule E, and question 8 |
| 12: “cow s milk” | Question 4 |
| 13: a shortened example | Dropped: the style guide is fixed |
| 14: almond flour | Question 5 |
| 15: how the app reads a line | Question 1 |
| 16: “half & half” | Question 2, and a report to the app |
| 17: long aliases | A worked example for the style guide |
| 18: preparation words | Question 2 |
| 19: alcohol | Question 3 |
| 20: 74 lines that expected too little | Rule G |

## The rules

None of the eight was broken. “How to work” and the gates were silent on these:

- **E:** “Ask of every check what the change it judges controls. A workflow that can’t be tried before merge goes in alone, with its first run watched.”
- **F:** “A change to how lines are read is reviewed with a reader that shares no code with the tools.”
- **G:** “A set of expectations is reviewed whole, never by sample.”
- **The Phase 3 gate** says nothing of a line that is misread, or read as nothing. 18 of the 32 misread lines leave no word over, so they would count as read in full. Wording is in question 2.

**The 11 lines.** Two are the tools’ own fault: “2% milk”, which is an alias the tools can’t find in a line, and “confectioners’ sugar”. The tools end a name at every mark. The app ended one only at a comma, a semicolon, a slash, parentheses, square brackets, `+`, and `&`, of the marks tried. This will grow: with “za atar” added as an alias, the app read a curly “za’atar” and the tools read nothing. The other nine are the app’s ways of reading: six have “vegan” or a like word before a food, two try a line’s parts the other way round, and one has “or”.

## The plan

- **Before the gate:** change 1, then steps 5 and 6. Where the hidden lines live still waits for the maintainer, and step 5 waits on that.
- **Phase 1** takes the 49 lines that are read and still lack an allergen class. Soy is missing in 26, wheat in 22, and milk in 13. They are its first list of surveys: bread, chocolate, imitation crab, bouillon, and sauces. It also takes the misreads that an alias causes, such as “unsweetened coconut”.
- **Phase 3** takes the 142 unread lines that lack a class, and most misreads, which need an entry of their own (“shea butter”, “cream of wheat”). Keep batch 1 first. The weakest files are Latin American and Caribbean (9 of 52), South and Southeast Asian (11 of 55), and East Asian (30 of 95), so batches 4, 5, 6, and 8 matter most after batches 1 and 2.
- **The next checkpoint,** at the gate, looks first at the lines where the two readers still differ, then at the lines a second writer’s hidden set fails and the public set doesn’t.

## Questions for the maintainer

1. **Must the tools read every line as the app does?** Recommend no. Copying rules seen only from outside would go stale with each version of the app. Let the gate ask for full agreement on names, and for each line that differs, a written reason from the app’s three known ways of reading. In return, `shrank` compares the app’s own recorded readings, so a loss that only the app sees is listed.
2. **What does “in full” mean in the 98% gates?** Recommend “but for preparation words” (742 today). About 100 lines leave such a word over, and entries can’t fix that, so a strict 98% can’t be reached. Add that no line may be misread or read as nothing, unless the maintainer has listed it as the app’s to fix. “half & half” is the first: the app ends a name at `&`, and adding that spelling as an alias changed nothing when tried.
3. **Add a group for alcohol?** Recommend yes: `alcohol`, under `drink`, as a second parent of `wine`, `beer`, and `spirit`. Tried on a copy, the app accepts it, no reading tried changed, and the change report shows no loosening. It waits for version 3, as every new entry does.
4. **Is the spaced alias wanted for every name with an apostrophe?** Recommend only where the line would otherwise go unread or lose its food. Of the seed’s four such names, only za’atar needs it, and there it narrows nothing. For “cow s milk” and “bird s eye chile” the food is read already, and the alias narrows other lines.
5. **Does a move that fails the parent test need a source when the old parent loses a warning too?** Recommend no, when the moved entry was the warning’s only cause and keeps the allergen itself: the approval and the reason are enough. Plain flour’s tree-nut warning comes only from almond flour, and all 12 test lines that show it don’t expect it. The Phase 1 table gets a column for each warning the old parent loses.
6. **What should need the label?** Recommend keeping it for any lost allergen, any lost `contains`, and any test line that is removed or expects less. Two things move to the reviewer’s list: a reading narrowed inside one parent with neither lost, and a test line whose `reads` or `also` changes as the approved Phase 1 table says. A line whose text is wrong stays, and a corrected one is added beside it.
7. **Should “plain bagels” expect what plain bread does?** Recommend yes, as possible, in its own pull request.
8. **Allow `pull_request_target` in the repository’s Actions settings, and make the three checks required?** Recommend yes to both before Phase 1. Until then a pull request can edit the workflow that judges it.

## Changes proposed

Each to be opened as its own pull request:

1. `tools/catalogue.py`: end a name only at the marks where the app does, with a test for each mark tried above, and correct the roadmap’s and style guide’s sentences on marks. Attack it with a separate reader.
2. `docs/ROADMAP.md`: rules E, F, and G under “How to work”.
3. `docs/ROADMAP.md`: the Phase 0 gate, as question 1 is answered, and the 98% gates, as question 2 is.
4. `tools/report.py`: compare `main`’s `readings.tsv` with the pull request’s, and list each line that loses an allergen or an entry (question 1).
5. `tools/lines.py`: leave a line read as nothing out of both “read” counts. “half & half” is in the 676 and the 742 today, which should be 675 and 741.
6. `docs/ROADMAP.md` and `docs/STYLE.md`: the apostrophe alias, rule 3’s wording, and the `alcohol` group, as questions 3 to 5 are answered.
7. `tools/report.py`: the split between the label and the reviewer’s list, as question 6 is answered.
8. `docs/STYLE.md`: a worked example of an alias that takes a longer name’s words, “unsweetened coconut” before “milk”.
9. `tests/lines/cooks/`: “plain bagels”, as question 7 is answered.
10. `docs/LESSONS.md`: settle the 2026-12-24 lines as the table above says.
