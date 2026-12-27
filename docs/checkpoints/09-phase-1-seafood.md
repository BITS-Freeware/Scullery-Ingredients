# Checkpoint 09: Phase 1, after seafood

- **Date:** 2026-12-27
- **Covers:** pull requests 129, 130, 131, 133, and 134, at commit 43516ed. Pull request 135 is open, and its branch was read and tried, not audited in full.
- **Held because:** the schedule. Seafood is the second group since flours and sweeteners.

## Verdict

**The seafood entries are sound, and no plain fish or shellfish in the sample hides an allergen that `STATUS.md` doesn’t list. Oyster sauce does, on `main`, and so do other seed entries the roadmap said to survey first.** “2 tbsp oyster sauce” reads in full and warns of nothing, and 8 of 11 labels declare wheat. Those fixes only add warnings, so they need no label, and they come first. Much of the queue for the label can shrink the same way: an entry for the one word “breaded” warns on every breaded food and loosens nothing.

## Audit of the sample

The 16 entries were chosen, not drawn, toward names where an allergen could hide. That departs from the roadmap’s random draw of 30, and no earlier work was drawn. About 330 lines were read with the app’s reader. The five surveys in the table that are on file give the same records when run again.

| Entry | Result |
| --- | --- |
| `salmon`, `cod`, `shrimp`, `crab`, `clam`, `sardine`, `oyster` | No fault in the plain names. The labels that declare more are breaded, sauced, stuffed, or made foods |
| `anchovy`, with “anchovy paste” | No allergen hidden. All 7 paste labels, from 7 makers, list anchovies, salt, and oil or an acid at most. It is still a made food under a `whole` name |
| `herring`, with “pickled herring” | No allergen hidden. The cream kinds are already listed |
| `smoked-salmon`, `imitation-crab`, `canned-tuna` | Right |
| `tuna`, `tuna-steak` | Right. The steaks that declare soy, wheat, or sesame are rubbed, marinated, or poke kinds |
| `roe` | Warnings right. **Two sentences are wrong** (below) |
| `seafood-mix` | Right, and errs toward the warning |

**What hides an allergen and isn’t in `STATUS.md` as a fault to fix.**

| Line | Reads as | Labels show |
| --- | --- | --- |
| “Oyster sauce” | Oyster sauce, in full, no warning | 11 labels from 8 makers: wheat on 8, soy on 5, and fish and crustacean shellfish on 2 from one maker |
| “Salmon cakes” | Salmon, a word left over | 4 from 3: wheat on 4, egg on 4, and milk on 3 |
| “Stuffed flounder,” “stuffed sole,” “stuffed shrimp,” “stuffed cod” | The plain food, a word left over | 5 stuffed fish and shrimp labels: milk and wheat on all 5, and egg and soy on 3 |
| “Tuna burgers” | Tuna, a word left over | 5 from 4: egg on 3, and milk, wheat, and sesame on 1 each |
| “Shrimp cocktail” | Shrimp, a word left over | 18 from 11: soy on 4 from 2 makers, and wheat on 1 |

- **Oyster sauce is not alone.** 45 test lines read with no word left over and still lack something they expect. About 33 of them name seed entries not yet reviewed and lack an allergen, or the certain level of one. Twelve give no warning at all, among them za’atar (sesame on 6 of 6 labels), chili oil (sesame on 2 of 7), Shaoxing wine, and bouillon. Barbecue sauce lacks soy (26 of 161), hoisin sauce lacks sesame (8 of 11), and gochujang lacks wheat (1 of 3).
- **How they got through.** The roadmap’s “Surveys first” names oyster sauce, chili oil, gochujang, and za’atar, and asks for each before its batch. A few were done after checkpoint 05. Nothing in `STATUS.md` tracks the rest.
- **What `STATUS.md` says about roe is short.** It counts 7 packs that spell out masago. A search of every ingredient list finds 12 that spell out masago or seasoned capelin roe, from 4 makers. All 12 list soy in it, 3 list wheat, and 3 list crab extract. It also says that tobiko lists no soy. One of the 3 labels that spell tobiko out does (record 2484007).
- **The label tool reads “soy bean oil,” in three words, as soy.** “Soybean oil” isn’t read so. 206 current labels are read as soy for that spelling alone, and one of them is in a survey on file (pork rinds). Most of the soy on sardines is this. The fault only adds warnings.

