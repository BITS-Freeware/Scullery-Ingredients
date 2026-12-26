# Status

- **Phase:** 1, the review of every seed entry ([docs/ROADMAP.md](docs/ROADMAP.md)). Phase 0, Foundation, is done: every item of its gate was met on `main` on 2026-12-24 (“The gate” below), and the checkpoint held at the gate is merged with the maintainer’s answers. The maintainer approved the Phase 1 table on 2026-12-25, and it is on `main` since pull request 49.
- **Last done:** the third batch of Phase 1, which is flours and sweeteners. 25 of its 26 entries are reviewed, after the 72 vegetables and the 49 fruit and herbs (“Seed entries reviewed” below). 167 of the 605 seed ingredients are reviewed with the fourth batch, which is sausages, salami, and meatballs (21 entries). Almond flour has its basis and waits to move. After the batch, the roadmap’s rule on made foods named after a `whole` entry was applied to all three batches (“Open questions” below): six made foods that read as the plain vegetable have entries now, which are creamed spinach, jalapeño poppers, sweet potato fries, kale chips, onion rings, and mashed potatoes (pull requests 89, 90, and 91), and the flour blend has 38 more names (88).
- **Scores on the test lines:** 709 of 1,236 correct, and 9 lines that can’t be checked, with the fourth batch (2026-12-26): no line lost a warning, four more can’t be checked because ’nduja, linguiça, and merguez are `unknown`, the line for mortadella is right now, and a new line for “4 brats” is right. Before that, 711 of 1,235 correct, and 5 lines that can’t be checked, with version 2 of the reader program, which reads “half & half” as half-and-half (2026-12-26). Three lines for hyphened coatings are new, and each warns as it should and leaves its coating word over. Before that, 710 of 1,232 with three more names for the flour blend (pull request 95). Before that, 707 of 1,229 correct with onion rings and mashed potatoes in (pull requests 90 and 91, 2026-12-26). Before that, 703 of 1,225 correct with the blend’s other names (pull request 88) and four made foods named after a vegetable (89). Before that, 693 of 1,215 correct, and 5 lines that can’t be checked, once the flour blends, fried onions, and cheese-stuffed olives were in (2026-12-26). Before that, 685 of 1,207 correct, and 5 lines that can’t be checked because their entries are `unknown`, since checkpoint 05’s first fixes (2026-12-26): four new lines for coated raisins and soy, and the lines for imitation crab, which now warn as their labels show. Before that, 677 of 1,203 correct, and 5 lines that can’t be checked because their entries are now `unknown` (“Entries left `unknown`” below). That is no fall by the roadmap’s rule: no line lost a warning. It was 681 before, since chipotle in adobo is an entry of its own and its line is read whole. It was 680 once chocolate, buns, and turkey bacon warned of soy. Before that, 675 of 1,203 (2026-12-25): the 672 of 1,200 that the untouched seed had (2026-12-24) and the first batch of Phase 1 kept, and three lines for horseradish added with its fix. The hidden lines stood at 19 of 300 on the untouched seed. The first figure was 673 until the line for plain bagels was corrected to expect what plain bread does. The second set, the public recipe library’s lines, is empty, since the library holds no recipe yet.
- **Next step:** almond flour’s move, now that “GF flour,” “low-carb flour,” and “gluten-free pizza flour” read as the blend (pull request 95, with the maintainer’s approval label, 2026-12-26), and the names “self rising flour” and “graham flour”. Then the two changes to the catalogue that the maintainer’s answers to checkpoint 05 call for: the federal standard’s names for flour, and the four names that leave their entries. A pull request of its own, which needs the label, brings an entry for beef sticks and the names the fourth batch couldn’t add (“What batch 4 found” below). Then the rest of meat and seafood, in the order the roadmap gives: hams, bacon, and other cured or deli meats next. The moves follow [docs/phase-1/moves.tsv](docs/phase-1/moves.tsv) and the three conditions in [docs/phase-1/README.md](docs/phase-1/README.md). Chili oil moves only with the source for soy, and rice wine only with the source for wheat. Sesame oil and walnut oil move before the gate under a new approval.
- **Waiting on the maintainer:** making `validate`, `reader`, `shrank`, and `dco` required checks, and allowing `pull_request_target`, both asked for. On 2026-12-24 the maintainer asked that the open pull requests be merged for him, and new ones as they become available, rule changes included. Still his alone: the label that approves a loosening, and everything [docs/ROADMAP.md](docs/ROADMAP.md) lists under “How to work” as a reason to stop and ask.
- **Checkpoints:** the first was [01](docs/checkpoints/01-phase-0-step-1.md), held 2026-12-23. The last was [04](docs/checkpoints/04-phase-1-batch-1.md), held 2026-12-25 after the first batch of Phase 1, because a rule can be read two ways. It found one hidden allergen, fixed in pull request 56, and asked the maintainer four questions, answered on 2026-12-25. The last was [05](docs/checkpoints/05-phase-1-flours-and-sweeteners.md), held 2026-12-26 on schedule, after flours and sweeteners. It found four lines that hide an allergen, all from the starting data: “french fried onions” (wheat), “cheese-stuffed olives” (milk), “yogurt-covered raisins” (milk and soy), and “soy flour” (soy). Its first three changes fix them: pull requests 74, 75, and 76 are merged after a separate review, and pull request 77 is merged with the maintainer’s label. It asked the maintainer four questions, answered on 2026-12-26. The made foods found afterwards by applying the checkpoint’s new rule to the three batches before it are the fault it had already named, so no further checkpoint was held for them; the next one looks at how the rule worked. The next is due after seafood.

## Phase 0 so far

Step 1, run on 2026-12-23:

- `python3 tools/build.py` on the moved seed writes an `ingredient-taxonomy.json` that is the seed’s file byte for byte (SHA-256 `7143e321094d83b3219c2ce0c32e2e59f7bd089120b32f887b83dde9ddea043b`), a `substitutions.json` that is too, and an `allergen-table.json` with the same data in the standard layout. A test repeats this from `seed/` on every run.
- `python3 tools/check.py` ends with `0 errors, 59 warnings, 702 known faults of the starting data`. The faults are in `tests/seed-faults.json`: 605 entries with no `basis`, 77 claims with no source, 10 substitution notes that name an ingredient the swap doesn’t list, 6 trade names, and 4 listings of 2 groups in `exactMayNodes`. The warnings are 37 names with a hyphen and no spaced spelling, and 22 plurals.
- `python3 -m unittest discover -s tests` runs 42 tests, among them 108 broken examples that are each refused for the rule they name and no other, and 9 ordinary edits that must pass.
- A reviewer who didn’t write the change checked it twice before it was merged. The seed move was exact. The two reviews found eleven ways past the checker, each now closed with a broken example. The most serious: an `unknown` entry could leave dangling references in the built files, or leave its line reading as a food with fewer warnings; a survey on file was ignored for an entry with no basis; and a narrower `mayContain` on a child could drop its parent’s warning.
- Tried ahead of the gate: the app’s reader program accepts the built tree, reads each of the 605 seed ingredients’ names as that ingredient, and finds the same allergens for each as `tools/catalogue.py` does. The gate repeats this in the `reader` workflow.

Step 2, run on 2026-12-24:

