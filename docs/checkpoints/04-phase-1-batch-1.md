# Checkpoint 04: Phase 1, after the vegetables

- **Date:** 2026-12-25
- **Covers:** pull requests 38 to 55, merged since the work that checkpoint 03 covered. Only 55 changed entries.
- **Held because:** a rule can be read two ways: does a test line that becomes uncheckable count as a falling score?

## Verdict

**One merged entry hides an allergen, so all other work waits for its fix.** Plain `horseradish` warns of nothing, and the jar it often means may hold egg. A one-word listing fixes it under today’s rules (change 1). The rest of the batch hides nothing that was found. The split of chipotle in adobo, which prompted this checkpoint, isn’t blocked: with better terms its survey is full, and the score rises to 673.

## Audit of the sample

“Changed” means that the entry differs between commits f8c3af0 and 415d0f9: 73 entries. The other 534 ingredients are the earlier work. The draws are `random.Random(4).sample(sorted(ids), 20)` and `random.Random(4).sample(sorted(ids), 10)`. Surveys were run on the download of 2026-10-29.

| Drawn | Result |
| --- | --- |
| `horseradish-sauce` | Contents right: of 18 labels, 16 declare egg. One declares milk. “Cream style horseradish,” without the hyphen, still reads as cream and the root, with no egg warning. |
| `sun-dried-tomato` | Right. 27 labels from 23 makers. The one label with milk and tree nuts is a bruschetta. |
| `pumpkin` | Passes. Two of its names are a puree (question 3). |
| `snap-pea`, `lettuce` | Pass. “Snow pea,” “mixed greens,” and “salad greens” are other foods, with no effect on allergens. |
| `oyster-mushroom`, `celery-root`, `red-onion`, `cremini-mushroom`, `cauliflower`, `butternut-squash`, `asparagus`, `red-potato`, `corn`, `swiss-chard`, `beet`, `cherry-tomato`, `kale`, `leek`, `fennel` | No fault. |
| `chocolate` (seed) | **Lacks soy**, and perhaps tree nuts. Of 33 labels for baking, bittersweet, semisweet, and unsweetened kinds, 15 declare soy. Six declare tree nuts. |
| `bun` (seed) | **Lacks soy:** 183 of 289 labels. |
| `turkey-bacon` (seed) | **Lacks soy:** 2 of 14 labels, both from one maker, which the small-survey rule keeps. Its test line expects no soy. |
| `chicken` (seed) | “Rotisserie chicken” is a made food in a whole food’s names. Its 10 labels declare none of the nine. |
| `monterey-jack` (seed) | “Pepper jack” is another cheese. It holds milk either way. |
| `heavy-cream`, `roast-beef`, `dijon-mustard`, `avocado`, `saffron` (seed) | No missing warning found. |

**Horseradish.** Every term of the batch’s four surveys was also read as a recipe line. Ten of the 13 terms counted for prepared horseradish read as the plain root and warn of nothing, “hot,” “grated,” and “extra hot” horseradish among them. Three of the four labels that declare egg are named “extra hot horseradish.” The six labels that say only “horseradish” declare none.

**How it got through.** The seed had the fault. The batch left it as an open question, because a `whole` entry can’t have a `mayContain`. The roadmap already gives another way: a class’s `exactMayNodes` warns when a line names the entry itself. No check compares a survey’s terms with how they read.

**Tried on a copy:** with `horseradish` in egg’s `exactMayNodes`, the checker gives no error, the change report gives no loosening, and all these lines warn of egg. The score stays at 672. The cost is that a line for the fresh root warns too.

**Names.** All the batch’s names were read too. “Broccolini,” which counsel lists as a trade name, is still a name of broccoli. “Vidalia onion,” a protected name, is still a name of yellow onion. Both entries are marked reviewed. `BRANDS` in `tools/rules.py` lacks counsel’s three words, so no check spoke.

## Counts

| Measure | Since the last checkpoint | In all |
| --- | --- | --- |
| Entries changed | 73: 71 from the seed and 2 new | 73 |
| Faults caught by a check | 1 kind: names that took “cream” out of 710 lines | The same, and earlier reports’ |
| Faults caught by the reviewer | Batch: 2 (a survey that counted sauces, and a sauce that read as the root). Table: 7 missed entries, and a rule that would have let ham stop holding pork. | Those, and earlier reports’ |
| Faults caught by the maintainer | None directly. The second assessment that the maintainer asked for found the flour blends. | The same |
| Faults caught by this checkpoint | 1 hidden allergen in the batch, 3 seed entries that lack soy, and 2 protected or trade names | |
| Score, public test lines | 672 of 1,200, before and after | The same |
| Score, hidden test lines | Not scored since the gate | 19 of 300 on the untouched seed |
| Entries left `unknown` | 0. Chipotle has no basis yet. | 0 |
| `mayContain` items added on belief | 0. The three added have surveys. | 0 |
| Items sent to the maintainer | 6: five questions from checkpoint 03, all accepted, and the table, approved with three conditions | Those, and the 16 before |
| Time and cost per batch | About two hours. Dollars not measured. | The same |

Run again: 0 errors, 47 warnings, and 631 known faults; the tests pass; the app reads all 1,463 names; and the four surveys show no difference. `STATUS.md` records one review session for the batch, and pull request 55 records two reviewers.

## Lessons

The nine open lines, in order:

