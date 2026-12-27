# Checkpoint 08: Phase 1, after the plain cuts of meat

- **Date:** 2026-12-27
- **Covers:** the pull requests merged since checkpoint 07 (100, 101, 106, 107, 109, and 111 to 121), at commit 7af75dc. Pull requests 122, 123, and 124 are open and were read, not audited.
- **Held because:** five events. A tool gave a wrong answer that its tests didn’t catch, a rule can be read two ways, the same kind of fault came up in two rounds of work, many of the entries being written are `unknown`, and raw meat has few labels.

## Verdict

**The entries for the plain cuts are sound, but five gravies, beef base, steak seasoning, and four breads and soups hide an allergen on `main` today.** “Turkey gravy” reads as turkey with a word left over and warns of nothing, and 30 of 35 labels declare wheat. All 87 surveys on file give the same result when run again. The scan can’t see these foods, because it keeps only lines read in full. Their fix comes first. Then work may go on, seafood included, once the scan shows such lines.

## Audit of the sample

The first pool is the 42 entries that gained a basis since commit 491a5c8. The second is the 200 that had one. The draws are `random.Random(8).sample(sorted(ids), 20)` and the same with 10. About 200 lines were read with the app’s reader, and about 70 trial surveys were run on the names and on foods named after them.

| Entry | Result |
| --- | --- |
| `turkey` | **Hides an allergen.** “Turkey gravy” (below) |
| `steak` | **Hides an allergen.** “Steak seasoning” (below). The scan’s reason for “steak” names seasonings and sauces and says none is hidden |
| `bacon-bit` | **Fault, not hidden.** “Imitation bacon bits” and “bacon flavored bits” are names of it. Soy is on 11 of their 11 labels, from 8 makers, and the entry says only that they may hold it |
| `chicken-breast`, `chicken-wing` | “Chicken cutlets,” the fillets, and buffalo wings are known. Pull requests 122 and 123 take up all but the fillets |
| `ground-lamb`, `ground-bison` | `unknown`, rightly by today’s rule (question 4) |
| `beef-chuck`, `bison`, `chicken-thigh`, `deli-turkey`, `duck`, `ground-turkey`, `hot-link`, `oxtail`, `pork`, `pork-loin`, `pork-shoulder`, `pork-tenderloin`, `whole-chicken` | No fault. The labels read for a plain cut that declare anything are sauced, seasoned, or prepared kinds |
| `banana`, `bologna`, `capicola`, `celery`, `coconut`, `cremini-mushroom`, `dill`, `jalapeno-popper`, `kale`, `sweet-potato-fry` (earlier) | No fault. “Dill dip” (milk on 8 of 8 labels) is a dip for the Phase 3 list |

**What hides an allergen.** Each line reads as the plain food, leaves a word over, and warns of nothing. Cooks buy each as an ingredient. The counts are the survey tool’s.

| Line | Reads as | Labels show |
| --- | --- | --- |
| “Turkey gravy” | Turkey | 35 labels from 26 makers: wheat on 30, milk on 21, and soy on 11 |
| “Chicken gravy” | Chicken | 23 from 18: wheat on 19, milk on 19, soy on 9, and egg on 2 |
| “Beef gravy” | Beef | 23 from 17: wheat on 21, soy on 21, and milk on 12 |
| “Mushroom gravy” | Mushroom | 7 from 7: wheat on 7, soy on 6, and milk on 4 |
| “Pork gravy” | Pork | 5 from 5: wheat on 5 |
| “Beef base” | Beef | 15 from 6: soy on 6, wheat on 2, and milk on 2 from one maker |
| “Steak seasoning,” “steak rub” | Steak | 38 from 30: soy on 5, from 4 makers |

- **How they got through.** None is an entry or a name today, and no review listed them. The rule on made foods names the fried, stuffed, covered, coated, and filled kinds, the dip, and the bar, and no gravy, base, or seasoning. The scan drops a line that leaves a word over. It also passes over “seasoning” as a plain word, so steak seasonings were filed under “steak.”
- **How far it goes.** A copy of the scan, changed to list only lines with a word left over, gives 73 lines for meat, and 145 for produce, with at least 5 labels each. Most are dishes and snacks. Four more that cooks buy as ingredients are potato rolls (wheat on 10 of 10 labels), hot dog rolls (wheat on 25 of 26), and tomato soup and mushroom soup (wheat on 12 of 14 and 7 of 12). Each hides its allergen the same way. Hot dog rolls warn only of possible milk.