- `python3 tools/reader.py` ends with `1455 lines read by the app's reader, 0 of them otherwise than expected`. Those are every name and alias of the 605 seed ingredients. Each reads as its own entry and leaves no word over, and the program finds the same allergens as `tools/catalogue.py` in every one.
- `python3 tools/report.py --base` with a copy of `main` ends with `No loosening`.
- `python3 -m unittest discover -s tests` runs 110 tests. The reader’s tests use a stand-in for the program, since the real one is a download.
- Reviewers who didn’t write the change attacked it three times before it was merged. The first found five holes: a new name that overlaps another took a warning from a longer line unseen; two different losses could share one approval; a name that stopped reading wasn’t counted; a link could point the pull request’s files at `main`’s; and a pull request could edit the workflow that judges it. The second found three more: a removed alias changed the lines beside it unseen; an overlap was followed only one name deep; and a swap listed twice hid a lost `with`. The third read 5.5 million lines of its own making against the report and found one: a name with a possessive, such as “farmer’s soy”, was never followed, because its words were folded twice. Each is closed with a test but one. A pull request can again edit the workflow that judges it, as the last line of this list says. A fourth reviewer then confirmed the last fix with a reader of their own: 79 edits and 1.3 million lines, with no loss left unlisted.
- `python3 tests/fuzz_report.py --seed 1 --edits 100` ends with `100 edits, 224711 lines, 48849 losses the report lists, 0 it doesn't`, and seeds 2 and 3 end the same way on 238,089 and 239,014 lines. Each edit adds or removes a random alias, about one new alias in fourteen with a possessive, and each line is built of names around it. The test can find what it looks for: with the report set to follow an overlap one name deep, seed 1 finds 141 lines that escape, and with the double folding put back it finds 35.
- `validate` and `reader` passed on GitHub. `shrank` as merged failed to start: GitHub restricts `pull_request_target` on public repositories unless an Actions policy allows it, and that couldn’t be seen before the workflow was on `main`. It now runs on `pull_request` with `main`’s copy of the report, so a pull request can again edit the workflow that judges it, and only review catches that.

Step 3, written on 2026-12-24:

- `docs/STYLE.md` has ten worked examples: a whole food and its plural, a name with an apostrophe, a name that is the ID, a made food with a standard, a made food named for what it holds, a failed parent test, two parents, one word for several foods, a surveyed food, and a trade name.
- The five examples that give a whole entry with a basis, with almond flour moved as its example says, were put into a copy of the catalogue. `python3 tools/check.py` on that copy gave only the errors that say a fixed seed fault must come off the list, and one that the moved entry must follow its new parent, which the example says. The za’atar example is where the entry ends up: as printed it also asks for its survey record, which step 6 writes.
- A separate reviewer ran the examples again and read each fact against its source. Fixed from that review: the olive example had dropped four of the seed’s aliases; the almond flour example understated what plain flour loses; and one sentence said the checker refuses more than it does.
- The two standards the examples cite, 21 CFR 169.140 and 164.150, were opened for it. The survey figures are the pilot’s and are marked as such.

Step 4, written on 2026-12-24:

- `python3 tools/reader.py` ends with `1455 names read by the app's reader; problems: 0` and `cooks: 1200 lines; 676 read in full; 742 read but for preparation words; 1 read as nothing; 236 lack something; 32 misread; 673 correct; 71 warn of more; the two readers differ on 11`. The counts are in `tests/lines/score.json` and each line’s reading is in `tests/lines/readings.tsv`. `reader` fails when a pull request changes either without recording it.
- By file, correct of lines: baking 78 of 104; dairy and eggs 53 of 81; meat 78 of 101; seafood 48 of 89; produce 108 of 149; herbs, grains, and bread 79 of 121; oils, spices, and sauces 89 of 120; East Asian 30 of 95; South and Southeast Asian 11 of 55; Latin American and Caribbean 9 of 52; Middle Eastern, African, and European 27 of 81; nuts, drinks, stand-ins, trade names, and traps 63 of 152.
- 458 lines leave a word over that isn’t a preparation word. Most name a food the seed lacks, which is Phase 3’s work. 213 of them expect an allergen class, and the app misses an expected class in 142.
- 49 lines are read and still lack an allergen class the line expects. Some are disagreements to settle with a source in Phase 1: plain bread with neither milk nor egg; flour tortillas with wheat only as possible; chocolate with no soy; imitation crab with neither wheat nor egg; and za’atar with no sesame. Others are read as the wrong food: fish sticks as fish; spring roll wrappers as rice paper; amaretto as a liqueur; and chili crisp as chili oil.
- 32 lines read as something they must not. Among them: “unsweetened coconut milk” reads as coconut and milk, “egg replacer” as egg, “nut butter” as nuts and butter, “crab apples” as crab, “head cheese” as cheese, and “cream of wheat” as cream.
- One line was read as nothing with nothing left over: “half & half”. It looked read and carried no milk warning. Version 2 of the reader program reads it as half-and-half (2026-12-26), so no line is read as nothing now.
- The two readers differ on 11 lines. The gate needed none when this was written, and the tools read as the roadmap said the app does, which isn’t all the app does. [docs/LESSONS.md](docs/LESSONS.md) lists what the lines showed, for the checkpoint. Since then the lines are listed with their reasons in `tests/lines/differ.tsv` (see “The gate” below).
- Two reviewers who didn’t write the lines read them, the first all 1,200. 95 lines were corrected: 74 gained an allergen class, 48 of them soy in packaged food. The reviews also found that counts alone could hide a change, that a test could be weakened or removed unseen, that a comma added to a line made it another line to the app and the same line to the report, and that the preparation words had no rule of their own. Each is closed: the readings are recorded line by line, the change report lists a weaker or changed test as a loosening, and the checker refuses a preparation word that changes a food.
- `python3 -m unittest discover -s tests` runs 139 tests, with 19 new broken examples for the lines’ own rules. `python3 tools/check.py` ends with `0 errors, 59 warnings, 702 known faults of the starting data`.

Step 6, run on 2026-12-24:

- `tools/survey.py` counts the labels and `tools/labels.py` reads one. `tests/test_survey.py` has 88 labels, one for each way of reading a label wrongly. [docs/CHECKS.md](docs/CHECKS.md) says how to run the tool and how it decides.
- It was run on the pilot’s 25 foods against the Branded Foods download of 2026-10-29, the pilot’s own data. The terms are in `tests/survey/pilot-foods.json` and the counts in `tests/survey/pilot-results.json`.
- Five foods give another result than the pilot’s:
  - **Worcestershire sauce** no longer shows wheat. The pilot found it on 2 labels of 31, and one of them lists “wheat-free tamari”, which the pilot’s script read as wheat. One label is under the threshold. The result is “may contain fish, soy”.
  - **Ranch dressing** now contains milk, where the pilot said it may. 82 of 86 labels list milk, which is 95%. The pilot counted 90 of 96, with dry mixes among them and one label whose milk it missed. The result is “contains milk; may contain egg, soy”.
  - **Chicken bouillon** has a full survey where the pilot’s was thin: 11 labels from 10 makers, up from 9 from 9. The two more are a paste and a powder, whose descriptions say the name twice. One label lists milk. A thin survey takes any label, and a full one needs two makers, so milk is no longer shown. The result is “may contain soy”.
  - **Furikake** may also contain egg. One of its 4 labels lists “dried yolk powder”, and the pilot’s script had no word for yolk.
  - **Oyster sauce** no longer shows crustacean shellfish. The pilot counted 3 labels from 2 makers, and one of them names its oysters “molluscan shellfish”, which isn’t a crustacean. The two labels left list a fish paste with crustacean shellfish, and both are one maker’s, so a full survey doesn’t show it. The result is “may contain soy, wheat”.
