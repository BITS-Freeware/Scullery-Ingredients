# Checkpoint 06: Phase 1, after the label tool’s fault

- **Date:** 2026-12-27
- **Covers:** the pull requests merged since checkpoint 05 (72 to 99, but for 73 and 97), at commit 344a43c. Two that wait for the approval label were read only in part.
- **Held because:** an event. On 2026-12-26 `tools/labels.py` was found to read “lactic acid starter culture (not from milk)” as milk, which its tests didn’t catch.

## Verdict

**The label tool is sound enough to go on with, and no survey on file rests on any misreading this audit found.** Most of its remaining faults only add warnings. The ones that hide an allergen are rare: about 200 of some two million records. Most name a fish or another food it has no word for. The weaker spot is the surveys: ten listed warnings rest on one or two labels, and four results since checkpoint 05 turned on the writer’s choice of terms. Batch 5 may go on after question 1 is answered, with changes 1 and 2 in first.

## Audit of the sample

The usual draw of 30 entries was **not made**. This checkpoint audited the tool and all 61 surveys instead. The next one owes the draw.

**The label tool.** All 2,004,844 records with an ingredient list were read, older versions of a label included, so these counts are of records and not of products. For each class, the 25 commonest contexts (two words before and two after) hold no wrong reading. That is also a warning: “not from milk” was on hundreds of labels and isn’t among them. Two other lists did the work: contexts where a word is the *only* sign of its class, and class words the tool drops.

*Wordings that hide an allergen.* These matter most:

| Wording on the label | Records with the class unread | Note |
| --- | --- | --- |
| Shark, cobia, scad, saury, and mullet | 58 | Fish the tool has no word for |
| “Panko” | 36 | Not read one by one; some may be made of rice. That panko is usually wheat is general knowledge |
| “Half & half” | 26 | Milk. The app had the same fault |
| “Cashewnut” and “cashewnuts”; “Brazils” | 20; 9 | Tree nuts |
| “Imitation crab” | 13 | No fish is read, even where one label lists searobin |
| “Anchoves,” “anchovis,” and “anchoives”; “egges” and “eggalbumen”; “so lecithin” and “sy lecithin” | 11; 9; 15 | Misspelled fish, egg, and soy |
| “Equipment that processes milk chocolate, …” | Up to 17 | The list goes on after the comma, and the tool drops it to the end. Three were read |

*Foods whose makeup the label doesn’t give.* The tool can’t read what isn’t there, but a survey should know: Worcestershire sauce with no list after it (2,042 records, no fish read), textured vegetable protein (100, no soy read; 7 of all 110 have a statement that says soy), lysozyme (50, no egg read), and plain “bread crumbs” (38, no wheat read).

*Wordings that only add a warning.* Counts are of records where the wording is the class’s only sign:

| Wording | Records | Reads as |
| --- | --- | --- |
| “Soy bean oil,” “soybeans oil,” “soya bean oil,” and cut-off spellings | About 1,320 | Soy. “Soybean oil” is dropped on purpose |
| “Wheatgrass,” “wheat grass” | 1,112 | Wheat. Known, in `docs/CHECKS.md` |
| “Artificial butter flavor” | About 900 | Milk. Known. “Artificial crab flavor” is dropped, so the two disagree |
| “Chickpea miso”; “hydrogenated soybean and … oil” and “soybean vegetable oil” | 366; about 190 | Soy |
| “Hemp cream” 110, “yogurt alternative” 96, “cream of tarter” 55, “coco butter” 34, and “milk” made of a seed or a nut 47 | 342 | Milk |
| “Egg shade” (a color) 86, “egg roll” 82, “egg substitute” 30 | 198 | Egg |
| “Crab spice,” “crab boil,” and the like; “lobster mushrooms” | 83; 12 | Crustacean shellfish |
| “Artificial almond flavor” and the like; “may contain sesame seed and/or poppy seeds” | 54; 44 | Tree nuts; sesame |

Read rightly when tried: cocoa butter, shea nut, peanut free, soy free, eggplant, coconut milk, nutmeg, milk thistle, buttermilk, and fish gelatin. “Milk of magnesia” would read as milk, and no label has it.

*A check from the other side.* On labels that end in a plain “contains” statement, the list alone was compared with the statement. It missed milk on 238 of 17,893, soy on 143 of 14,803, wheat on 41 of 18,311, egg on 18 of 5,720, tree nuts on 26 of 772, sesame on 9 of 972, peanuts on 4 of 646, crustacean shellfish on 1 of 182, and fish on 91 of 406. Of the fish, 77 share one wording: a clam chowder that names cod only in its statement. The tool reads statements too, so none of these is lost.

