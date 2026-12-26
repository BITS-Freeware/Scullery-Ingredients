# Checkpoint 05: Phase 1, after flours and sweeteners

- **Date:** 2026-12-26
- **Covers:** pull requests 56 to 71, merged since the work that checkpoint 04 covered. 78 changed entries.
- **Held because:** the schedule. An event had also called for one after batch 2 (“The rules” below).

## Verdict

**Reviewed whole foods still hide allergens when a line names a made food, so three fixes come before batch 4.** “French fried onions” reads as `onion` and warns of nothing: 36 of 40 labels declare wheat, and 19 declare soy. “Cheese-stuffed olives” reads as `olive`: all 27 labels declare milk. “Yogurt-covered raisins” reads as `raisin`: all 20 labels declare milk and soy. “Soy flour” reads as plain flour and never warns of soy. In each the app leaves a word over, and no warning stands beside it. The seed had all four faults.

What batches 2 and 3 themselves wrote is sound, but for one survey that counted tortillas as flour. Its result stands.

## Audit of the sample

The first pool is the 78 changed entries: the ingredients of `fruit.json`, `herbs.json`, and `flours-sweeteners.json`, the seven flours in `baking-prepared.json`, `chipotle`, and `chipotle-in-adobo`. The second is the 73 earlier ones: the other ingredients of `vegetables.json` with a basis, and the two horseradish entries. The draws are `random.Random(5).sample(sorted(ids), 20)` and the same with 10. Surveys use the download of 2026-10-29.

| Drawn | Result |
| --- | --- |
| `flour` | **Its survey counts tortillas:** 84 of 271 labels. Without them, 111 of 185 labels declare wheat. The result is the same, “may contain wheat.” |
| `coconut` | “Unsweetened coconut” makes “unsweetened coconut milk” warn of dairy milk (question 4). |
| `rye-flour`, `buckwheat-flour` | Rightly `unknown`. More terms gave no fuller survey. |
| `masa-harina` | Right, and at the edge: exactly 10 labels from 5 makers. One label fewer, and it can’t be cleared. |
| `chipotle` | Right. The agency’s page was opened, and it says that jalapeños are smoked to make it. |
| `cake-flour`, `maple-syrup`, `powdered-sugar`, `sugar`, `agave-nectar` | Right. The surveys give the same counts, and no odd label changes a result. |
| `mandarin`, `apple`, `pomegranate`, `fig`, `banana`, `rosemary`, `mango`, `rhubarb`, `date` | No fault in the entries. “Almond-stuffed dates” reads as date and warns of nothing. |
| `broccoli` (earlier) | “Broccolini” is still a name (question 4). |
| `prepared-horseradish` (earlier) | Right: 34 labels, 4 with egg. |
| `jicama`, `portobello-mushroom`, `water-chestnut`, `beet`, `spinach`, `jalapeno`, `cucumber`, `cherry-tomato` (earlier) | No fault in the entries. “Spinach dip” (30 of 31 labels declare milk) and “beet hummus” read as the vegetable and warn of nothing. |

**Found outside the draw,** by reading about 270 lines with the app’s reader: the four faults in the verdict, and these.

- **Any hyphenated coating hides what coats the food.** Of about 45 such lines, nearly all lose the warning for the coating or filling: “almond-stuffed olives,” “chocolate-covered strawberries,” “soy-glazed eggplant,” and “parmesan-crusted potatoes” warn of nothing. With a space, all of these but the soy one warn.
- **Meat and seafood, not reviewed yet, lack warnings.** `meatball` lacks wheat and soy (77 labels). `hot-dog` (68), `bratwurst` (35), and `salami` (58) lack milk. `imitation-crab` lacks wheat, egg, and soy (4 labels, thin). “Fish sticks” reads in full as fish and warns of no wheat (8 labels, thin).

**How the four got through.** The reviewer reads every name an entry has, and these are names it lacks. “Fried shallots” has been a failing test line since Phase 0, so the kind was known. No test line names fried onions, stuffed olives, or soy flour.

## Counts