## Counts

| Measure | Since the last checkpoint | In all |
| --- | --- | --- |
| Entries changed | 34 seed entries reviewed, and 2 new (canned tuna and tuna steak) | 252 of 605 seed entries reviewed |
| Faults caught by a check | The scan listed 75 lines: 45 hide an allergen, 32 of them dishes and snacks. The change report caught “tuna fish” | Not counted |
| Faults caught by the reviewer | Soy in masago, labels that first surveys missed, and notes that say too much, in each of 3 reviews | Not counted |
| Faults caught by the maintainer | None found on record | Not counted |
| Score, public test lines | 737 of 1,280, from 732 of 1,269; 29 can’t be checked, from 21 | The same |
| Score, hidden test lines | Not scored | 19 of 300 on the untouched seed |
| Entries left `unknown` | 3 of 34 (roe, bonito flakes, and mixed seafood) | 19 |
| `mayContain` items added on belief | Soy, wheat, and crustacean shellfish for roe | As `STATUS.md` has it |
| Items sent to the maintainer | 4 new labels wait (126, 127, 128, and 135) | 6 labels wait (with 122 and 124), and 123 waits for an answer |
| Time and cost per batch | From opening to merge: 24 minutes (133) and 50 (134). One separate review each for 133, 134, and 135. Sessions, writing time, and dollars not recorded | As `STATUS.md` has it |

The checker gives 0 errors, 442 known faults, and 97 warnings. All 299 tests pass.

## Lessons

| Open lines | Become |
| --- | --- |
| Forgiven preparation words | Stays open until Phase 3 |
| Ground foods; “chicken parmesan” | Stay open for the answers to checkpoint 08 |
| The can shares the fish’s name | A rule (rule C) |
| “Imitation” reads as nothing in the app and as crab in the tools | Change 7. The tools should read it as the app does |
| Reading labels took most of the batch’s time; the list of labels left some out | Change 5 |
| Masago is sold only inside other foods | A rule (rule D) |
| “Tuna fish” took a word from another entry | Dropped. The style guide’s twelfth example has it, and the report caught it |

## The rules

- **“Surveys first” was not finished, and nothing noticed.** Change 1 finishes it, and `STATUS.md` lists each such line until it is done.
- **Rule A, add before you take away.** Proposed: “When a made food hides an allergen under a plain food’s name, look first for the word that makes it that food, such as ‘gravy.’ An entry for that word alone adds its warnings to every line that holds it and takes nothing away. The entry for the whole name comes after, with the label if it needs one.”
- **Rule B, keep what needs the label apart.** Proposed: “A pull request that needs the label holds nothing that could merge without it.” 128 holds back new warnings on taco seasoning, which warns of nothing today.
- **Rule C.** Proposed: “Survey the canned, smoked, cured, and sauced names of a `whole` food as foods of their own.”
- **Rule D.** Proposed: “When few labels are sold under a name, search the ingredient lists of every label for it, whatever the label is called, and give the count.”
- **“Read the labels behind a number” was broken in three reviews and again here.** A rule of care doesn’t hold when numbers are typed by hand. Let the tool write them (change 5).
- **The horseradish pattern stays with tuna.** On canned fish, soy is on 40 of 357 labels of tuna. It is on 2 of 61 of canned pink salmon, and on 6 of 184 of sardines, 5 of them for soybean oil alone. No allergen beyond their own is on any of 67 labels of canned crab or 30 of anchovies. Two of 40 for clams are a sauce and that oil, and two of 37 for oysters are a stew and a butter sauce.
- **A thin survey may still force “contains.”** It takes at least 5 labels, all of them alike, and it can only warn more. In a wider count, 18 of 20 labels named as a seafood mix, medley, or blend declare crustacean shellfish. No change.