**The surveys.** None of the 61 has a label whose class rests on a wording above. These listed warnings rest on one or two labels, each read by eye, and each is a true declaration:

| Entry | Class | Labels |
| --- | --- | --- |
| `andouille`, `flour-blend` | Milk | 2 of 28; 2 of 26 |
| `mortadella` | Milk; tree nuts | 2 and 1 of 8 |
| `onion-ring` | Egg | 2 of 26 |
| `horseradish-sauce`; `sweet-potato-fry` | Milk; wheat | 1 of 18; 1 of 10 |
| `kale-chip`; `creamed-spinach` | Tree nuts and soy; soy | 1 and 1 of 5; 1 of 12 |

- **Under the threshold, and kept on belief or for the entry alone:** bratwurst’s milk (2 of 53), jalapeño poppers’ egg and soy (one label of 22 for both), and the flour blend’s wheat (1 of 26). Two rest on 3 labels from 2 makers: beef salami’s soy and kale chips’ sesame.
- **No warning, and one or two more labels would add one:** milk for chorizo and kielbasa (2 of 59 each, 2 makers), prepared horseradish (1 of 34), and bologna (1 of 44); soy for andouille (2 of 28, one maker) and bratwurst (1 of 53); wheat for bratwurst (1 of 53); peanuts for chocolate-covered raisins (1 of 40); sesame for roasted red pepper (1 of 59); and milk and tree nuts for sun-dried tomatoes (1 of 27, the same label).
- **Listed, and two labels fewer would drop it:** milk and soy for turkey sausage, soy for kielbasa and fish sticks, egg for prepared horseradish, and tree nuts for the flour blend.
- **At an edge:** wheat for onion rings (24 of 26) is one label short of certain. Four full surveys have only 10 labels: `chipotle-in-adobo`, `masa-harina`, `sweet-potato-fry`, and `turkey-pepperoni`.
- **Other foods still counted:** okara and plain soy as flour (records 2396330, 2404939, and 2669484), hot dogs sold with buns (2444971), and salami and pepperoni sold with cheese, bread, or nuts (2476008, 2604845, and 2598467). None changes a result.

## Counts

| Measure | Since the last checkpoint | In all |
| --- | --- | --- |
| Entries changed | 36, 12 of them new | 168 of 605 seed entries reviewed; 184 entries state a basis, `unknown` included |
| Faults caught by a check | Several names, by the change report | Not counted |
| Faults caught by the reviewer | Kielbasa’s soy, two surveys’ terms, and names for the blend in three rounds | Not counted |
| Faults caught by the maintainer | The blend’s missing names, by a second assessment made for the maintainer | Not counted |
| Score, public test lines | 719 of 1,248, from 677 of 1,203; 9 can’t be checked | The same |
| Score, hidden test lines | Not scored | 19 of 300 on the untouched seed |
| Entries left `unknown` | 3 | 7 |
| `mayContain` items added on belief | Turkey pepperoni, jalapeño poppers, chickpea flour, soybean, and six entries listed ahead of their batches | 13 classes over 10 entries still rest on belief |
| Items sent to the maintainer | 7 labels given (72, 77, 88, 90, 91, 95, and 98), and 2 waiting | Those, and earlier reports’ |
| Time and cost per batch | Batch 4: about an hour before review. Dollars not measured | As `STATUS.md` has it |

Surveys on file: 61, from 30. The checker gives 0 errors, 526 known faults, and 68 warnings: 41 `spelling`, 20 `parent-lacks`, 4 `plural`, and 3 `whole-part`. All 273 tests pass.

## Lessons

| Open lines | Become |
| --- | --- |
| Tests drawn from the labels’ own wordings | Change 2. The commonest contexts alone would have missed this fault, so the list must be of wordings that are a class’s only sign |
| The pass for made foods after each batch | Rule U |
| Terms that draw one kind, let other foods in, or are too narrow (three lines) | Change 3 and rule T. The same fault in four foods can’t stay a note |
| Hyphened foods; plurals of a new name; short names; names that take a word; a preparation word in a name; a number in a name | One worked example in `docs/STYLE.md`, “Before you add a name” (change 6) |
| Work that went on while a fix waited; a hiding line left as an open question | Question 1 |
| A merge before its review; new names that count as loosenings; the list of preparation words | The first two dropped, since rules cover them. The last stays open until Phase 3 |

## The rules