- The other 20 give the pilot’s result, 7 with the same count and 13 with another. A name said twice in a description now counts once. A size written as one word, such as “20oz”, is no longer a word. “Sugar free” no longer rules a label out, and “mix” now does. A barcode written with and without leading zeros is now one label. Those changes moved two store categories across the 15% line: ketchup gained a second category, and harissa lost its seasoning category. And of two records for one barcode with the same date, the higher number now counts, where the pilot took whichever came first.
- So 18 of the 25 foods have a full survey, 6 a thin one, and 1 none. The roadmap’s sentence about the pilot says 17, 7, and 1, which is what the pilot found.
- The tool and the pilot’s script were both run on all 1,535 labels either one counted, and they read 45 differently. In 35 the pilot read soy from soybean oil in the brackets of a blend. In 5 it read “wheat-free tamari” as wheat. In 2 it read “molluscan shellfish” as a crustacean. In 3 the tool finds what the pilot missed: the yolk powder, a pesto that lists “parmesan” and no milk, and a ranch dressing whose egg, milk, and soy the pilot’s script dropped, because it took “may also contain smoke flavoring” for a precaution and blanked the list around it.
- That last fault was in the first version of the tool too, and the reviewer who didn’t write it found it by running the reader over every current label in the download. It hid a class on more than a thousand labels. A second fault read “goat milk” as oat milk on more than a hundred. Both are fixed, with the reviewer’s other findings: egg yolk, unqualified flour, more fish and nuts by name, a “contains” note that ran past its brackets, and barcodes counted twice. A second reviewer then switched off each pattern that drops words, one at a time, over every label, and read what came back. That review found no declaration hidden on more than a handful of labels, and found the oyster sauce misreading, flour behind a few more words, and tests that didn’t guard what they claimed to. Those are fixed too.
- Against the first version, the reader now finds wheat on 1,464 more labels of 224,041, milk on 1,182 more, soy on 584 more, egg on 312 more, and fish on 263 more. It no longer finds soy on 3,867, nearly all soybean oil in a blend, or milk on 297, such as cacao butter and cashew cream. A sample of each was read.
- `python3 -m unittest discover -s tests` runs 161 tests.

Step 5, run on 2026-12-24:

- A second session, which read none of the first set, wrote 300 lines. They are kept outside this repository, in the maintainer’s private files, and nobody who builds the catalogue reads them or how each was read. Only counts come back.
- A reviewer who wrote neither set read all 300 and corrected 7 expectations: 2 classes moved between `holds` and `may hold`, 4 classes removed from 3 lines, and 2 entry columns fixed. The same reviewer scored them with the app’s reader on `main` at commit d42005a, the untouched seed. [docs/CHECKS.md](docs/CHECKS.md) says how.
- The score: `300 lines; 29 read in full; 34 read but for preparation words; 0 read as nothing; 202 lack something; 30 misread; 19 correct; 20 warn of more; the two readers differ on 6`. On the same commit the first set has 742 of 1,200 read but for preparation words and 673 correct, so the first set’s score says little about lines the seed hasn’t seen. The two scores don’t measure the same thing, for the two reasons that follow.
- The two sets aren’t written in the same form. A first-set line is the ingredient alone, as the app holds it apart from its amount. A hidden line is the whole line of a recipe: 99% start with an amount, 67% hold a unit, 14% hold parentheses, and 10% a size and a package, such as a can of so many ounces. They average 4.9 words against 2.3.
- A third session counted the words the app left over in the hidden lines, by kind: 50 are numbers or units, 20 are sizes or packages, 83 say how a food is cut, cooked, or kept and aren’t on the list of preparation words, 46 are on it, and 332 are foods, varieties, or trade names. If the first three kinds were forgiven, 70 of the 300 would count as read, and 40 as correct. That closes about a quarter of the gap in lines read, by that session’s sorting of the words, which a second count put somewhat lower. The seed’s missing foods are the rest: the app found no entry at all in 144 of the 300 lines, against 224 of the first 1,200.
- The hidden set was meant to be hard. Its writer was asked for foods a catalogue of about 600 entries is likely to lack, and 33 of its lines use a trade name.

## The gate

Phase 0’s gate, item by item, on 2026-12-24:

| The gate asks | Met | Evidence |
| --- | --- | --- |
| Building the untouched seed gives the same tree, entry for entry | Yes | A test builds it and compares it byte for byte |
| The app’s reader accepts it | Yes | The `reader` check, on every pull request |
| `check.py` gives the same contents and allergens as the app’s reader for every seed entry | Yes | 1,455 names, no difference |
| The same for every test line, or the line is listed with one of the app’s three ways of reading as its reason, and none as a fault of the tools | Yes | The two readers differ on 9 of the 1,200 lines. `tests/lines/differ.tsv` lists them: 6 for a stand-in word, 2 for a word carried over to another part of the line, and 1 for a choice. None is a fault of the tools: the two that were are fixed, since the tools now end a name only where the app does. |
| The reviewer who scores the hidden lines has given each that differs one of the three reasons | Yes | Scored again on `main` at commit e96b76e on 2026-12-24, by a reviewer who writes no entries. The two readers differ on 4 of the hidden 300, each for a stand-in word, and none is a fault of the tools. The score is as it was: 34 read but for preparation words, and 19 correct. |
| Every broken example is refused | Yes | A test runs each one |
| The first score on both sets of lines is recorded | Yes | `tests/lines/score.json`, and the hidden set’s score above. The recipe library’s set is empty. |
| `survey.py` passes its tests | Yes | `tests/test_survey.py` |

The maintainer chose on 2026-12-24 to let the gate pass where the two readers differ for a listed reason, and the gate’s wording in the roadmap follows that answer. Every item was run again on `main` at commit e96b76e on 2026-12-24, and every item is met: 232 tests pass, among them 163 broken examples that are each refused; `python3 tools/check.py` ends with `0 errors, 45 warnings, 702 known faults of the starting data`; and `python3 tools/reader.py` ends with no problem and `the lines read differently, by the reason listed: stand-in 6; carried 2; or 1`. The next phase waits until the report of the checkpoint held at the gate is merged. The catalogue’s version stays at 2 until then.

## Needs the maintainer

- **Make `validate`, `shrank`, and `reader` required checks**, with `serial comma`, and require a branch to be up to date with `main` before it merges. Both are repository settings under the rules for `main`.
- **Approving a loosening.** When `shrank` fails, its report names a label: `loosening approved` and a fingerprint. Adding that label to the pull request is the approval. Nobody else adds it. GitHub lets anyone with triage access add a label, so this is a rule the check can’t enforce.
- **Allowing `pull_request_target`.** Approved on 2026-12-24 and asked for, and not set yet. With it, `shrank` takes its workflow from `main`, and a pull request can’t edit the check that judges it. Once it is set, put the workflow that uses it back from commit 71b2c41, in a pull request of its own whose first run is watched. Until then, a pull request that edits `.github/workflows/shrank.yml` is caught only by review.
- **Three approval labels were added on 2026-12-26,** for more names of the flour blend (pull request 88), onion rings (90), and mashed potatoes (91). Each was checked against its pull request’s `shrank` report before the merge, and each kept the same fingerprint after its conflict with the others was settled. What came with the approvals is under “Answers from the maintainer” below.
- **Checkpoint 05’s four questions** are answered (“Answers from the maintainer” below).
- **A request to the app,** approved on 2026-12-26: read a hyphen as a space before “covered,” “coated,” “dipped,” “filled,” “stuffed,” “crusted,” “glazed,” and “topped,” so that “cheese-stuffed olives” reads as “cheese stuffed olives” does. A word that ends in “-free” stays whole. Entries can’t reach every coating or filling, and a change to the app can’t reach the versions already in use, so both are needed. Done for the app’s version 1.0, with “&” read as “and”, and version 2 of the reader program has both. The tools here read lines the same way.
- **A second approval before the Phase 1 gate.** Sesame oil and walnut oil fail the parent test and still sit under oil. Moving them changes the approved table, so it comes as a pull request of its own, with plain oil saying that it may hold sesame and tree nuts, and it needs the approval label again.
- **Two names counsel listed** (“Open questions” below).
- **Who may change `.github/` and `tools/`.** A pull request that changes them changes its own `validate` and `reader`. Today a reviewer reads such a change line by line. A stricter setting is the maintainer’s to choose.

## Answers from the maintainer

On 2026-12-24 the maintainer accepted both checkpoint reports and every recommendation in them, with two additions. Each change the answers call for went in as its own pull request that names the checkpoint, and each line below says which one, or what is still to come.

**Checkpoint 01**

