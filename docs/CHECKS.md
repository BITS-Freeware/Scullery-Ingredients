# The checks, and how to run them

[ROADMAP.md](ROADMAP.md) says what the checks are for, and [STYLE.md](STYLE.md) how to write an entry that passes them. This page says how they are built and run. Everything is Python 3, standard library only.

```
python3 tools/check.py                 check the catalogue
python3 tools/build.py                 build the app's files into dist/
python3 -m unittest discover -s tests  run the tools' own tests
python3 tools/report.py --base DIR     say what changed since the copy of main in DIR
python3 tools/reader.py                run the built catalogue through the app's reader
python3 tests/fuzz_report.py           try random name edits against the change report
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
| `tools/reader.py` | Runs every name and every test line through the app’s own reader, compares the answers, and scores the lines |
| `tools/lines.py` | Reads the test lines, holds their rules, and judges how a line was read |
| `tools/survey.py` | Counts what the labels for a food declare, from a Branded Foods download, and writes the record in `evidence/` |
| `tools/scan.py` | Searches the same download for foods sold under an entry’s name (by itself, with one more word after it, or with the one word before it) that the app reads as an entry, in full or with a word left over, and that warn of less than the labels show |
| `tools/labels.py` | Reads one label’s ingredient list for the allergen classes it declares |
| `tools/words.py` | Counts what the labels whose name holds a word such as “breaded” declare, from the same download. Its counts are not a survey: it writes nothing in `evidence/`, and an entry for such a word stays `unknown` |
| `.github/workflows/` | The checks that run on a pull request: `validate`, `shrank`, `reader`, and `serial comma` |
| `tools/migrate_seed.py` | Moved `seed/` into `catalogue/` once, changing nothing. It is kept as the record. |
| `schemas/` | One schema per kind of file. The order of a schema’s properties is the order of the file’s keys. |
| `tests/fixture/` | A small, made-up catalogue that passes every check |
| `tests/broken/` | One file per way of breaking the fixture, with the rule that must refuse it and why |
| `tests/allowed/` | Ordinary edits to the fixture that must pass, so no rule cries wolf |
| `tests/seed-faults.json` | The rules the untouched starting data breaks |
| `tests/lines/` | Ingredient lines as cooks write them, what each must hold, and the score |
| `tests/survey/` | The pilot’s 25 foods with their search terms, and what the survey tool counts for each |

## Rules and their broken examples

Every rule has a short code, such as `source-missing`, which the checker prints with the entry it found. Each file in `tests/broken/` names a rule, says why it matters, and lists the edits that break the fixture. The tests refuse a rule that has no broken example, and a broken example that fails for any rule but its own.

To add a rule: write the broken example first, watch the test fail, then write the rule. Then try the rule on a copy of the real catalogue with a fault planted in it, since the fixture is small. When a rule refuses something it should allow, add that edit to `tests/allowed/` with the fix.

## The checks on a pull request

Two workflow files hold three jobs. They run on GitHub’s hosted Linux runner, with read-only permissions and the checkout action pinned to a commit. Each compares the pull request as GitHub merges it into `main` with `main` as that merge found it. Both are laid out with git’s attributes switched off, so a `.gitattributes` in the pull request can’t make a file read differently from the bytes that were committed.

**`validate`** runs the tools’ own tests, then `tools/check.py --base` with the copy of `main`, then the build. Given `--base`, the checker also:

- refuses a fault added to `tests/seed-faults.json`. When `main` has no list, it has no known faults;
- refuses any change under `seed/`, a link included, since every later check measures against it;
- prints only the warnings that the copy of `main` doesn’t give under the same rules, so a new one isn’t lost among those that stood before. The pull request gives the reason for each. A warning that a new rule raises on old data isn’t new by this measure.

**`shrank`** runs `tools/report.py --approval`. The report builds both catalogues and lists as a loosening:

- an ingredient whose contents or allergens shrank, worked out as the app does;
- a name that read as one thing and now reads as another that holds less. This covers a new name or alias, read as the last build read it;
- a name that now reads as nothing, because it was removed or its entry was renamed. A line that holds it beside another word reads as that word alone;
- a line that the two builds cut up differently, because a name was added or removed. With “sweet soy” as a new name, “sweet soy sauce” stops reading as soy sauce. With “browned butter” removed, “browned butter bean” stops reading as butter and reads as the bean;
- an ingredient that is taken out of the catalogue, with what it held;
- a retired entry whose replacement holds less, a retired entry given another replacement that holds less than the last, and an entry brought back from retirement that holds less than its replacement did;
- a substitution that lists other things to use with it and so adds fewer allergens;
- a test line that the app’s reader reads as less than it did, by the readings each side records, and a test line whose recorded reading is gone (see “The test lines”);
- an allergen class whose displayed name changed, or that went away.

**How lines are found.** A name is never alone in a recipe, and the app takes the longest name it finds at each word. So a changed name can change how its neighbors are read. The report takes every name the two builds read differently and joins it with each name that overlaps it at either end. It reads each joined line in both builds, and joins the ones that differ again, up to six names deep and 16 words long. Each name is also read without its marks, since “soy, sauce mix” as a name still catches the line a cook writes without the comma. A joined line is read as its folded words and printed that way, so “farmer’s” shows as “farmer’”: folding a folded word again can change it, and the first version of this test lost every name with a possessive that way. This follows chains of names. A joined line that isn’t a test line is one the report made up, such as “cookie butter bean,” which no cook writes. The report lists the loosenings on such lines under headings of their own, “on lines made up from two names,” and says how many there are. They count as any other loosening does, and the same label covers them: a made-up line is how the report finds that a new name takes a word from an old one, and some of them are lines a cook does write. Listing them apart only lets the maintainer read the names and test lines first. `tests/fuzz_report.py` tries it with random edits and random lines, by hand, before a change to the report is relied on. It doesn’t try every line a cook could write, and the test lines of Phase 0, step 4 are the second net: they go through both builds as well once they exist.

It also lists, for reading and not for approval: entries and names added, moved, retired, and removed, allergens that grew, names that read differently, substitutions changed and removed, and weights that moved by more than 10%. The report refuses to compare a catalogue that lists one swap twice, and the checker has the rule `swap-repeated` for it.

While the report lists a loosening, the check fails until the pull request carries the label the report names: `loosening approved` and a fingerprint of 30 characters. The maintainer adds it. The fingerprint is taken from the whole list, so the approval stops counting when the list changes in any way. It is a label and not a review because GitHub doesn’t let the author of a pull request approve it, and not a line in the description because the author can edit that. Adding a label takes triage access to the repository or more. GitHub doesn’t tell the check who added it, so that it is the maintainer’s own is a rule for people and not something the check can see.

The printed list is shorter than the list the fingerprint covers. It leaves out an item when a group above it was lost in the same way, and cuts a long run of items. `--json FILE` writes all of it. Names are printed with anything Markdown or HTML would act on taken out, so a name can’t hide the lines after it.

A more exact name always rules something out. With “egg bread” added as a name for brioche, the line no longer may be a bagel. When that is all a reading lost, the report lists it under “Readings narrowed inside one parent, for the reviewer”, and it needs no label. That takes four things: the reading lost no allergen; it lost nothing it certainly was or held; every entry it reads as now sits under one it read as before; and each thing it lost is another entry under those, and not one that an entry it read as lists in `mayContain`. The same holds for a test line that the app’s recorded reading shows as more exact. A wrong narrowing is how a warning gets lost, so the reviewer reads that list. It has no fingerprint behind it, so every lost item is printed, and the report’s first line says how many readings are on it. “Sits under” goes by the pull request’s own tree, so an entry moved in the same pull request counts where it now is, and the move is listed on its own. `tests/fuzz_report.py` gives children more exact names as well, and fails when a reading on this list lost an allergen or something it certainly held.

A move of the approved Phase 1 table is the other thing that needs no label. `tools/moves.py` reads `docs/phase-1/moves.tsv` from the copy of `main`, so a pull request can’t bring its own table. For each row the pull request carries out in full, it makes that move, and only that move, to the last catalogue. A loss goes under “Changes that follow the approved Phase 1 table, for the reviewer” when those moves alone would lose at least as much from the same entries, and an allergen only when the row states that loss. A move made to another parent, or without the row’s `contains`, is no move of the table’s, and a table that can’t be read stops the report. The table itself is under the label too: adding it, changing it, or removing it is listed first, under “The Phase 1 table”, and the fingerprint covers the file’s every byte. That is how the maintainer approves the table, and why merging it can’t stand in for the approval.

Anything more is a loosening. A broader reading is one: with a longer name given to a parent, a line stops being the child for certain. So is a parent’s `mayContain` that a new entry under it doesn’t repeat. Both come under “Other contents lost, or a reading narrowed”. Lost allergen warnings come first, under their own heading.

`shrank` runs `main`’s copy of `tools/report.py`, never the pull request’s, so a pull request can’t change the tool that judges its data. The tools refuse a symbolic link and a path that leaves the catalogue, so the pull request’s copy can’t be pointed at `main`’s.

The workflow file is another matter. `shrank` was written to run on `pull_request_target`, where GitHub takes the workflow from `main` as well and the pull request is only fetched as data. GitHub restricts that trigger on public repositories unless an Actions policy allows it, and the workflow failed to start. So it runs on `pull_request`, where the pull request’s own copy of the workflow is the one that runs. Three things remain that only review catches. A pull request can edit `.github/workflows/shrank.yml`. It can add another workflow with a job of the same name. And `validate` and `reader` run the pull request’s own copy of the workflow and the tools, as they must to test a change to them. A pull request that touches `.github/` or `tools/` is read line by line. The stronger form of `shrank` is in the history of `.github/workflows/shrank.yml`, in commit 71b2c41, which added the checks. Allowing the trigger doesn’t switch it on: that workflow has to be put back as well.

**`reader`** runs `tools/reader.py`. It downloads the app’s reader program, unpacks it only when its SHA-256 is the pinned one, gives it the built tree and allergen table, and has it read every name and alias of every ingredient the build keeps. It fails when the program refuses the tree, when a name doesn’t read as its own entry or leaves a word over, or when the program and `tools/catalogue.py` find different allergens in a line. The test lines go through the same run, and the check fails when their score isn’t the one recorded in `tests/lines/score.json`, or when a line isn’t read as `tests/lines/readings.tsv` records. It also fails when the program and `tools/catalogue.py` read a test line differently and `tests/lines/differ.tsv` doesn’t say why (see “The test lines”).

The reader has limits. It reads each name alone, so it can’t see a line that two names share; the report’s joined lines are for that. It compares two readings of one allergen table, so a class emptied by mistake passes it; `shrank` catches that. A retired entry’s names are left out, since the program doesn’t know `status` yet.

**`dco`** runs `main`’s copy of `tools/dco_check.py` with `main`’s copy of `.github/dco-accounts.json`. It reads the pull request’s commits through GitHub’s API and fails when one lacks a `Signed-off-by` line that matches its author ([CONTRIBUTING.md](../CONTRIBUTING.md#sign-off)). A pull request that a company account opened, holding only commits by the accounts on that list, needs no sign-off. Its workflow file is the pull request’s own copy, with the same limits as `shrank`.

Three settings belong to the maintainer: making the checks required, requiring a branch to be up to date with `main` before it merges, and deciding who may change `.github/` and `tools/`. Two pull requests that each pass can loosen something together, which only an up-to-date branch shows.

## The test lines

`tests/lines/` holds ingredient lines as cooks write them, with what a careful reading of each holds. A test is a question, not a claim: the expectations are written from knowledge, and a disagreement is settled with a source.

- **`cooks/`:** 1,200 lines in twelve files, by kitchen and by kind. Trade names, curly apostrophes, abbreviations with periods, stand-ins such as vegan butter, and names that read as other foods are among them.
- **`library/`:** every ingredient of every recipe in the public recipe library, each once, with nothing expected of it. `python3 tools/lines.py --library` with a copy of the library writes it. The library holds no recipe yet, so the set is empty.

Each file is tab-separated, one line to a row:

| Column | What it holds |
| --- | --- |
| `line` | The ingredient, as written |
| `holds` | The allergen classes it certainly holds |
| `may hold` | The classes that common versions of it hold |
| `also` | Entries it is, is a kind of, or contains, that a filter would leave out, such as pork or gelatin |
| `reads` | Entries it is or is a kind of |
| `not` | Classes and entries it must not read as |

`also`, `reads`, and `not` name only entries that exist, and they look at what a reading certainly is or holds, not at what it may hold. The reviewer adds the rest as entries arrive. `tools/check.py` refuses six things: a file with a wrong layout; a file or folder under `tests/lines/` that nothing reads; a line given twice; a class that doesn’t exist, and likewise an entry; a line that must both hold a thing and not read as it; and a row of `tests/lines/differ.tsv` that names no test line, gives a reason outside its four, or lists a line a second time.

**The score.** `tools/reader.py` gives every line to the app’s reader, one recipe to a line, and counts:

- **read in full:** the app left no word over;
- **read but for preparation words:** every word it left over is in `tests/lines/preparation-words.txt`. Those words say how a food is cut, cooked, or kept, such as “sifted” or “deveined”, and name no food. The app skips many such words and leaves others over. The checker refuses a word there that names an ingredient, a group, or an allergen class, and a word on its list of words that change the food, such as “vegan”, “imitation”, “breaded”, “lecithin”, or anything ending in “-free”. That list can’t be complete, so the change report lists every new word for the reviewer. A test keeps the list to words that some line leaves over;
- **read as nothing:** the app found no entry and left over nothing but preparation words, as “half & half” was read before version 2 of the program. Such a line looks read and warns of nothing, so it is in neither of the two counts above;
- **lacking:** an expected class is missing, or found only as possible when the line holds it for certain, or an expected entry isn’t in what the line reads as;
- **misread:** the line reads as something its `not` column bars;
- **correct:** read but for preparation words, and not as nothing, with nothing lacking and nothing misread. The 98% of the Phase 3 gate counts the lines read but for preparation words, and the gate also asks that none is lacking, misread, or read as nothing, but for the lines the roadmap lists as the app’s to fix;
- **warns of more:** the app finds a class the line doesn’t name. Either the line’s expectation is short or the catalogue warns too much, and a reviewer reads these;
- **the two readers differ:** `tools/catalogue.py` reads other entries or finds other allergens in the line than the app does. Each such line is listed with its reason, as below.

The counts are kept in `tests/lines/score.json`, and how the app read each line is kept in `tests/lines/readings.tsv`: the entries, the words left over, the allergens, what is wrong, and, where the tools read it otherwise, what the tools read. `reader` fails when either differs from what it finds, and `python3 tools/reader.py --record` writes both. Counts alone can hide two changes that cancel, so the readings are what a reviewer reads: every line that a pull request makes read differently shows there, row by row.

**The lines the two readers read differently.** The tools read a line as the roadmap says the app does, and the app does three things more ([docs/ROADMAP.md](ROADMAP.md), “How the app reads a line”). The maintainer chose on 2026-12-24 that the tools don’t copy them. So `tests/lines/differ.tsv` lists every test line that the two read differently, with the set, the line as its own file writes it, and one of four reasons:

| Reason | What the app does | What the line must show |
| --- | --- | --- |
| `stand-in` | A word such as “vegan” stands in the same part of the line as a food, so the app doesn’t read the food | The app left one of the fifteen stand-in words over, and read fewer entries than the tools: some of theirs and no other |
| `carried` | It carries the last word of a food over to another part of the line, and reads that part as a name too | A mark or a word that splits a line or starts a choice, and the app read every entry the tools read and at least one more |
| `or` | It takes the parts of a line joined by “or” or a slash as a choice | The word “or” or a slash, the same entries from both readers, and no class that the app holds more firmly than the tools |
| `tools` | Nothing: the tools read the line wrongly | Nothing |

`reader` fails when a line differs and isn’t listed, when a listed line is now read the same by both, and when a line doesn’t show what its reason needs. Its last line of output counts the listed lines by reason. Each of the app’s reasons says which reader reads more, so a fault of the tools that goes the other way can’t take it: the two faults that were listed at first fit none of the three. The stand-in words are in `tools/reader.py`, with the marks and words that split a line. [STATUS.md](../STATUS.md) records them as the app’s code has them. When the app changes them, the list there changes with the line that shows it.

What a line must show is a guard and no proof. A fault of the tools that happens to go the same way as a reason can still be listed under it, so a reviewer reads each new row against the two readings. `tests/lines/readings.tsv` records what the tools read in each such line, beside what the app read. A later change to the tools’ reading of a listed line therefore shows in that file and fails `reader` until it is recorded again. A line listed as `tools` is a fault to fix, and no gate passes while one is listed. The list can only explain a difference. It changes no score and clears no allergen.

**The change report reads the lines too.** `shrank` reads every test line of `main` and of the pull request with both builds, and lists a line that reads as less than it did. It also lists, as a loosening for the maintainer, every test line of `main` that the pull request removes, and every one that expects less: a class dropped or moved from `holds` to `may hold`, or an entry dropped from `also`, `reads`, or `not`. A line is the same line only when its text is the same, letter for letter and mark for mark, since the app reads “coconut, cream” otherwise than “coconut cream”. So a line whose text changes at all is listed as removed. The report stops when `main`’s lines can’t be read. A weaker test can’t be merged quietly and used later. New preparation words are listed for the reviewer.

**It compares the app’s own readings as well.** The app reads some lines in ways the tools don’t copy, so the tools can read a line the same on both sides while the app’s reading loses a warning. `shrank` therefore reads `tests/lines/readings.tsv` on both sides, and lists as a loosening every test line of `main` in which the app found a class that it no longer finds, or finds only as possible now, and every one whose entries hold less than the entries it read before. The classes are the ones the app reported, as the file records them. The contents are worked out from the entries the app read, with each side’s own build, and only for entries that the pull request’s build still has. A line whose reading holds more is not listed. Neither is a line in which the app stops reading one entry while the entries it still reads hold all that the first one held.

A test line that is still there with no recorded reading is a loosening. So is a readings file in the pull request that is gone, is behind a link, or isn’t in the form `tools/reader.py` writes: its first five columns, the same number of columns in every row, each line once, and each class with “contains” or “may”. Nothing is compared while `main` has no readings file. One on `main` that isn’t in that form, or that lacks one of `main`’s own test lines, stops the report, as test lines on `main` that can’t be read do: there is nothing sound to compare with. The same loss can show twice, once for the entry and once for each test line that the app reads as it, so that the maintainer sees which lines it reaches.

**The hidden lines.** A further 300 lines are kept outside this repository, so that nobody can fit the catalogue to them. Their writer read none of the first set. Nobody who writes entries reads the lines, or how each one was read. A reviewer scores them: in a copy of `main`, the hidden file takes the place of the files in `tests/lines/cooks/`, `python3 tools/check.py` must find no fault in it, and `python3 tools/reader.py --record` scores it and writes its readings. The readings stay with the lines. A session that writes no entries may count what the readings show, such as the kinds of word left over. Only counts come back, and [STATUS.md](../STATUS.md) records them with the commit they were taken on. A hidden line is the whole line of a recipe, amount and unit included, where a first-set line is the ingredient alone, so the two scores aren’t measures of the same thing. Amounts, units, and package sizes don’t count against a hidden line at the Phase 3 gate: the app takes the amount and the unit off before it reads the ingredient, so the score for the gate is taken with all three removed. The tools don’t remove them yet, and the scores recorded so far are of the whole lines.

The hidden set brings a list of its own. In that copy of `main`, a list of the hidden lines that the two readers read differently takes the place of `tests/lines/differ.tsv`, which names the first set’s lines. `python3 tools/check.py` must find no fault in the list either. The reader fails on each differing line until the reviewer has listed it with a reason, and its last line of output then counts the lines by reason. The list stays with the lines, and only the counts come back.

What the lines can’t do:

- The expectations are one writer’s knowledge. Reviewers who didn’t write them read every line of the first set, and 95 lines were corrected. 74 of those gained an allergen class, 48 of them soy in packaged food. The 300 hidden lines of step 5 are kept outside this repository so that a second writer’s knowledge checks the first.
- A line with no entry to name can be read as the wrong food and still count as correct. “Potato starch” reads as tapioca starch today. The readings file shows it, and the count doesn’t.
- `shrank` reads names and lines as `tools/catalogue.py` does, which is not always as the app does. The tools end a name at the same marks as the app, and they don’t follow the app when it tries a line’s parts the other way round, drops a food after a word such as “vegan”, or lowers a warning after “or”. For the test lines `shrank` compares the app’s recorded readings too. For a line that is no test line, nothing shows a loss that only the app’s way of reading brings.
- The recorded readings are the pull request’s own file. `reader` fails when they aren’t what the app’s reader gives, and `reader` runs the pull request’s own copy of the tools. A pull request that changes `tools/` and the readings together is caught only by review.

## The label surveys

`tools/survey.py` needs one Branded Foods CSV download from FoodData Central, unpacked into a folder that keeps the download’s name, since the name carries the date. It reads `food.csv` and `branded_food.csv` and nothing else. The download isn’t kept in this repository, so the tool’s tests write a small one of their own.

```
python3 tools/survey.py --data FOLDER soy-sauce "soy sauce" "dark soy sauce"
python3 tools/survey.py --data FOLDER --foods tests/survey/pilot-foods.json
python3 tools/survey.py --data FOLDER --again
python3 tools/survey.py --data FOLDER --label 2436858
```

The first form surveys one food and prints a line such as `soy-sauce: 76 labels from 39 makers, full survey: contains soy; may contain wheat`. With `--write` it also writes `evidence/soy-sauce.json`. Under that line it prints six things for the writer and the reviewer to read. First, a line for each class a counted label declares: its count, what the survey shows for it, and a note when one or two labels would change that, such as `milk: 2 of 28 labels from 2 makers, may contain; close: with 1 fewer label declaring it, not shown`. A count that comes from one maker says so. In a note, “declaring it” supposes that a counted label read the other way, from another maker where there is one, and “not declaring it” supposes a label added or taken away. A class that no counted label declares gets no line. Second, what the survey left out: how many labels hold a term and weren’t counted, what they declare, the eight commonest of their descriptions, and the words those descriptions add most often. A class that shows there and not in the result is the sign of a wording the terms miss. Only a description that holds a term in full is listed, so one that puts a word inside the name, such as “turkey sliced pepperoni,” isn’t. A term is held as whole words, the last of them in the singular or the plural, so the term “ham” lists no hamburger bun and no graham cracker. Third, each label that lacks a class nearly all the others declare. Fourth, printed after the class lines, every word that a counted label was let through with and that isn’t a term, a size, a brand, or a plain descriptor, and the number of its labels, the commonest first: `let through: 5 of 12 labels hold a word beyond the terms, 3 words in all; read them for another food`, then `kale 3 (decides), asiago 1, sauced 1`. The word “style” is listed too, though it is a plain descriptor, since a food in the style of another may be another food. A word is marked `(decides)` when the survey shows something else without its labels, so those labels are read first. The mark only takes those labels away and counts again: it doesn’t choose the aisles again, and it may mean no more than a full survey that becomes a thin one. Every word is read, since a list of words for another food always misses one: it missed “hash” after “corned beef,” and the pasta shapes sold as “durum wheat semolina” are many words, most of them on one label each. Fifth, each counted label that holds a term only with the words on both sides of a comma run together: `read: record 123, Butter Cookie, Butter, holds a term only across a comma`. Such a label still counts, since most of them are the food itself, as “chipotle peppers, in adobo sauce” is, and a reader decides; the one in the example is a cookie, counted for “cookie butter.” Sixth, each label left out for its aisle that declares a class the survey doesn’t show, with its record number: `read: record 456, Nacho Cheese Sauce, is left out for its aisle and declares soy, which the survey doesn't show`. A label counts only in an aisle that holds enough of the food’s labels, so the food itself in another aisle is left out, and a class on it never reaches the record. The rule to read those labels was written down and missed three times, so the tool names each one. A label it names may be another food, and a reader decides that too; when it is the food itself, the entry gets the class as a possible content, and the entry’s notes say which records show it. The second form surveys many foods at once and writes nothing unless `--json` names a file. `--again` runs every survey in `evidence/` again from its own terms and fails when one differs: on the same data the record must be the same, and on newer data it lists each class whose level changed. `--label` says what one record declares, for a trade name.

