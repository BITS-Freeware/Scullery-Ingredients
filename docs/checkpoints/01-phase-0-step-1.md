# Checkpoint 01: Phase 0, after step 1

- **Date:** 2026-12-23
- **Covers:** pull request 5, which is Phase 0, step 1. The checkpoint read the change before it was merged.
- **Held because:** the schedule, after step 1.

## Verdict

The move is exact, and step 2 may start. The checker isn’t ready for Phase 1: this checkpoint found a twelfth hole. An `unknown` entry can still read as other foods with no warning and no error. Close it, attack the checker once more, and have `shrank` running before any entry changes.

## Audit of the sample

`random.Random(1).sample(ids, 30)`, over the 640 seed IDs in seed order. All 30 match the seed, and so do the other 610. The built tree is the seed’s file byte for byte. The check gives 0 errors, and all 42 tests pass.

Allergens below are beliefs to settle in Phase 1. Only `aioli`’s fault was caught by a check.

| Entry | Result |
| --- | --- |
| `rice-wine` | Fails the parent test under wine. Made food, nothing recorded. Belief: often holds wheat; a label survey would settle it. |
| `meatball` | Belief: often holds wheat; a label survey would settle it. Passes the checker as `whole`. |
| `aioli` | `contains` egg has no source (a listed fault). |
| `anchovy` | Fails the parent test under fish. Its alias “anchovy paste” is a made food. |
| `tapioca-starch` | Its aliases arrowroot and potato starch are other foods. |
| `brie`, `flounder` | Aliases camembert and sole are other foods. |
| `rice-noodle`, `soba`, `plant-butter` | Made foods; each needs a basis. |
| The other 20 | No fault seen (the draw names them) |

None is a trade name.

## Counts

| Measure | Since the last checkpoint | In all |
| --- | --- | --- |
| Entries changed | 0 (640 moved) | 0 |
| Faults caught by a check | 0 | 0 |
| Faults caught by the reviewer | 11 | 11 |
| Faults caught by the maintainer | 0 | 0 |
| Score, public test lines | None yet | |
| Score, hidden test lines | None yet | |
| Entries left `unknown` | 0 | 0 |
| `mayContain` items added on belief | 0 | 0 |
| Items sent to the maintainer | 1 (merging; answered yes) | 1 |
| Time and cost per batch | 1.5 hours, two reviews; cost not recorded | |

## Lessons

| Open lines, in order | Becomes |
| --- | --- |
| 1, 2, 5: figures and thresholds not counted first | Rule A. Line 5 is wrong too: 10 note faults, not 9. |
| 3: read records behind a count | A `survey.py` test |
| 4: plain parents | Rule B and a check |
| 6: allowances; 9: early exits; 13: reviews | Rule C |
| 7: “creams butter” | Dropped: reword |
| 8: plural noise | Check change |
| 10: work from built entries | Dropped: done |
| 11: `unknown` lines | Rule D and a check |
| 12: an alias can’t be the ID | Style guide example: keep the name, add an alias |

## The rules

This work broke none of the eight, and none got in the way. Three texts need wording:

- **Rule 5** is unclear on names. Add: “A name can back a `contains`. It never shows that a made food holds nothing else.”
- **B, plain parents.** False for bread (milk, egg, and sesame), pasta (milk), and fish (crustacean shellfish). Replace with: “A plain parent may hold a class when one of the class’s `nodes` sits under it. When a child holds a class any other way, the parent says so in its own `mayContain`.”
- **D, `unknown`.** Marking `chili-oil` `unknown` passes, and the line reads as chile and oil. The check compares recorded allergens, and an `unknown` entry’s aren’t recorded. In the seed, 83 names of 64 entries read wholly as others. Replace “its line stays unread” with: “its line must stay unread: no name of it may read wholly as other entries.”

Added by the working session after the checkpoint, from a run of the app’s reader program with five entries taken out of the built tree: “chili oil” read as chile and oil with nothing left over, “ice cream” read as ice and cream and lost its egg warning, and “soy milk” read as milk with “soy” left over. The app reads a line as the names it finds, even when a word is left over. In the seed, 534 names of 276 entries hold another entry’s name, so rule D’s check should count any other name inside, not only names that read wholly as others.

“How to work” was silent on three cases, and its bullets otherwise held:

- **A:** “Count before you write. A figure comes from the file or tool, and the pull request shows the command.”
- **C:** “A new or changed check is attacked by a reviewer on the real catalogue, and again after its fixes, until nothing found hides an allergen.”
- **Merging now:** “Until `validate`, `reader`, and `shrank` run, no entry changes.”

**Warnings.** The 37 `spelling` warnings are real gaps: add the aliases in Phase 1, then make it an error at the gate. Of 22 `plural` warnings, about three help (garlic cloves, octopuses, and brioches).

## The plan

- **Step 2:** `shrank` first. `validate` takes the fault list from `main` and shows only new warnings. Test whether the reader calls a line with a leftover word unchecked.
- **Step 3:** examples for `rice-wine`, one food per entry, and lesson 12.
- **Step 4:** lines for plain bread, pasta, and fish, and names that read wholly as others.
- **Step 5:** settle where the lines live first.
- **Step 6:** test 10 labels from 3 makers.

The next checkpoint looks first at rule D, then at lines where checker and reader disagree.

## Questions for the maintainer

1. Does your yes to merging cover reports and rule changes? Recommend no.
2. Ask the app to report `unknown` entries as unchecked before the first release? Recommend yes.
3. Count 10 or more labels from 3 or 4 makers as thin? Recommend yes.
4. Require a standard or survey for every made food, even “peanut butter”? Recommend yes.
5. Add a claim that rules an item out? Recommend no: a full survey does it.
6. Let a swap note name the replaced ingredient and broader words? Recommend yes.
7. Accept as built: index file, evidence shapes, source hosts, unsourced `whole` listings, GitHub links, and allergen version? Recommend yes.
8. More weight forms? Recommend waiting for Phase 2’s first checkpoint.

## Changes proposed

All to be opened:

1. `docs/ROADMAP.md`: rules A, B, C, D, rule 5, and the merging line.
2. `docs/ROADMAP.md`: questions 3 to 6, once answered, and `index.json`.
3. `tools/rules.py`: fail an `unknown` entry whose name reads wholly as others.
4. `tools/rules.py`: warn of a parent that lacks a child’s allergen (five cases now); fail from the Phase 1 gate.
5. `tools/rules.py`: fail `mayContain` on a `whole` entry.
6. `tools/rules.py`: one plural warning per word, with a list of words to skip.
7. `docs/LESSONS.md`: settle these lines, and correct 9 to 10.