1. **Merging.** The go-ahead to merge didn’t cover rule changes, which waited for the maintainer. Later on 2026-12-24 the maintainer asked that pull requests be merged for him, rule changes included.
2. **Foods with unknown contents.** The app will report them as unchecked. **Addition:** the build keeps such an entry’s names and marks the entry as unknown, instead of leaving it out, so that “chili oil” never reads as chile and oil. The new field is approved. The app has to know the mark before a build ships it, and that half is the app’s work for its version 1.1. Until both halves exist, the build goes on leaving the entry out, and the `unknown-misread` rule stays as strict as it is. The roadmap says so since pull request 29. The mark itself is still to come.
3. **Survey size.** Ten or more labels from 3 or 4 makers are a thin survey. It can add a warning and never clears a food. Merged as pull request 30.
4. **Made foods.** Every made food needs a standard or a survey, even one whose name says what is in it. Peanut butter has a federal standard. An entry with neither, as drippings may prove to be, stays `unknown` under answer 2 and isn’t made `whole`. Merged as pull request 31. A food that is one ingredient ground or pressed, and that sits under a group with a `contains`, such as almond flour, is a made food to the checker, so it needs a label survey where no standard defines it.
5. **Ruling an item out.** No new claim. A full survey does it. In the roadmap since pull request 29.
6. **Swap notes** may name the ingredient they replace and a broader word for what they use. In the roadmap since pull request 29.
7. **Accepted as built:** the index file, the evidence shapes, the source hosts, unsourced `whole` listings, the GitHub links, and the allergen table’s own version. In the roadmap since pull request 29.
8. **Weight forms.** Wait for Phase 2’s first checkpoint.

**Checkpoint 02**

1. **The two readers.** The tools don’t have to read every line as the app does. They agree on every name, each line that differs has a written reason, and `shrank` compares the app’s recorded readings. Merged as pull requests 26 and 27.
2. **“In full”** means all but preparation words. No line may be misread, or read as nothing, unless the maintainer has listed it as the app’s to fix, and “half & half” is the first. **Addition:** amounts, units, and package sizes don’t count against a hidden line, since the app takes amounts and units off before it reads the ingredient. Score those lines with all three removed. The roadmap says so since pull request 32. The tools don’t remove amounts, units, and package sizes from a hidden line yet, and that is to come before the Phase 3 gate.
3. **Alcohol.** Add the group `alcohol` under `drink`, as a second parent of `wine`, `beer`, and `spirit`, in version 3. The roadmap records the group since pull request 33, and the entry comes with version 3.
4. **Apostrophes.** Add the spaced alias only where the line would go unread or lose its food, as with za’atar. Merged as pull request 33.
5. **A moved entry.** No source is needed when the old parent loses a warning whose only cause was the moved entry, and that entry keeps the allergen itself. The approval and the reason are still needed. Merged as pull request 33.
6. **The label** is needed for a lost allergen, a lost `contains`, and a test line that is removed or expects less. A reading narrowed inside one parent with neither lost, and a `reads` or `also` that changes as the approved Phase 1 table says, go to the reviewer’s list. Merged as pull request 35 for a narrowed reading. A test line that changes as the Phase 1 table says comes with that table, and needs the label until then.
7. **“Plain bagels”** expects what plain bread does, as possible, in its own pull request. Merged as pull request 34.
8. **Settings.** Allow `pull_request_target`, and make the checks required. Both are asked for.

**Checkpoint 03**

On 2026-12-24 the maintainer accepted all five recommendations of the report, in the words “Use all five”.

1. **Foods with no basis.** The 87 seed entries with no standard and no usable survey stay in the build, marked `unknown`, with their warnings. The first release waits until the app reads the mark. Merged as pull request 47: the build keeps such an entry, its `basis` is the mark, and `tools/build.py --release` refuses one until it is told that the app reads the mark.
2. **Small surveys.** In a full survey of fewer than 20 labels, any allergen a label declares stays a `mayContain`. Merged as pull request 43.
3. **Wine and spirits.** 27 CFR parts 4 and 5 count as standards. Wine keeps a `mayContain` for egg, milk, and fish, and beer stays `unknown`. Merged as pull request 44, which also has the checker refuse a wine that lacks one of the three.
4. **Plain parts.** A part that is only cut, separated, or dried, such as egg yolk, may be `whole` and say the one `whole` food it contains. Ground, pressed, and rendered foods still need a standard or a survey. Merged as pull request 45.
5. **Who decides.** The maintainer decides loosenings, the “Stop and ask” list, and every question a report asks. Anything else is merged once its checks pass and a separate reviewer agrees. Merged as pull request 46.

The report’s changes that needed no answer are all merged: the four rules of work (pull request 40), the style guide’s stale passages (41), version 3 (39), the lessons (42), the roadmap’s order and sizes for Phase 1 (50), the check that a `defined` entry cites its standard by section (51), and the change report reading the Phase 1 table (52). A separate reviewer attacked 51 and 52 before they were merged. Since 52, the table itself is under the approval label.

**The Phase 1 table**

On 2026-12-24 the maintainer asked for a second assessment of the table before deciding. It read every name and every test line with the app’s reader, before and after all 56 moves, found the same single allergen warning lost, and recommended approving the table as it stood, with three conditions. The maintainer had the conditions added to the table’s README that day, in the words “Add them”, and no row changed.

On 2026-12-25 the maintainer approved the table, in the words “All recommendations approved”. That covers the 56 moves, plain flour’s lost tree-nut warning, `alcohol` as the first parent of rice wine, mirin, and sake, and the three conditions. It doesn’t cover moving sesame oil or walnut oil. The approval label was put on pull request 49 that day at the maintainer’s direction and not by his own hand, which he chose for this one label. The rule that nobody else adds it stands for every later approval. The table was merged as pull request 49 once `shrank` passed.

**Checkpoint 04**

On 2026-12-25 the maintainer accepted all four of the report’s recommendations, in the words “Use all four”. Each change the answers call for went in as its own pull request that names the checkpoint, after a separate reviewer attacked the ones that change a check.

1. **A falling score.** A correct test line that can no longer be checked is no fall, when the only cause is that its entry is now `unknown` and no line lost a warning. This file lists each such line. Merged as pull request 61.
2. **A plain part.** It may name its food on the word of a federal agency’s page when its own name doesn’t, and a plant part may be smoked, with nothing added. Merged as pull request 65: the page must be an agency’s own, and no page of the regulations or the Federal Register counts. Chipotle followed in pull request 68.
3. **A puree** of one food, with nothing added, is a plain form of it when a full survey’s labels list that food alone, as the labels for canned pumpkin do. Merged as pull request 62.
4. **A test line’s `reads`** may change, without the approval label, to a new entry that certainly contains the old one. It goes on the reviewer’s list, and only when the line expects no less of any allergen. Merged as pull request 66: the new entry is one added since the seed, with an established basis.

The report’s other changes are merged too: the fix for plain horseradish (56), soy for chocolate, buns, and turkey bacon (58), four rules of work (60), a worked example (63), the lessons (64), and the check that each survey term, read as a line, warns of what the survey shows (67).

The answers don’t cover the two names counsel listed, “broccolini” and “Vidalia onion”, which are still open.

**Checkpoint 05**

On 2026-12-26 the maintainer accepted all four of the report’s recommendations, in the words “Use all four”. Each change the answers call for goes in as its own pull request that names the checkpoint.

1. **What counts as hiding.** A line hides an allergen when the app reads it as an entry, in full or with a word left over, and it gives no warning of an allergen that labels for the food it names show. A food that cooks buy as an ingredient under the entry’s name, such as fried onions, is fixed at once. A dish or a snack that only shares the word, such as “sugar cookies” and “spinach dip,” is listed for Phase 3 (“Open questions” below) and holds up no batch. The roadmap’s rule, with rule Q, is pull request 84.
2. **Hyphens.** The app may be asked to read a hyphen as a space before “covered,” “coated,” “dipped,” “filled,” “stuffed,” “crusted,” “glazed,” and “topped.” A word that ends in “-free” stays whole. The request is the app’s to take up (“Needs the maintainer” above), and until the app does, common foods get entries with the hyphened spelling, as coated raisins did.
3. **Plain flour** keeps its possible wheat warning for now, since “oat flour,” “corn flour,” and “cassava flour” would otherwise hold wheat for certain. The names the federal standard gives, such as “white flour” and “wheat flour,” will read as all-purpose flour, which holds wheat, once almond flour has moved and the standard has been opened. The question comes back in Phase 3, when the other flours have entries.
4. **Four names leave their entries,** in one pull request with the label: “broccolini” and “craisin” go to the trade-name list once a label record is checked for each, Vidalia onion gets its own entry under yellow onion, and “unsweetened coconut” comes out.