**Terms.** A term is a name the label of the food itself may carry. A label counts when its description holds a term and at most one other word that isn’t a size, a brand, a plain descriptor such as “organic”, or a word of one of the food’s terms. So a second term, “dark soy sauce”, is how a survey admits dark soy sauce: there is no separate list of allowed words. A description that says the name twice, as many do, counts it once. A word for another food or a stand-in, such as “chips”, “vegan”, “broth”, or “mix”, rules a label out unless a term holds it, and it does so even when it is one of the maker’s own words. “Sauce,” “paste,” and “seasoning” are plain descriptors, and one rules a label out when it follows a term, or opens the description, unless a term holds it: a “buffalo wing sauce” is no buffalo wing, and a “steak seasoning” is no steak. One such place rules the label out even when the description says the name again, as in “buffalo wing sauce, buffalo wing.” A word that joins two foods, a comma, or “&” ends that reach, so “meatballs in tomato sauce” still counts. Other words don’t end it, so a “buffalo wing dipping sauce” is ruled out too. A description that names a sauce and no term before its first comma is ruled out as well, so “hot sauce, garlic” is no garlic. A sauce set after a joining word, as in “steak and meat seasoning,” still counts, so the labels a survey counts still have to be read. Seventeen more words rule a label out the same way, since each names a food made with the term: “waffle,” “biscuit,” “muffin,” “spread,” “nougat,” “lollipop,” “candy,” “replacer,” “cone,” “hash,” “bruschetta,” “tapenade,” “terrine,” “casserole,” “frosting,” “mochi,” and “topping.” So “corned beef hash” is no corned beef, while “horseradish sauce & spread” is still the sauce and “cherry pie filling & topping” is still the filling. A pasta shape, such as “rigatoni,” rules a label out wherever it stands. When the food is itself sold as a candy, a spread, or a shape, put that name in the terms, or its own labels are ruled out. A comma or “&” ends the reach of these words as it does for “sauce,” so “corned beef, hash” would still count. “Sugar free” rules nothing out, and “egg free” does. The list of what a survey left out says how many of those labels are the food itself in another aisle, and what they declare.