| Measure | Since the last checkpoint | In all |
| --- | --- | --- |
| Entries changed | 78, 2 of them new | 151 entries have a basis, 146 of them reviewed seed entries |
| Faults caught by a check | 1 kind: three flour names that read as plain flour | That, and earlier reports’ |
| Faults caught by the reviewer | 4: coated raisins, no wheat on rye flour, no count behind olives, and a copy of the regulations taken as an agency’s page | Those, and earlier reports’ |
| Faults caught by the writer | 1: tortillas in the whole wheat flour survey | |
| Faults caught by the maintainer | None | None directly |
| Faults caught by this checkpoint | Three more hidden allergens, five seed entries of meat or seafood that lack warnings, and tortillas in the plain flour survey | |
| Score, public test lines | 677 of 1,203, from 675. It rose to 681 and fell by 4 when lines for `unknown` entries became uncheckable. No line lost a warning, so it is no fall. | The same |
| Score, hidden test lines | Not scored | 19 of 300 on the untouched seed |
| Entries left `unknown` | 4: thin surveys for three flours, and one label for golden syrup | 4 |
| `mayContain` items added on belief | 4: soy for three foods, and wheat for rye flour | 4 |
| Items sent to the maintainer | 5: checkpoint 04’s four questions, all accepted, and the flour blend’s label, still waiting | Those, and the 22 before |
| Time and cost per batch | Batch 2 under an hour, and batch 3 about an hour and a half. Two sessions each. Dollars not measured. | Batch 1 took about two hours and three sessions. |

Run again: 0 errors, 51 warnings, and 549 known faults; the tests pass; the app reads all 1,469 names; and the 30 surveys show no difference.

## Lessons

| Open line | Becomes |
| --- | --- |
| 1: the list of preparation words | Stays open until Phase 3, as checkpoint 03 said |
| 2: count before calling a dried food `whole` | Rule R |
| 3: a brined or cured plant food | Rule R |
| 4: a hyphen hides a coating | Rule Q, changes 1 and 3, and question 2 |
| 5: “tortillas” as a plain word | A fix to the tool (change 4) |
| 6: a new entry that takes a general parent’s lines | Rule S |
| 7: the check on survey terms, and names that must wait | Dropped: the check and its list of reasons already do this |

## The rules

**Triggers.** The reviewer of pull request 69 found that `raisin` hides milk and soy, and it was merged with that noted as an open question. That was a hidden allergen, and the same kind of fault as horseradish in batch 1. Either calls for a checkpoint at once, and batch 3 went ahead instead. Nothing in batch 3 made it worse. Batch 3’s tortillas met the trigger for a wrong tool, and this checkpoint follows it. Four `unknown` of 26 is under one in five.

**Silent.** Proposed for “How to work”:

- **Q:** “For each `whole` entry, read lines for the made foods cooks name after it: fried, stuffed, covered, coated, filled, and as a dip or a bar, with a hyphen and without. When such a line warns of nothing and labels show an allergen, the made food gets its own entry and a test line.”

Proposed for “The basis of an entry’s contents”:

- **R:** “A plant food that is brined, cured, or pickled is a made food, and files its survey. Count labels before calling a dried or canned food `whole`.” A survey can’t be filed on a `whole` entry, so `olive` becomes `surveyed`, on 360 labels from 112 makers with nothing to declare. The style guide’s first example changes with it.

Proposed for “Stop and ask”:

- **S:** “A new entry whose names read today as a general parent needs the label, even when every warning stays. Give such entries their own pull request.” The report does this now. Easing it would let a line stop holding “flour” unseen, and one label covers a whole pull request, so the cost is small.

**The survey tool.** Its list of other foods has “tortilla” and not “tortillas,” and lacks many more plurals. With each plural added on a copy, 29 of the 30 surveys and all 25 pilot foods give the same result, and only plain flour’s count changes. “Whole wheat flour” then has a full survey, 32 labels from 23 makers, 31 of them with wheat and none with soy.

**The `unknown` four.** An older label for chickpea flour lists enriched wheat flour (record 475613), as one for light rye flour lists wheat gluten. Rye flour warns of wheat, and chickpea flour should too. Buckwheat flour and golden syrup stay as they are.

## The plan