## Counts

| Measure | Since the last checkpoint | In all |
| --- | --- | --- |
| Entries changed | 54: 42 gained a basis, 8 of them new, and 12 more changed | 218 of 605 seed entries reviewed; 242 entries state a basis |
| Faults caught by a check | The scan listed 40 lines for batch 6; 11 hide an allergen | Not counted |
| Faults caught by the reviewer | “Turkey ham” and “beef strips” marked as hiding nothing, among others | Not counted |
| Faults caught by the maintainer | None found on record | Not counted |
| Score, public test lines | 732 of 1,269, from 715 of 1,250; 21 can’t be checked, from 17 | The same |
| Score, hidden test lines | Not scored | 19 of 300 on the untouched seed, at the Phase 0 gate |
| Entries left `unknown` | 3 of 42 (ground lamb, ground bison, and ground meat), for want of labels. The open pull requests add 7 of 16 | 16 |
| `mayContain` items added on belief | None listed | As `STATUS.md` has it |
| Items sent to the maintainer | 6 labels, all given (100, 101, 106, 107, 109, and 111); 3 wait (122, 123, and 124) | Those, and earlier reports’ |
| Time and cost per batch | Batch 6: 28 minutes from opening to merge. Writing time and dollars not measured | As `STATUS.md` has it |

The checker gives 0 errors, 476 known faults, and 94 warnings. All 294 tests pass.

## Lessons

| Open lines | Become |
| --- | --- |
| Forgiven preparation words | Stays open until Phase 3, as checkpoint 03 said |
| Terms that draw another food (beef sticks); a reason that names kinds without reading the labels (“turkey ham”) | One rule (rule A). Seen in two rounds, so no longer a note |
| “Links” is a skipped word | Dropped. The scan reads it, and 122 gives those names entries |
| A survey counts no meat, so casings are missed | A rule (rule B) |
| The work in a `whole` batch is in the names beside the cuts | Change 2, and the wording of the rule on made foods |
| A move and a new entry under one parent, together | A line in the style guide’s example 13 |
| Ground foods | Question 4 |
| Dishes that read in full | Question 2 |
| “Sauce” counts as a plain word (on 122) | Change 3 |
| Labels left out for their aisle (on 122) | Change 3 |
| A warning passed to gelatin (on 122) | Dropped. The change report lists it, and the reviewer already reads that list |

**The survey tool.** Over the 87 surveys, 26 counted labels carry “sauce,” “seasoning,” “blend,” or the like where no term does. With “sauce,” “paste,” and “seasoning” taken off the plain list and made words for another food, two records change: meatballs (106 labels to 102) and prepared horseradish (34 to 33). No result changes.

## The rules

- **Read two ways: a raw cut that also names a package.** The roadmap already has the answer, under “Allergens”: when a whole food’s plain name is also what cooks call a made food, the entry stays `whole` and is listed in the `exactMayNodes` of each class the made food may hold, as horseradish is. For cutlets, 123 uses the rule for a hiding name and gets an `unknown` entry. Tried here on a copy: `chicken-cutlet`, `whole`, under chicken breast, listed for wheat, milk, egg, and soy. The line gives all four warnings, chicken breast gives none, the score stays at 732, and the change report lists no loosening. The checker gives 9 warnings that need a written reason (question 1).
- **Read two ways: a dish that reads in full.** Proposed: “A dish whose line reads in full gets an entry under prepared foods when its labels are for one dish. When the name covers many dishes, it gets no entry: its reason in `tests/scan-lines.json` says that it hides an allergen, and `STATUS.md` lists it” (question 2).
- **Silent on lines with a word left over.** Proposed, for the rule on made foods: add “as a gravy, a base, a seasoning, a soup, or a roll” to the forms it names.
- **Rule A, broken twice.** Proposed: “Before a survey’s numbers or a reason that a line hides nothing is written down, read the description of every counted label that declares a class, and of every one left out for its aisle. A sentence says ‘every’ or ‘none’ only when the count is beside it.”
- **Rule B, silent on casings.** Proposed: “Count the casings on the labels of any food sold in one, before its entry says which meats it may hold.”
- **Answer 2 to checkpoint 07, still unwritten.** Proposed: “A plain cut of a `surveyed` food, with nothing added, may rest on that food’s survey. Its own record in `evidence/` holds the terms for its own name, the labels they found, and the survey it rests on. When those labels show a class that survey doesn’t, the entry has a survey of its own or stays `unknown`.” The checker would refuse such a record when the entry isn’t under the surveyed food.
- **Not a reason to stop:** `unknown` entries that come from thin surveys. They are right, and the count comes from the kind of food.