## The plan

1. **First, the warnings that only grow** (change 1), then the words that carry a warning (changes 2 and 3).
2. **Then Dairy and Eggs (57).** It may start while the labels wait, since the fixes touch other entries. Survey flavored, filled, breaded, and plant-based kinds first, with dips and spreads.
3. **The queue.** Take what needs no label out of 126, 127, and 128. Open no more lists of breaded or fried names.
4. **The next checkpoint** is due after Nuts and Seeds. It should look first at whether change 1 is done, then at false warnings from the new words.

**Tried on a copy.** An entry with the names “breaded” and “battered,” which may hold wheat, milk, egg, and soy, gives those warnings on breaded snapper, breaded oysters, and breaded chicken. The change report says “No loosening,” the checker gives no error, and the score stays at 737. It does the same on top of 135. Adding “gravy,” “chowder,” “bisque,” “nugget,” “burger,” and “patty” loosens nothing either, and “turkey gravy” then warns. The trial isn’t a review.

## Questions for the maintainer

1. **May an entry stand for “breaded” and “battered,” though neither is a food by itself?** *Yes* covers every fish, meat, and vegetable at once, in the app versions already in use, and no request to the app is needed. The cost: the line shows one more ingredient, and the app says it couldn’t check it while the entry is `unknown`. *No* leaves a list of names, or a request to the app that can’t reach older versions. **Recommend yes.**
2. **May “nugget,” “patty,” and “burger” have entries the same way?** *Yes* warns on salmon burgers, chicken nuggets, and beef patties without a label. The cost is a false warning on a line such as “gold nugget squash” or “peppermint patties.” *No* leaves them to 122 and later lists. **Recommend yes.**
3. **Should 135 get its label as it stands?** *Yes* gives certain wheat to breaded fish, shrimp, and clams, and covers “fried,” “popcorn,” and “clam strips,” which question 1 doesn’t reach. The cost: “1 lb shrimp, fried” says that it holds wheat, even when the cook uses none. *No* leaves the sold packs hidden. **Recommend yes,** with no more “fried” names after it.

## Changes proposed

Each is its own pull request. None has been made. “Neither” means it may merge after review.

1. `catalogue/` and `evidence/`: survey oyster sauce and the other unreviewed entries behind the test lines that read in full, and add what the labels show. Neither.
2. `catalogue/`: “gravy” from 126, and “chowder,” “bisque,” and the taco seasoning warnings from 128, each alone. Neither, if the change report finds no loosening. The rest of 126 and 128 keeps its need for the label.
3. `catalogue/`: the entries for “breaded” and “battered,” and for “nugget,” “patty,” and “burger.” Needs the answers to questions 1 and 2.
4. `catalogue/`: anchovy paste, pickled herring, and masago with tobiko become entries of their own. On a copy, the change report finds no loosening, though `STATUS.md` says that the first two need the label. Pickled herring has a full survey with fish alone (10 labels from 6 makers). Anchovy paste is `unknown`, on 5 counted labels. Neither.
   Caviar and salmon roe keep the warnings on belief: their survey is one label short of full (9 labels from 5 makers). Taking the warnings off later needs the label.
5. `tools/scan.py` and `tests/scan-lines.json`: the tool prints every label behind a line that declares a class, and writes the counts and record numbers itself. The hand-written reason says only what kind of food they are, and a check refuses a number in it. Neither.
6. `tools/labels.py`: read “soy bean oil” and “soybeans oil” as “soybean oil,” run over every label. Neither.
7. `tools/catalogue.py`: read “imitation” as the app does. Neither, unless the change report finds a loosening.
8. `docs/ROADMAP.md` and `docs/LESSONS.md`: rules A to D, and the settled lines. Neither.
9. `STATUS.md`: correct the roe sentences, list the lines in the second table, and move the notes on finished batches to `docs/phase-1/`. The file has about 20,000 words, and 7,000 are those notes. What is still open stays, in one list. Neither.