The third and fourth are changes to the catalogue, and they wait, as all such work does, until the last fix for a hidden allergen (pull request 77) is merged.

**The flour blends, and fried onions with stuffed olives**

On 2026-12-26 the maintainer approved pull requests 77 and 72 as they stand, and each has its approval label. The labels hold in either order of merging. The two add entries at the same place in one file, so the second to merge needs its conflict settled and its score recorded again. If its report then names another label, the change is a new one and waits for the maintainer.

One condition comes with it, before almond flour moves. “Grain-free baking flour” and “gluten-free 1-to-1 flour” still read as plain flour with pull request 72 in, so they would lose the possible tree-nut warning when almond flour leaves. Add those names to the blend’s entry first, and check “flour blend” and “cup for cup flour,” which read as plain flour too.

**More names for the blend, onion rings, and mashed potatoes**

On 2026-12-26 the maintainer approved pull requests 88, 90, and 91 as they stand, and each has its approval label. The labels hold in any order of merging. The three touch the same files, so each later one needs its conflict settled and its score recorded again. If its report then names another label, the change is a new one and waits for the maintainer.

- **Before almond flour moves,** “GF flour,” “low-carb flour,” and “gluten-free pizza flour” need to read as the blend too. They still read as plain flour with pull request 88 in, so they would lose the possible tree-nut warning. They come in a pull request of their own, after 88. “1:1 flour” alone is accepted as a line that can’t be caught.
- **“Cup for cup” and “measure for measure” stay as names for now.** Counsel is asked about them before the first release. If either is a trade name, it moves to the trade-name list, so that its lines are still read.
- **“2 potatoes, mashed”** gains a false warning that the app can end by taking “mashed” after a comma as preparation, as it takes “chopped.” That is planned for the app’s version 1.1, and nothing here waits for it.

### What the app’s code says

Checked on 2026-12-24 against the app’s code, and tried with its reader program. Two sentences in the pull request for the Phase 0 gate needed it, and that pull request, 26, was corrected before it was merged.

- **The stand-in words** are fifteen: “vegan”, “vegetarian”, “veggie”, “dairy-free”, “non-dairy”, “nondairy”, “plant-based”, “meatless”, “meat-free”, “egg-free”, “eggless”, “nut-free”, “imitation”, “faux”, and “mock”. “Veggie” is the one that hadn’t been seen: “veggie sausage” reads as nothing and leaves “veggie”. The word counts anywhere in its own part of the line, not only before the food.
- **“Parts turned round”** isn’t what the app does. It takes the last word of the last food it found in the line and tries it after the words of each other part. When that makes a name the tree knows, the part reads as that name. So “butter plus unsalted” reads as butter and unsalted butter, and “green onions, white and green parts” gives “white onion”. A part that already holds two foods, or that ends with that word, is left alone.
- **What splits a line into parts:** a comma, a semicolon, parentheses, square brackets, “+”, “and”, “plus”, and “with”. An ampersand is the word “and” since 2026-12-26. A slash and “or” start another choice.
- **Marks:** the ones that end a name are right as `docs/STYLE.md` lists them. A straight apostrophe and a hyphen stay inside a word, and a curly apostrophe is a space. Since 2026-12-26 a hyphen before one of eight coating words, such as “stuffed”, is a space too.
- **Taking the amount off a hidden line:** the pinned reader program already does it. Give it a recipe line whose `text` is the whole line. When the fields don’t match the text, its `LINE_FIELDS` finding ends with the item the app reads: “2 (14.5 ounce) cans diced tomatoes, drained” gives “cans diced tomatoes”. The package word stays, so the score has to forgive it.
- **The app’s to fix:** “one or two eggs”, which holds egg only as possible. “Half & half”, which read as nothing, is fixed for the app’s version 1.0.

## Answers from counsel

The license, the contribution terms, and the wording about allergens came on 2026-12-24. They are in `LICENSE`, `LICENSE-CODE`, `TRADEMARKS.md`, `CONTRIBUTING.md`, `README.md`, `catalogue/README.md`, and the issue and pull request templates. Still to do, all of it before the first release:

- **The `dco` check.** It runs on every pull request. It has to become a required check before the first pull request from an outside contributor.
- **Three more trade names in the seed:** “broccolini”, “craisin”, and “sunbutter”. Their ordinary names are baby broccoli, sweetened dried cranberry, and sunflower seed butter. They join `BRANDS` in `tools/rules.py` and leave the entries as the other six do.
- **Trade names are recognized and never shown.** `tools/build.py` adds them as ordinary aliases. It has to mark them in the built file, so that an app or a page can leave them out of any list of names.
- **When a word becomes an ordinary alias:** only after the maintainer confirms that a dictionary or a federal standard uses it as the food’s plain name and that nobody holds a live registration for it on that food.
- **The trade-name list stays neutral:** the name, the kind of food, and why cooks write it.
- **Protected place names,** such as Champagne, Roquefort, Parma ham, Parmigiano-Reggiano, Cognac, and Vidalia, may stay as recognized names but are never shown as other words for the general food. Better, each gets its own entry in Phase 1 where the parent test allows it.
- **US government pages** means the words and data of federal agencies themselves, not pages of states, universities, or contractors.
- **A barred source** may be read one ingredient at a time to understand it, and never worked through entry by entry.
- **Codex standards:** take the fact and cite the standard’s number. Copy no wording and no table.
- **A label survey can’t clear an alcoholic drink,** because federal rules don’t require allergens on those labels.
- **Records in `evidence/`** hold no label text and no brand name, as the schemas already require.
- **Every release** carries `LICENSE`, or a line that names CC0 1.0.
- **If the data changes** on mollusks, barley or rye, coconut, chestnut, or soybean oil, the README’s allergen section changes with it.

## Gates

| Phase | Gate passed | Evidence |
| --- | --- | --- |
| 0. Foundation | Yes | 2026-12-24, on `main` at commit e96b76e: see “The gate” above. The checkpoint held at the gate comes before Phase 1. |
| 1. Review the seed | No | |
| 2. Weights | No | |
| 3. New ingredients | No | |
| 4. Substitutions | No | |
| 5. First release | No | |

## Checkpoints

| No. | Held | Report | Merged |
| --- | --- | --- | --- |
| 01 | 2026-12-23 | [Phase 0, after step 1](docs/checkpoints/01-phase-0-step-1.md) | Yes |
| 02 | 2026-12-24 | [Phase 0, after step 4](docs/checkpoints/02-phase-0-step-4.md) | Yes |
| 03 | 2026-12-24 | [Phase 0, at the gate](docs/checkpoints/03-phase-0-gate.md) | Yes |
| 04 | 2026-12-25 | [Phase 1, after the vegetables](docs/checkpoints/04-phase-1-batch-1.md) | Yes |
| 05 | 2026-12-26 | [Phase 1, after flours and sweeteners](docs/checkpoints/05-phase-1-flours-and-sweeteners.md) | Yes |

Checkpoint 04 was held at once after the first batch of Phase 1, because the roadmap’s rule on a falling score can be read two ways. Its first proposed change, the fix for plain horseradish, is merged as pull request 56. The next is due after flours and sweeteners, the third batch.

Checkpoint 05 was held on schedule after the third batch. It also found that an event after the second batch had called for one at once and was missed: that batch’s reviewer found “yogurt-covered raisins” warning of nothing, and the finding was recorded as an open question while the third batch went ahead. From here on, a line that warns of nothing where labels show an allergen stops the work for its fix, whoever finds it.

## Seed entries reviewed

An entry is reviewed once the parent test is applied, its `basis` is set, and its names, contents, allergens, and aisle are checked, by a writer and then by a reviewer who didn’t write the change.