## The plan

1. **First, the seven foods in the table above, and the four breads and soups** (change 1). Until those are written, reviewed, and green, nothing else is written.
2. **Then the scan and the survey tool** (changes 2 and 3).
3. **Nothing found here holds up 122.** 123 waits for question 1, and 124 for question 2.
4. **Seafood after that,** in one batch of 34. Scan for lines with a word left over as well. Survey imitation crab, fish sticks, and smoked and cured fish first, then fish sauce, stocks, and spreads named after a fish.

**The checkpoint after seafood is still needed.** This one saw no seafood, and the risk there is new: fish that the label tool can’t name. It should look first at that, then at how the changed scan worked.

## Questions for the maintainer

1. **Should a raw cut that also names a breaded package stay the cut, and warn?** This covers chicken cutlets and chicken fillets. *Yes* reads the line as a cut of chicken that may hold wheat, milk, egg, and soy. Only cutlets were tried. A cook with raw chicken sees warnings that don’t apply. *No* keeps 123’s `unknown` entry, which gives the same warnings and also says the line couldn’t be checked. **Recommend yes.** Cooked beef strips stay as 123 has them.
2. **Should a dish that reads in full get an entry?** *Yes* merges 124 as it stands. Chicken pasta and chicken rice get none, since each name covers many dishes. The cost: “chicken with parmesan” then says it holds wheat, which is false for a cook who means the two foods. *No* leaves wheat hidden on 12 of 12 labels of chicken parmesan. **Recommend yes.**
3. **Should “chili” stop reading as the pepper alone?** Soy is on 56 of 120 labels of canned chili and wheat on 35, and “1 can chili” warns of nothing. *Yes* gives “chili,” “canned chili,” and “turkey chili” a general entry that may hold the pepper, meat, soy, and wheat, with whatever else its survey shows. “Chile,” “chili pepper,” and the named peppers stay as they are. The cost: “1 chili, minced” warns too. *No* leaves it hidden. **Recommend yes,** after a trial on the test lines. It needs the label.
4. **May meat that is only ground be `whole`?** *Yes* covers one meat with nothing added, when its own labels were looked for and none shows an allergen. Four full surveys, 277 labels in all, have nothing to declare. Ground lamb and ground bison would then be checked. *No* leaves them `unknown`. Plain “ground meat” stays `unknown` either way. **Recommend yes.**

## Changes proposed

Each is its own pull request. None has been made.

1. `catalogue/` and `tests/lines/`, in two pull requests: entries for the five gravies, beef base, and steak seasoning, then for potato rolls, hot dog rolls, tomato soup, and mushroom soup, each with a survey and a test line. Needs the label, since each line stops being the plain food.
2. `tools/scan.py`: list, in a group of their own, the lines that leave a word over, and don’t pass over “sauce,” “seasoning,” or “paste.” May merge after review.
3. `tools/survey.py`: “sauce,” “paste,” and “seasoning” mark another food unless a term holds them, and the tool prints the classes that labels left out for their aisle declare. File the two changed records again. No threshold changes. May merge after review.
4. `docs/ROADMAP.md`: rules A and B, the longer list of made foods, and the rule for answer 2 with its check. May merge after review.
5. `catalogue/`: an entry for imitation bacon bits that contains soy. Needs the label.
6. `docs/STYLE.md` and `docs/LESSONS.md`: the example and the settled lines. May merge after review.
7. What the answers to questions 1 to 4 call for. Needs the maintainer.