**Which labels.** US labels that aren’t discontinued and list their ingredients, changed or made available since 2022, one per barcode. A barcode written with and without leading zeros is one barcode. When a barcode has several records, the newest counts, and of two with the same date the higher record number. Only the store categories that each hold at least 15% of the food’s labels count.

**Makers.** A maker is the label’s brand owner, without words such as “Inc”, or its brand when no owner is given. Labels that give neither share one nameless maker, which can only make a survey thinner.

**Reading a label.** `tools/labels.py` reads the whole list word by word, the “Contains” statement with it, so a statement can add a class and never replaces the list. Reading too much adds a warning, and reading too little hides one, so whatever drops words drops as few as it can:

- **A precaution** is dropped from where it starts to the end of its sentence or its brackets, and never backward. Most lists hold no period, so anything wider takes the ingredients with it. A line about a facility, equipment, or machines is one. “May contain” is one only when nothing follows it but allergens: “may contain milk and tree nuts”. “Vegetable oil (may contain soybean, palm)” and “may also contain smoke flavoring” list ingredients, and are read. The same test finds “contains no wheat” and “free of milk, eggs, and soy”.
- **Words found by reading every label.** Checkpoint 06 listed wordings that were a class’s only sign on a label and went unread: shark, cobia, scad, saury, and mullet; “half & half”; “cashewnut” and “Brazils”; panko, unless it names rice or another grain, before it or first in its own list, or is said to be free of gluten or wheat; imitation crab, which is fish; and a few misspellings of anchovies, eggs, and soy lecithin. Each is read now. One is left: a precaution such as “equipment that processes milk chocolate, …” is dropped to the end of its sentence, and on a few labels the list of ingredients goes on after the comma.
- **What an ingredient isn’t made from** is dropped, and only those words: “lactic acid starter culture (not from milk)”, “calcium lactate (not derived from dairy)”, “glucose syrup (not from wheat)”, and “non-soy lecithin”. Milk named elsewhere in the list is still read.
- **Soybean oil** isn’t soy, alone, first in a list of oils, or in the brackets after a blend: “vegetable oil (canola, soybean and/or sunflower)”. “Shortening (palm oil, soy lecithin)” is soy.
- **Flour** with no grain named is wheat flour, under 21 CFR 137.105. It counts where it opens an item with nothing before it but words such as “all-purpose” or “heat treated”, and anywhere after “enriched” or “bleached”. “Rice flour” names its grain, and “gluten free flour blend” names its flours in its brackets.
- **Names that hold a class word and aren’t that class:** coconut milk, cocoa butter, cream of tartar, peanut butter, almond milk (a tree nut, and not milk), bean curd (soy, and not milk), water chestnuts, eggplant, an artificial crab flavor, “molluscan shellfish”, and “tree nuts (coconut)” or “coconut (tree nut)”, since coconut isn’t a tree nut here.
- **A stand-in** such as vegan cream cheese or imitation crab: the name is dropped, and what it is made of is still read.