| Batch | Seed entries | Reviewed | Time | Cost |
| --- | --- | --- | --- | --- |
| 4. Sausages, salami, and meatballs: 21 of the ingredients in `meat/meat.json` | 21 of 21 | 2026-12-26 | About an hour to survey and write, before review | Not measured in dollars: one writing session and one review session |
| 3. Flours and sweeteners: the ingredients in `pantry/flours-sweeteners.json`, but for almond flour’s move | 25 of 26 | 2026-12-25 | About an hour and a half to write, review, and correct | Not measured in dollars: one writing session and one review session |
| 2. Fruit and herbs: the ingredients in `produce/fruit.json` and `produce/herbs.json` | 49 of 49 | 2026-12-25 | Under an hour to write, review, and correct | Not measured in dollars: one writing session and one review session |
| 1. Vegetables: the ingredients in `produce/vegetables.json` | 72 of 72 | 2026-12-25 | About two hours to write, review, and correct, and chipotle afterwards | Not measured in dollars: one writing session and two review sessions, and chipotle within the review of checkpoint 04’s changes |

What batch 4 found:

- All 21 are made foods. 18 are `surveyed`, each with its record in `evidence/`: 16 full surveys and 2 thin ones (beef salami, 8 labels from 6 makers; mortadella, 8 from 7). Three are `unknown` (“Entries left `unknown`” below).
- **Nothing to declare,** by a full survey: pork sausage (109 labels from 52 makers), Italian sausage (121 from 50), bratwurst (53 from 24), and pepperoni (65 from 33).
- **Possible warnings the seed lacked,** each from its survey: plain sausage may hold milk and soy (193 labels from 101 makers, with milk on 16 and soy on 19), listed for the entry alone, since each kind has its own survey; bologna may hold soy (5 of 44); chicken sausage may hold milk (7 of 50); beef salami may hold soy (3 of 8); chorizo may hold soy (10 of 59, from 4 makers); andouille may hold milk (2 of 28, from 2 makers); kielbasa may hold soy (11 of 59, from 3 makers); mortadella may hold milk and tree nuts (2 and 1 of 8; many labels are named for their pistachios); turkey sausage may hold milk and soy (4 and 7 of 30); and turkey pepperoni may hold milk (1 of 10 as the survey first read it; see the next point).
- **Warnings added on belief are now backed by a survey on file:** meatballs may hold wheat, soy, milk, and egg (93, 93, 77, and 38 of 106 labels); hot dogs may hold milk (9 of 82); beef hot dogs may hold soy (13 of 97); and salami may hold milk (41 of 208).
- **The label tool read “not from milk” as milk.** Cured meats list “lactic acid starter culture (not from milk),” and `tools/labels.py` took the last word for a declaration. It was found on 2026-12-26 while beef sticks were surveyed, and it is fixed with tests: the tool drops the words that say what an ingredient isn’t made from, such as “not from milk,” “not derived from dairy,” “not from wheat,” and “non-soy.” The fix changes how 514 of the labels in the data are read (493 lose milk, 16 wheat, 4 peanuts, and 1 soy), and each is such a wording. Three surveys on file change: salami’s milk is on 41 of 208 labels and not 48, which is still a possible warning; beef hot dog’s milk is on 1 of 97 and not 2, and was never listed; and turkey pepperoni’s one milk label was such a wording, so its survey has nothing to declare. Turkey pepperoni keeps the possible milk warning on belief, since taking it off loosens an allergen (“`mayContain` items added on belief” below). The fault only ever added a warning. The roadmap calls for a checkpoint at once when a tool gives a wrong answer its tests didn’t catch, and one is held.
- **Bratwurst keeps its possible milk warning on belief.** The earlier survey had milk on 2 of 35 labels. With wider terms it is 2 of 53, from 2 makers, which is under the survey’s threshold. Taking the warning off would loosen an allergen, so it stays until the maintainer says otherwise.
- **A survey term lets its own words through.** The first survey of pepperoni had the term “pizza pepperoni,” so it counted pepperoni pizzas and said that pepperoni may hold wheat and milk. Reading the samples caught it, and the survey on file is without that term.
- **The review found kielbasa’s soy.** The first survey had soy on 8 of 51 labels, all from one maker, so it listed nothing. Its terms missed ring kielbasa and the sliced and pre-cooked kinds, and with them soy is on 11 of 59 labels from 3 makers. A survey that turns on one maker’s labels is a reason to widen the terms before the result is believed.
- **Two moves from the approved table are made:** beef salami and turkey pepperoni sit under the group for meat and contain their meat, which their names give. Three wait for a source (“Table moves that wait for a source” below).
- **Names:** salami gains “salame,” “genoa salame,” and “hard salame,” which read as nothing, and bratwurst gains “brat,” since “brats” read as nothing and gave no warning. Five survey terms read as two entries and warn of less than their survey shows: “beef frankfurters,” “beef wieners,” “chicken breakfast sausage,” “turkey breakfast sausage,” and “turkey polska kielbasa.” Each is listed in `tests/survey-terms.json` with its reason: as a name of its entry the line would stop holding the other entry, which needs the approval label, so the names come in a pull request of their own.
- **The parents warn of less than their kinds,** and the checker says so more often now: a line that names only chicken, turkey, pork, or pork sausage gives no warning, and a sausage under it may hold milk or soy. Plain meat can’t carry a sausage’s warning. For the next checkpoint: whether the sausages keep their meat as a parent.
- **Made foods named after these entries,** read as the roadmap’s rule asks. “Beef stick” reads in full as beef and warns of nothing, and 4 of 39 labels, from 2 makers, declare soy, so it gets an entry in a pull request of its own, which needs the label. “Turkey hot dogs” reads as turkey and hot dog, and 1 of 18 labels declares soy; it comes with the names above. So does “all-beef franks,” which reads as hot dog and misses the possible soy of beef hot dogs. For the Phase 3 list, each reading as an entry with a word left over: “corn dogs,” which reads as corn (28 labels from 11 makers, with wheat on all 28, egg on 27, milk on 26, and soy on 23), “sausage gravy” (milk on all 11 labels), “sausage rolls,” “pepperoni rolls,” and “pepperoni pizza.” Foods the seed lacks, with what their labels show: liverwurst (milk on 4 of 12), hot links (milk on 5 of 9), cocktail sausages (10 labels from 4 makers, with milk and wheat on 2 each from one maker), Chinese sausage (2 labels, both with wheat and soy), summer sausage, Vienna sausage, and boudin, with nothing to declare.
- No warning is lost. The score is 709 of 1,236: four more lines can’t be checked, since their entries are `unknown`, and the line for mortadella is right now.

What batch 3 found:

- **Every flour and sweetener is a made food,** so each needs a survey or a standard. 22 are `surveyed`, and 30 surveys are now on file.
- **The wheat flours hold wheat by their labels:** all-purpose (95 of 98 labels), bread (20 of 20), cake (12 of 12), self-rising (13 of 13), and semolina (14 of 14). That backs their listing in the wheat class, which had no source. Whole wheat flour’s survey is thin, 7 labels from 5 makers, all with wheat: the plain term “whole wheat flour” also counts tortillas, which the survey tool takes for the flour, and three of those declare soy.
- **Plain flour** is `surveyed` across everything sold as flour: 195 of 271 labels declare wheat, so it may hold wheat, as the seed has it.
- **The sugars and syrups** declare nothing: sugar, granulated, brown, powdered, turbinado, and coconut sugar, honey, maple syrup, corn syrup, molasses, and agave, each on a full survey.
- **Seven flours moved under the group for baking, and powdered sugar under the group for sweeteners,** as the table says. Coconut flour, rice flour, and chickpea flour now contain their food, and powdered sugar contains sugar.
- **Four entries are `unknown`:** rye flour, buckwheat flour, chickpea flour, and golden syrup (“Entries left `unknown`” below).
- **Almond flour is `surveyed`** (30 of 30 labels declare tree nuts) and still sits under flour. Condition 1 keeps it there until the entry for flour blends is on `main`.
- **The new check on survey terms found three names the catalogue lacks:** “self rising flour” without the hyphen, “graham flour,” and “whole wheat graham flour” each read as plain flour, which only may hold wheat. They are listed in `tests/survey-terms.json` with the reason they wait: as names of their entries today, each line would lose plain flour’s possible tree-nut warning. They join once almond flour has moved.
- No warning is lost, and no test line’s text or expectations change. Five test lines can’t be checked now, because their entries are `unknown`. Every change the report lists follows the approved table or narrows a reading inside one parent.
- **Rye flour may hold wheat,** added on belief by the reviewer’s finding (“`mayContain` items added on belief” below).