| Line | Becomes |
| --- | --- |
| 1: the list of preparation words | Stays open until Phase 3, as checkpoint 03 said |
| 2: a line rides on its parent’s warnings | Rule L |
| 3: which count a figure is | Dropped: “Count before you write” asks for the command |
| 4: a made food in a whole food’s names | Rule M. Seen again in “rotisserie chicken.” |
| 5: a term that draws in other foods | Rule N |
| 6: a name that takes an allergen’s word | A worked example. The report already catches it. |
| 7: a `contains` that is true by what the word means | Question 2 |
| 8: an honest change that lowers a score | Question 1 |
| 9: `reads` can’t follow a food to its new entry | Question 4 |

## The rules

**Broken.** Rule 7, by “broccolini,” and rule 4, by plain horseradish.

**Silent.** Proposed for “How to work”:

- **L:** “Before a move that costs a parent a warning, read lines that name the parent with other words beside it, before and after.”
- **M:** “Read every name of a `whole` entry, and ask whether it is that food, a plain form of it, or a food with a recipe. A food with a recipe gets its own entry.”
- **N:** “Read the samples of every survey, one that only adds a warning included. When a survey is thin, look through the labels’ own descriptions for other wordings.”

Proposed for “The data”:

- **O:** “When a whole food’s plain name is also what cooks call a made food, the entry stays `whole` and is listed in the `exactMayNodes` of each class the made food may hold.”

Proposed for the checker:

- **P:** “Each term of a survey on file, read as a recipe line, must warn of at least what the survey shows. One that doesn’t is a warning, cleared by a written reason.”

**Read two ways.** “A score falls” (question 1), and “a plain form” for a puree (question 3). **In the way:** a plain part’s own name must name its food (question 2).

**Chipotle in adobo.** `STATUS.md` records at most 9 labels from 7 makers. With “chipotles peppers in adobo sauce,” as several labels word it, and other wordings of the same can, the survey finds 11 labels from 8 makers, a full survey with nothing to declare. Tried on a copy, the split gives no loosening, and 673 lines are correct, because “chipotle peppers in adobo sauce” is then read whole.

## The plan

1. Fix horseradish (change 1) before anything else.
2. Merge changes 2 to 4, then fruit and herbs (49) as planned. Start with the names. “Craisin” is on counsel’s list. Sweetened coconut may be a made food, and so may dried cranberries. “Unsweetened coconut” is the style guide’s example 11, which needs the approval label.
3. Flours and sweeteners (26) as planned, with the flour blends before almond flour.
4. Sizes stay the same: one batch of mostly whole foods says little about made foods. Record each batch’s start, end, and number of sessions.

**Rutabaga and snow pea** stay as names until Phase 3, when each gets its own entry. So should yam, daikon, napa cabbage, Scotch bonnet, and mixed greens. None affects an allergen.

**The next checkpoint,** after flours and sweeteners, looks first at whether each survey’s terms read as the surveyed entry, then at foods a survey cleared, then at made foods among the names of whole ones.

## Questions for the maintainer

1. **Does a correct test line that becomes uncheckable count as a falling score?** Recommend no, when the only cause is that its entry is now `unknown` and no line lost a warning. `STATUS.md` lists each such line. Chipotle no longer needs the answer, but the made foods will.
2. **May a plain part name its food on the word of a federal agency’s page, when its own name doesn’t, and may it be smoked?** Recommend yes to both, the second for plants only, with nothing added. An [Agricultural Marketing Service recommendation](https://www.ams.usda.gov/sites/default/files/media/NOP%20Final%20Rec%20Chipotle%20Chile%20Pepper.pdf) says that chipotle chiles are smoked jalapeños. Chipotle could then be `whole`, contain chile, and move as the table says. Until then it stays where it is.
3. **Is a puree of one food, with nothing added, a plain form of it?** Recommend yes, when a full survey’s labels list that food alone. All 38 labels for canned pumpkin, from 26 makers, list only pumpkin. “Canned pumpkin” and “pumpkin puree” then stay.
4. **May a test line’s `reads` change, without the approval label, to a new entry that certainly contains the old one?** Recommend yes, on the reviewer’s list, when the line expects no less of any allergen.

## Changes proposed

Each is its own pull request. None has been made.

1. `catalogue/allergens.json`: `horseradish` in egg’s `exactMayNodes`, with test lines for “horseradish,” “extra hot horseradish,” and “cream style horseradish.” It only adds a warning. May merge after review.
2. `catalogue/`: soy as possible for `chocolate`, `bun`, and `turkey-bacon`, tree nuts as possible for `chocolate`, and the test line for turkey bacon. May merge after review.
3. `catalogue/`: chipotle in adobo as its own `surveyed` entry. May merge after review.
4. `docs/ROADMAP.md`: rules L, M, N, and O. May merge after review.
5. `tools/check.py`: check P, with a broken example. May merge after review.
6. `docs/STYLE.md`: horseradish as a worked example, with lesson 6. May merge after review.
7. `docs/LESSONS.md`: settle lines 2 to 6. May merge after review.
8. `tools/rules.py` and `catalogue/`: counsel’s three trade names join `BRANDS` and leave the entries, and Vidalia onion gets its own entry or stays by a recorded choice. Needs the maintainer.
9. `docs/ROADMAP.md`: what counts as a falling score (question 1). Needs the maintainer.
10. `docs/ROADMAP.md` and `tools/rules.py`: plain parts (question 2). Needs the maintainer.
11. `docs/ROADMAP.md`: purees (question 3). Needs the maintainer.
12. `tools/report.py`: `reads` that follow a food (question 4). Needs the maintainer.