`tests/test_survey.py` has a label for each of these, 88 in all, and a test for each way of counting a label twice or two makers as one. The reader was also run on all 224,041 current US labels in the download of 2026-10-29. Of the 3,387 that end with their own allergen statement, the list alone, without the statement, shows 99.8% of the wheat the statements name, 99.4% of the egg, 98.6% of the soy, 98.3% of the milk, 95.7% of the tree nuts, and 86.8% of the fish, which is 46 labels of 53. What it misses is mostly what a list can’t show, such as milk or cod in “natural flavors”, and the statement is read too.

Three readings err on the side of a warning and are common enough to know about: wheatgrass reads as wheat, a butter, cheese, or cream “flavor” reads as milk, and “may contain” followed by anything but allergens is read as a list of ingredients.

**What the reader doesn’t know.** A food that holds an allergen without a word for it: pasta, bread crumbs, Worcestershire sauce, or soy sauce named as an ingredient with nothing after it in brackets. Soy sauce reads as soy and not as wheat, and Worcestershire sauce as nothing. Hydrolyzed vegetable protein, whose plant isn’t named. A fish, a nut, or a cheese whose name isn’t on its lists. A misspelling. Each of these reads as less, which is why the reviewer reads the labels a survey rests on, and why a thin survey can never clear a food.