1. Changes 1 to 3 first. The roadmap has all other work wait for them.
2. Then the flour blend (pull request 72), almond flour’s move, and the flour names that wait for it.
3. Meat’s 71 entries hold 37 cured or prepared foods, over the limit of 30 made foods. Split them, the made foods first, since they hide the most:
   - Batch 4: sausages, salami, and meatballs (21).
   - Batch 5: hams, bacon, and other cured or deli meats (16).
   - Batch 6: the plain cuts, ground meat included (34).
   - Batch 7: seafood (34), with imitation crab, fish sticks, and smoked or cured fish surveyed first.
4. Expect standards in batches 4 and 5. They name the meat and seldom rule out milk, soy, or wheat, so survey each food as well.

**The next checkpoint,** after seafood, looks first at made foods that read as a plain meat or fish (nuggets, breaded shrimp, and crab cakes), then at entries `defined` by a standard whose labels show more, then at surveys with 10 to 12 labels.

## Questions for the maintainer

1. **Does a line hide an allergen when the app leaves a word over and warns of nothing?** Recommend yes, when labels for the food it names show an allergen. Common ones, such as fried onions, are fixed at once. The rest, such as “sugar cookies” and “spinach dip,” are listed for Phase 3 and hold up no batch.
2. **May the app be asked to read a hyphen as a space before “covered,” “coated,” “dipped,” “filled,” “stuffed,” “crusted,” “glazed,” and “topped”?** Recommend yes, with entries for the common foods now. Entries can’t reach every coating, and an app’s list can’t reach the versions already in use. Words that end in “-free” stay whole.
3. **Should plain “flour” hold wheat for certain?** Recommend no, for now. For the bare name it is true: 57 of 58 labels declare wheat. But tried on a copy, “oat flour,” “corn flour,” “cassava flour,” and “gluten-free flour” then hold wheat for certain, which is wrong. The names the federal standard gives, such as “white flour” and “wheat flour,” should read as all-purpose flour, which holds wheat. Ask again in Phase 3, when the other flours have entries.
4. **May four names leave their entries?** Recommend yes, in one pull request with the label. “Broccolini” and “craisin” go to the trade-name list, once a label record is checked for each. Vidalia onion gets its own entry under yellow onion. “Unsweetened coconut” comes out, as example 11 says.

## Changes proposed

Each is its own pull request. None has been made.

1. `catalogue/`, `evidence/`, and `tests/lines/`: entries for yogurt-covered raisins, chocolate-covered raisins, fried onions, and cheese-stuffed olives, each containing its plain food, with both spellings and test lines. May merge after review if the change report is clean. A trial listed losses for lines such as “fried onion powder,” and any that remain need the maintainer’s label.
2. `catalogue/` and `tests/lines/`: “soy” as a name of soybean, so that “soy flour” warns of soy. A trial gave no loosening. May merge after review.
3. `catalogue/allergens.json` and `STATUS.md`: possible wheat for chickpea flour; wheat and soy for meatballs; milk for hot dogs, bratwurst, and salami; and wheat, egg, and soy for imitation crab. They only add warnings. May merge after review.
4. `tools/survey.py`, its tests, and `evidence/`: the plurals, and new records for plain and whole wheat flour. It lets nothing through. May merge after review.
5. `docs/ROADMAP.md`: rules Q, R, and S. Each only asks for more. May merge after review, except that Q waits for question 1.
6. `catalogue/`, `evidence/`, and `docs/STYLE.md`: `olive` becomes `surveyed`, and example 1 follows. May merge after review, after change 5.
7. `docs/ROADMAP.md`: the order and sizes of batches 4 to 7. May merge after review.
8. `docs/LESSONS.md`: settle lines 2 to 7. May merge after review.
9. `docs/ROADMAP.md`: what counts as hiding (question 1). Needs the maintainer.
10. `STATUS.md`: the request to the app (question 2). Needs the maintainer.
11. `catalogue/`: the standard’s names for flour, on all-purpose flour, after almond flour has moved (question 3). The writer opens the standard, which this session couldn’t. Needs the maintainer.
12. `tools/rules.py` and `catalogue/`: the four names (question 4). Needs the maintainer.