- **Broken.** “All work waits until the fix is merged” was not kept. Batch 4 found that “beef stick” reads in full as beef and hides soy, and that is itself a trigger; its fix waits for the label while other work goes on (question 1). The faulty terms, in more than one piece of work, were a trigger as well.
- **Silent.** Proposed for “How to work”:
- **T:** “With every survey, list the commonest label descriptions that hold the entry’s name and aren’t counted, with a reason for each kind. When a result rests on one or two labels, or on one maker, read those labels and say so.”
- **U:** “End each batch with the pass for made foods named after its entries.” **V:** “Write a test line’s expectation from the food, never from what the catalogue says today, and give the reason when a cook wouldn’t expect it.” “Soy flour” expected tree nuts only because almond flour sat under flour. Correcting such a line still needs the label: a check can’t tell a wrong expectation from a lost one.

## The plan

Changes 1 to 3 come before batch 5, whose cured meats will lean on the same terms and wordings. The order of batches stays. The next checkpoint, due after seafood, first makes the draw of 30 owed here, then looks at fish the tool can’t name and at surveys of 10 to 12 labels.

## Questions for the maintainer

1. **May other work go on while the fix for a hidden allergen waits only for your label?** The roadmap says all work waits until the fix is merged, and also “Keep working on other batches while you wait.” The first is the narrower rule, so it governs today. *Yes* lets other batches be written, reviewed, and merged once the fix is written, reviewed, and green, if they touch none of its entries or names; no release is made meanwhile. *No* stops everything until the label is on, which can take hours. **Recommend yes.** The wait then protects nobody, since nothing is released, and the fix still comes first.
2. **When may a warning kept on belief come off?** Bratwurst may hold milk on 2 of 53 labels from 2 makers, under the threshold: one lists dry milk, and one cheddar. Turkey pepperoni’s only milk label was the tool’s misreading, and none of its 10 labels declares milk. *Removing* either loosens an allergen and takes the label. *Keeping* both leaves turkey pepperoni with a warning nothing supports. **Recommend keeping bratwurst’s and removing turkey pepperoni’s,** with this rule: such a warning stays while any counted label truly declares the class, and may come off, with the label, once a full survey shows none.
3. **Should the other sausages leave the plain meats, as beef salami and turkey pepperoni did?** A recipe that asks for chicken isn’t satisfied by chicken sausage, so they fail the parent test, though the roadmap’s own example puts chicken sausage under chicken. *Yes* puts chicken, turkey, and pork sausage under `sausage` alone, and beef hot dogs under `hot-dog` alone, each containing its meat, and corrects that example. Bratwurst and the like stay under pork sausage, as true kinds of it. With the three approved moves that wait for a source, 7 of the 20 `parent-lacks` warnings end, by a count and not a trial. *No* keeps those warnings for good, since plain meat can’t carry a sausage’s allergens. **Recommend yes,** as a new approval: the table you approved doesn’t list these moves.
4. **When does an entry have enough names?** The flour blend has 108, after four pull requests, and reviewers still find more. “Flour (gluten-free if needed)” can’t be caught by a name at all. *A stopping rule* lets the reviewer close the set when every wording that two makers use on labels reads right, and one round of 50 new lines finds none that loses a warning. Lines left over are listed in `STATUS.md`. *No rule* means each move waits for as many rounds as reviewers care to run. **Recommend the rule,** with the reviewer deciding, except that a leftover line that loses a warning always comes to you.

## Changes proposed

Each is its own pull request. None has been made.

1. `tools/labels.py` and its tests: read the hiding wordings in the first table. They only add classes. May merge after review, run over every label first.
2. `tests/test_survey.py`: a labeled case for each wording in both tables, drawn from a list of wordings that are a class’s only sign. May merge after review.
3. `tools/survey.py`: print the commonest uncounted descriptions that hold the entry’s name, and mark each result within two labels of a threshold or from one maker. May merge after review.
4. `tools/labels.py`: stop reading “soy bean oil” as soy, along with “chickpea miso,” “hemp cream,” “cream of tarter,” “coco butter,” “egg shade,” and “lobster mushrooms.” This drops words, the dangerous kind, so it goes apart from change 1, and a reviewer reads every class lost. It lets through what is caught today, so it needs the maintainer.
5. `docs/ROADMAP.md`: rules T, U, and V. Each only asks for more. May merge after review.
6. `docs/STYLE.md`, then `docs/LESSONS.md`: the example on names, and the settled lines. May merge after review.
7. `docs/ROADMAP.md` and `catalogue/`: what the answers to questions 1 to 4 call for. Needs the maintainer.