**The scan.** A survey answers for the terms it was given. `tools/scan.py` looks for the wordings nobody thought to ask about:

```
python3 tools/scan.py --data FOLDER --program DIR --file meat/meat.json
python3 tools/scan.py --data FOLDER --program DIR --entry chicken --entry pork
python3 tools/scan.py --data FOLDER --program DIR
```

`--program` is the folder that holds the app’s reader program, which `tools/reader.py` downloads. For each name of each entry asked for, the scan takes the labels whose description, up to its first comma, ends with the name or with the name and one more word. A size, a number, or a plain word at the end is passed over first, so “chicken strips original 12 oz” ends with “chicken strips.” The word before a name at the end makes a phrase too, under that name, unless it is a size, a number, a plain word, or a joining word, or the two together are a name: “pimento cheese” is no cheese and “cookie butter” is no butter, and among all the labels that end in “cheese” or “butter” theirs are too few to show. Such a label still counts under the name alone as well. A phrase that starts with one name and ends with another, as “pork bacon” does, belongs to both, so a run for either entry reads it. A word that only says how a food is cut or kept makes a phrase as well, as in “boneless chicken breast,” since no list of such words is safe: “breaded” reads like one. The word can also be the tail of a longer name: “peanut butter ice cream” gives “butter ice cream,” and “sugar-free yogurt” gives “free yogurt.” Such a line is read like any other, by opening its labels. A reason on file answers for every way its line is listed, so when a line is listed a second way, for labels with more words before the name, the reason is read again against those labels. “Sauce,” “seasoning,” and “paste” are plain words to a survey and are kept here as the word after a name, since “steak seasoning” is no steak. Plain words between the name and that word are passed over, so “steak spice seasoning” counts as “steak seasoning.” When that gives no phrase for any name in the catalogue, the word is passed over as any plain word is, so “shrimp with sauce” still counts as shrimp, and no label goes uncounted for the word. That is decided over every name and not only the names asked for, so a run for tomato alone doesn’t count a tomato sauce as tomato. It reads each such phrase that has at least three labels with the app’s reader, and lists it when the app reads it as at least one entry and gives no warning of a class that at least one label in twenty declares, from at least two makers. A line that the app reads with a word left over is printed in a group of its own, “read with a word left over,” as `turkey gravy: read as turkey, with “gravy” left over; 43 labels from 31 makers; no warning of …`. A line that the app reads as nothing isn’t listed, since the app tells the cook that it couldn’t read it. A line reads `chicken strips: read as chicken; 61 labels from 26 makers; no warning of milk on 11 from 8 makers, egg on 4 from 2 makers, wheat on 40 from 18 makers, soy on 13 from 8 makers`. Over the entries in `meat.json` it takes about three minutes.