What batch 2 found:

- 46 entries are `whole` with nothing else to say: the fresh fruit, the 13 fresh herbs, raisins, prunes, dates, olives, and coconut. Labels were counted for the dried ones: 129 of 153 raisin labels, 78 of 89 prune labels, and 114 of 119 date labels list the fruit alone or with a preservative, and none of the surveys shows one of the nine allergens on two makers’ labels.
- Dried apricot is `whole` too, a plain part that contains apricot: 42 of 54 labels list the fruit alone or with a preservative, and none declares an allergen.
- **Dried cranberries and dried cherries are made foods.** 101 of 104 dried cranberry labels and 22 of 26 dried cherry labels are sweetened. Each is `surveyed` and contains its fruit, and each survey is full with nothing to declare (104 labels from 49 makers, and 26 from 23).
- **Sweetened coconut is a new entry.** It was a name of coconut, and it has a recipe. It is `surveyed` and contains coconut: 26 labels from 15 makers, nothing to declare. Its longer names, such as “sweetened shredded coconut,” stayed out: each takes the word “coconut” from a longer name, and the change report listed 100 lines that would then read as sweetened coconut and milk, cream, or flour. Such a line still reads as coconut.
- **Olives are `whole`, as the style guide’s first example has them,** though they come brined: of 360 labels from 112 makers, nearly all list brine, salt, or oil beside the olives, and none of the nine allergens is on two makers’ labels (fish is on one). The reviewer asked for that count. Whether a brined or cured plant food is a plain form or a made food is for the next checkpoint. Checkpoint 05 took it up: a brined or cured plant food is a made food (rule R), so olive is `surveyed` since 2026-12-26, on those 360 labels, with nothing to declare, and the style guide’s example follows.
- No table row touches this batch, no warning is lost, and no test line changes. The score stays at 681.
- **Found by the reviewer, and on `main` before this batch:** “yogurt-covered raisins” and “chocolate-covered raisins,” written with the hyphen, read as raisin with a word left over and warn of nothing. Without the hyphen they warn of milk. Labels for yogurt-covered raisins (20 from 19 makers, by the reviewer’s count) show milk and soy. The catalogue has no entry for either food. They are listed under “Open questions” for the next checkpoint, with every other “-covered” food.
- Left for later: “dried tart cherries” reads as cherry with a word left over, and peach still answers to “nectarine.” Neither affects an allergen.

What batch 1 found:

- 68 entries are `whole` with nothing else to say. Dried chiles are `whole` too, a plain part that contains chile, under the group for peppers as the table says: the labels counted for them list chiles and nothing else.
- Sun-dried tomato and roasted red pepper are `surveyed`: 27 labels from 23 makers and 59 labels from 40 makers, each a full survey with nothing to declare. Both moved as the table says.
- **A made food sat in an alias of a whole one.** “Prepared horseradish” was a name of horseradish. It is now an entry of its own, which contains horseradish and may contain egg: 34 labels from 22 makers, 4 of which declare egg. One of the 34 is a sauce by its name, which the tool’s terms can’t set aside, and it declares no egg, so the result is the same without it. “Jarred” and “bottled” horseradish read as it too.
- **Horseradish sauce is a new entry,** found by the reviewer: the line read as the whole root and warned of nothing. It may contain egg and milk: 18 labels from 15 makers, 16 of which declare egg and 1 milk.
- One test line was corrected: “prepared horseradish” now expects that it may hold egg, which is what its survey shows.
- **Plain horseradish hid egg, and checkpoint 04 found it.** A line that names horseradish with other words, such as “extra hot horseradish,” read as the whole root and warned of nothing, though that is how jars are named, and three of the four labels that declare egg are named so. The batch had left it as an open question. Fixed in its own pull request: `horseradish` is now listed in egg’s `exactMayNodes`, so a line that names it and nothing more exact warns that it may hold egg. A line for the fresh root warns too, which is the cost. Three test lines hold it.
- **Chipotle is a plain part of chile.** It is `whole`, sits under the group for peppers as the table says, and contains chile. Its name doesn’t name the chile, so it cites a page of the Agricultural Marketing Service, a recommendation of the National Organic Standards Board, which says that jalapeño peppers are smoked to produce the chipotle chile. The maintainer allowed this on 2026-12-25 (checkpoint 04, answer 2).
- **Chipotle in adobo is a new entry.** It was a name of chipotle. The can is a made food, `surveyed`: 10 labels from 7 makers, a full survey with nothing to declare. The tenth label is named “diced chipotle peppers”, and its list is the same kind of can. Three labels list soybean oil, which the survey tool doesn’t count as soy for any entry. “Chipotle sauce” still reads as plain chipotle and may be worth an entry in Phase 3: one cooking sauce’s label lists soy sauce with wheat.
- One spelling warning stays: “bird’s eye chile” has no spaced alias. The line reads as chile without it, and the alias would narrow other lines. “Cream-style horseradish” has none either, because the spaced name would take the word “cream” from the line, and with it the certain milk warning.

## Table moves that wait for a source

Three wait: salami, mortadella, and pepperoni move under the group for meat with `contains: ["pork"]`, and that needs a source. The cooked-sausage standard read for this batch (9 CFR 319.180, as a training handout of the inspection service quotes it) names no kind of meat, and the service’s policy book, which defines these sausages, couldn’t be opened. Until a source is opened each stays under pork, where its lines still hold pork. Chipotle moved once the maintainer answered checkpoint 04’s second question.

**Almond flour waits for condition 1.** It moves under the group for baking once the entry for flour blends and its test lines are on `main`, and that entry waits for the maintainer’s label.

## Entries left `unknown`

Seven: four from the third batch and three from the fourth. The app reports a line that names one as a line it couldn’t check.

| Entry | Why | Test lines that can’t be checked now |
| --- | --- | --- |
| `rye-flour` | 5 labels from 4 makers, a thin survey that declares nothing, and a thin survey can’t clear a food | “rye flour” |
| `buckwheat-flour` | 5 labels from 4 makers, the same | “buckwheat flour” |
| `chickpea-flour` | 7 labels from 5 makers, the same. It contains chickpea | “chickpea flour” |
| `golden-syrup` | 1 label | “golden syrup” and “Lyle’s golden syrup” |
| `nduja` | No label | “’nduja” |
| `linguica` | 2 labels | “linguiça” |
| `merguez` | 1 label | “merguez” and “merguez sausages” |

Each keeps every warning it had, which was none, and rye flour gains a possible wheat warning. Each can be established by a newer label download, or by labels read another way that the maintainer allows.

## `mayContain` items added on belief

Each stays until its entry’s batch files a survey or a standard, and only a source removes it.