Four things decide which labels count. A label whose words join the name to another food doesn’t count: “cheese food with bacon bits,” or “chicken & rice.” A name with a word after it takes any words before it, since a flavor comes first: “hot & spicy fried pork skins” is pork skins. Before a name alone, more than one word that says something often makes another food of it, as in “thin crust pizza pepperoni,” and sometimes only says how it is sold, as in “uncooked breaded chicken tenderloins.” So those labels are judged apart from the rest. What they add is printed in a group of its own, “more that labels with more words before the name show”: a line the other labels don’t bring up, or a class the other labels don’t show, with those labels’ own counts. When neither kind has three labels or shows a class, all of a phrase’s labels are judged together, and such a line ends “counted with the other labels.” Where two names end at the same word, a label counts under the longer one, so a label that ends in “chicken sausage” isn’t counted under “sausage.” A name of two or more words gives way to a name with a word after it that takes in more words, so “turkey bacon bits” counts as turkey bacon with one more word and not as bacon bits. A one-word name always counts, so “honey ham” counts as ham whether or not honey is asked for. A name that is joined to another food is passed over for a shorter one that isn’t, so “boneless & skinless chicken thighs” counts as chicken thighs. And a label gives no phrase when two words follow the name, or when a flavor follows it: “fried pork skins barbecue” isn’t counted.

The scan is a search for leads and no survey. It uses no store category, so it lists dishes beside ingredients, and its counts prove nothing by themselves. A listed line that needs no entry and no name gets a reason in `tests/scan-lines.json`, as `{"lines": [{"line": "chicken parmesan", "reason": "…"}]}`, and is then printed apart from the rest. Run over every entry, the scan also names each listed line that it no longer finds. No check on a pull request runs the scan, because the label data isn’t in the repository. `tests/test_scan.py` writes a small download and holds the five names that hid an allergen in Phase 1: pork skins, bacon bits, beef sticks, chicken tenders, and chicken strips. It also holds a class that only the labels with more words show, one that only all the labels together show, and a line that leaves a word over.

**The pilot’s foods.** `tests/survey/pilot-foods.json` holds the 25 foods of the pilot with their terms, and `tests/survey/pilot-results.json` what the tool counts for each on the download of 2026-10-29. These records aren’t in `evidence/`, because an entry’s record there must agree with the entry, and the entries haven’t been reviewed yet. [STATUS.md](../STATUS.md) lists the foods whose results differ from the pilot’s.

## The order of the files

`catalogue/ingredients/index.json` lists the ingredient files in the order the build reads them. Within that order every entry comes after its parents, because the app reads the tree from the top. Entries under one parent keep the order they have there, and the app lists them in that order. A file that the index doesn’t list fails the check.