- **Milk for turkey pepperoni,** listed in the fourth batch from a survey whose one milk label read “lactic acid starter culture (not from milk).” The survey filed with the fixed tool has 10 labels from 8 makers and nothing to declare. Taking the warning off is the maintainer’s to decide.
- **Soy for chocolate, bun, and turkey bacon,** listed in the soy class’s `mayNodes` on 2026-12-25, ahead of their batches. Checkpoint 04’s audit found that the seed gave none of them a soy warning. Surveys run for this, and not yet on file: chocolate, 181 of 255 labels declare soy; buns, 183 of 289 (the terms were bun, buns, hamburger bun, hamburger buns, hot dog bun, hot dog buns, burger buns, and slider buns); turkey bacon, 2 of 14, both from one maker. The kinds of chocolate under it warn too.
- **Wheat for rye flour,** listed in the wheat class’s `mayNodes` on 2026-12-25. Rye flour’s survey is thin and declares nothing. The reviewer found a label for light rye flour, older than the surveys’ cutoff, that lists wheat gluten. The belief behind the listing is that rye is often milled beside wheat. The entry is `unknown`, so the warning needs no source, and only a full survey removes it.
- **Milk for bratwurst,** kept on belief after its batch (“What batch 4 found” above). The next bullet’s listings for meatballs, hot dogs, beef hot dogs, and salami are backed by surveys on file since the fourth batch, and imitation crab’s waits for seafood.
- **Warnings for six entries ahead of their batches,** listed as `mayNodes` on 2026-12-26 by checkpoint 05’s third change. Surveys run for the checkpoint and run again for the change, and not yet on file: meatballs, 77 labels from 37 makers, with wheat on 67 and soy on 71; hot dogs, 68 from 43, with milk on 8 from 6 makers; beef hot dogs, 73 labels, with soy on 12 from 5 makers; bratwurst, 35 from 19, with milk on 2 from 2 makers; salami, 58 from 32, with milk on 6 from 4 makers; and imitation crab, a thin survey of 4 labels from 3 makers, with egg on 4, soy on 2, and wheat on 1. So meatballs may hold wheat and soy; hot dogs, bratwurst, and salami may hold milk; beef hot dogs may hold soy too; and imitation crab may hold wheat, egg, and soy.
- **Wheat for chickpea flour,** listed the same day. One label from 2017 (record 475613) lists enriched wheat flour beside chickpea and pea flour. The entry is `unknown`. Its test line says it should not warn of wheat and is left as it was, since the line can’t be checked while the entry is `unknown`; the entry’s survey settles which is right.
- **Wheat for a line that names soy alone,** listed for `soybean` in the wheat class’s `exactMayNodes` on 2026-12-26, when “soy” became a name of soybean. Cooks write “soy” alone for soy sauce, which holds wheat, so a line such as “2 tablespoons soy” may hold wheat, as plain horseradish may hold egg. The cost is that “dried soybeans” and “soybean oil” may hold wheat too, until soybean’s own review. Foods under soybean, such as tofu and edamame, don’t change.
- **Egg and soy for jalapeño poppers,** listed as `mayNodes` on 2026-12-26 with the entry. Its survey counts 22 labels from 17 makers, with egg on 1 and soy on 1, which is under the survey’s threshold. Both are on labels for the breaded kind, so the warnings stay until a survey of that kind alone or a later survey says otherwise.
- **Not added: tree nuts for chocolate,** which checkpoint 04 also proposed. 22 of those 255 labels declare tree nuts, and the ones read were chocolate with nuts in it, which the terms drew in. The chocolate batch settles it with terms for plain chocolate.

## Open questions

Checkpoint 04’s four questions are answered (“Answers from the maintainer” above). Two things are still the maintainer’s:

- **“Broccolini”** is still a name of broccoli, and counsel’s notes list it as a trade name.
- **“Vidalia onion”** is still a name of yellow onion, and counsel’s notes list it as a protected name.
- **Plain flour and the federal standard.** The standard of identity for flour defines it as wheat flour, and the catalogue says that plain “flour” only may hold wheat, because cooks write “flour” after other words: “oat flour,” “cassava flour.” The next checkpoint takes up whether plain flour should hold wheat for certain. Checkpoint 05’s third question puts it to the maintainer, with the recommendation to leave it for now.
- **The survey tool takes “tortillas” for a plain word,** so the term “whole wheat flour” counts whole wheat tortillas. Checkpoint 05 found that the tool’s list lacks plurals and that 84 of plain flour’s 271 labels are tortillas, with the same result without them. Its fourth change adds the plurals.
- **Foods named “-covered,” “-stuffed,” and the like.** Written with a hyphen, such a line reads as the plain food and warns of nothing, because the app keeps a hyphenated word whole. Checkpoint 05 took it up: coated raisins have entries since pull request 74, and cheese-stuffed olives wait in pull request 77. The rest is its first two questions. Lines the reviewer of those fixes found that still warn of nothing, for Phase 3 or the app: “yogurt-dipped” and “chocolate-dipped” fruit, “almond-stuffed olives,” “parmesan-stuffed olives,” and “chocolate-covered strawberries.” Plain “onion rings” was on this list and has an entry now (pull request 90). Dishes and snacks that only share a word with an entry, and warn of less than their labels show, are listed here for Phase 3, as the maintainer’s first answer to checkpoint 05 says: “spinach dip” (milk on 30 of 31 labels), “beet hummus,” and “sugar cookies.” “Fish sticks” isn’t one of them: the line reads in full as plain fish, so it is fixed at once, in pull request 86.
- **Made foods named after an entry that was already reviewed.** The roadmap’s rule on reading lines for the made foods named after a `whole` entry came after the first three batches, so it was applied to them on 2026-12-26: the label data was searched for fried, breaded, stuffed, covered, creamed, pickled, and chip forms of each reviewed entry, and a typical line for each was read with the app’s reader. Four ingredient-like foods read as the plain vegetable and warned of nothing, and each has its own entry now, with a survey: creamed spinach (12 labels from 9 makers, milk on all 12), jalapeño poppers and stuffed jalapeños (22 from 17, with milk on all 22; wheat is on 13, the breaded kind, so it is possible and not certain), sweet potato fries (10 from 8, wheat on 1), and kale chips (a thin survey, 5 from 4, with sesame on 3). “Blue-cheese-stuffed olives,” with two hyphens, is a name of cheese-stuffed olive (17 labels from 14 makers, milk on all). Onion rings are fixed the same way (pull request 90): 26 labels from 23 makers, with wheat on 24, milk on 20, soy on 5, and egg on 2. Mashed potatoes are fixed the same way (pull request 91): 80 labels from 42 makers, with milk on 35 and soy on 9. Left for the app’s change to hyphens, since the line warns rightly without the hyphen and the food has too few labels for a survey: “almond-stuffed olives,” “anchovy-stuffed olives,” “parmesan-stuffed olives,” and fruit that is “chocolate-covered,” “chocolate-dipped,” or “yogurt-covered.” An entry for chocolate covered cherries was tried and dropped: its names would take “milk chocolate covered cherry” away from milk chocolate, which holds milk for certain. Dishes and snacks for the Phase 3 list, each reading as an entry with a word left over: “potato salad” (egg on all 48 labels), “scalloped potatoes” and “au gratin potatoes” (milk on all 30), “twice baked potatoes,” “fig bars” (wheat on 16 of 19), “bacon wrapped jalapeños” (milk on every label, and the line reads as bacon and jalapeño), “french onion dip,” “dill dip,” “lemon bars,” and “stuffed grape leaves,” which reads as grape. Foods the seed lacks, for Phase 3, with what their labels show: kimchi (fish on 9 of 21 labels and shellfish on 5), coleslaw (egg on 24 of 36), hash browns and tater tots (wheat and milk on some), and french fries, potato chips, and sauerkraut, with nothing to declare. “Potato skins” reads in full as potato; the 5 labels are for the filled snack, and the line more often means the skins themselves, so it stays.
- **“Craisin”** is still a name of dried cranberry, and counsel’s notes list it as a trade name. Taking it out is checkpoint 04’s eighth change, which needs the maintainer, with “broccolini”.
- **“Unsweetened coconut”** is still a name of coconut. It takes the words that “unsweetened coconut milk” needs, and removing it changes how such lines read, each rightly (the style guide’s example 11). The change report counts those as loosenings, so it needs the approval label.

What the checkpoint settled without a question: chipotle in adobo is its own `surveyed` entry, and no score fell. Rutabaga and snow pea wait for Phase 3.

Before these, the first checkpoint took up the thirteen that stood here, and the maintainer answered them on 2026-12-24.