## The starting data’s faults

The untouched seed breaks some rules: no entry has a `basis`, six aliases are trade names, two groups sit in `exactMayNodes`, 77 claims have no source, and ten substitution notes name an ingredient the swap doesn’t list. `tests/seed-faults.json` lists each one by entry, rule, and the part of the entry that breaks the rule. The checker lets exactly those through.

- A fault that is fixed must come off the list, or the check fails.
- Nothing may be added. `--base-faults` compares the list with an older copy and fails when it has grown. The `validate` workflow gives the checker a copy of `main` with `--base`, which makes the same comparison.
- A listed fault covers one part of one entry. A new unsourced claim on the same entry still fails.

The list is empty at the end of Phase 1.

`seed/densities.json` has no place in the new layout, so it stays in `seed/` alone. Phase 2 replaces its figures with sourced weights on the entries.

## What the checker can’t see yet

- **A quiet loosening.** Taking an entry out of an allergen class, or dropping a `contains`, passes `tools/check.py`. The `shrank` check is what catches it, by comparing the built catalogue with the last one on `main`.
- **A brand name it hasn’t been told about.** `brand-name` knows the names in `tools/rules.py` and in `catalogue/trade-names.json`. A reviewer who meets another adds it there.
- **A made food marked `whole`.** Nothing but a label survey on file says an entry is a made food.

## Allergens

`catalogue.Tree.allergens` works out what a line holds from the entries it names, as the app does. It doesn’t read lines: how a line splits into ingredients is the app’s business, and the app’s own reader program is the authority on it (see “The app’s own reader” in the roadmap).

An entry whose basis is `unknown` is built with its names and its warnings, and its `basis` in the built file is the mark the app reads. So its lines read as the entry itself, and nothing is lost when a basis becomes `unknown`. The `unknown-used` rule keeps established entries apart from it: a `whole`, `defined`, or `surveyed` entry can’t contain or may-contain one, in its own lists or through another entry or a group, and no swap names one. That can leave a new entry with no way through: under a parent that may contain an `unknown` entry, it must restate that item (`may-dropped`) and, with an established basis, may not. Only a full survey on file answers for it. Otherwise it waits as `unknown` until the other entry’s contents are established. The change report lists each entry whose basis becomes `unknown`, and each that leaves `unknown` for another basis with what it now holds, since the app then checks its lines. A warning an `unknown` entry loses is a loosening like any other.

The rules that compare an entry with a survey work on `unknown` entries too: one with a survey on file says at least what the labels show. A warning on an `unknown` entry counts wherever warnings are added up, since the build ships it. A trade name never sits on an `unknown` entry.

One thing to know: a plain parent may hold a class only when an entry in the class’s `nodes` sits under it. Three kinds of child don’t reach their parent:

- a child that holds the class through `contains` alone;
- a child listed in the class’s `mayNodes`;
- a child whose only tie to the class is a second parent.

Plain “oil” may hold peanuts because peanut oil is listed under peanuts. Plain “bread” gives no egg warning, though brioche contains egg, until bread says `mayContain`. The `parent-lacks` warning lists every such parent with the children that hold more than it warns of. It counts every parent above a child, a second parent too, and a child whose basis is `unknown`. The fix is `mayContain` on the parent, or moving a child that isn’t a kind of the parent: imitation crab under fish is the second case.

Where the maintainer has decided that a parent stays as it is, the reason goes in `tests/parent-reasons.json`, with the parent, the allergen, and the children the reason was written for. The warning stays, and the checker prints the reason beside it. A listing whose children differ from the warning’s, a listing with no reason, and a listing beside no warning are each a failure (`parent-reason-listed`). So a reason written for two cheeses never covers a third.
