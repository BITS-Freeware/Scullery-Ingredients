# Checkpoint 11: Phase 1, after dairy and eggs

- **Date:** 2026-12-28
- **Covers:** the 21 pull requests merged since checkpoint 09, other than checkpoint 10’s report, at commit 759714f. Pull request 152 is open, and its branch was read and tried. Pull request 149 is open and wasn’t reviewed.
- **Held because:** the same kind of fault turned up in three pull requests in a row (150, 151, and 152): a survey’s numbers were written before the labels it left out were read.

## Verdict

**The dairy and egg entries are sound, and none of the 30 entries drawn hides an allergen. Four other lines on `main` do.** “Coconut milk powder” and “andouille” are new here. “Frozen yogurt” and “cream cheese frosting” were known. None of the four fixes loosens anything in a trial, so they come before Nuts and Seeds and need no label. The rule on reading what a survey leaves out was in place and failed three times, so the tool has to do the reading aloud. Checkpoint 09’s changes 4 to 9 were never made, and nothing in `STATUS.md` says so.

## Audit of the sample

**The draw.** 193 of 735 entries changed between commits 734a8d5 and 759714f, in their own text, their allergen listing, or their evidence. From the sorted IDs, `random.Random(11)` drew 20 of those, and then 10 of the 254 others that have a basis. All 204 food surveys on file were run again, not only the sample’s, and every one gives the same record.

| Entries | Result |
| --- | --- |
| `beef-patty`, `breaded-chicken`, `breaded-fish`, `cheddar`, `chicken-gravy`, `kefir`, `labneh`, `manchego`, `meatball`, `olive`, `pimento-cheese`, `pork-sausage`, `ricotta`, `semolina`, `smoked-salmon`, `soup` | Right. Every name gives at least the warnings its survey shows |
| `cream-of-chicken-soup` | Warnings right. It contains the dairy group and not a food, which is event 6 below |
| `chicken-marsala`, `nugget`, `teriyaki-sauce` | Right. The first two are `unknown`, and the third is a seed entry not yet reviewed |
| `canned-tuna`, `ground-chicken`, `horseradish-sauce`, `octopus`, `oyster`, `pepperoni`, `pineapple`, `radish`, `watercress`, `yogurt-covered-raisin` | Right |

**Lines on `main` that hide an allergen,** found beside the sample:

| Line | Reads as | Labels show |
| --- | --- | --- |
| “Coconut milk powder” | Coconut milk, “powder” left over, no warning | Milk on 5 of 9, from 4 makers (2300120, 2385113, 2585945, 2652286, and 2756314), as sodium caseinate |
| “Andouille” | Andouille, in full, possible milk only | Soy on 2 of the 28 counted, one maker’s, and on 1 more from a second maker that was left out (2445327): 3 of all 50 in the sausage aisles |
| “Frozen yogurt” | Yogurt, in full, milk only | Of 104 labels, soy on 27, egg on 19, wheat on 12, and peanuts on 5 (fix in 152) |
| “Cream cheese frosting” | Cream cheese, “frosting” left over, milk only | Soy on 2 of 6, from 2 makers. 152 leaves it as it is |
| “Sheep’s milk cheese,” “dry whole milk,” “eggplant parmesan” | Milk and cheese, whole milk, and eggplant and parmesan | Known. Each fix needs the label (question 1, and 152) |

“Hot dogs” is close: soy is on 2 of 82 counted labels, and on 5 of 86, from 4 makers, with the franks left out for their aisle. “Jamaican beef patties” reads as a beef patty and warns of soy alone, and all 29 labels declare wheat. It is a snack for the Phase 3 list.

## The events

| No. | Reported | Found |
| --- | --- | --- |
| 1 | Numbers written before the left-out labels were read | Confirmed for brie, cheese sauce, and frozen yogurt. Older entries have it too: andouille above |
| 2 | The scan misses a word before a name | Confirmed. A trial that reads such words lists 22 phrases, 13 of them read in full. It still misses “cookie butter,” with 3 labels from 2 makers, so it has to go below 3 makers |
| 3 | The survey tool counts across a comma, and drops two frostings | Both confirmed, and explained below |
| 4 | “String cheese sticks” warns of too much | Confirmed. 71 labels for string cheese declare milk alone |
| 5 | String cheese costs 747 loosenings | **Not confirmed.** The name alone costs 9, and with “mozzarella string cheese” 31. With the longer names added too, none |
| 6 | A certain allergen spreads through its group | Confirmed, and wider than two soups. With pimento cheese under dairy, 14 entries gain possible egg, among them chocolate, pie crust, and margarine |
| 7 | Cream in cartons lists gums | Confirmed: 133 of 170 labels in a count of my own |
| 8 | Plain “cheese” doesn’t warn for its kinds | Confirmed. Listing it puts false warnings on 14 of 28 kinds written with “cheese.” “Cheddar cheese” isn’t one of them, though `STATUS.md` says so |

**Why the frostings go.** The tool isn’t misreading them. A label counts only in an aisle that holds 15 percent of the labels. With 6 labels, one alone in its aisle is 17 percent. The icing adds a seventh, one is then 14 percent, and records 2302794 and 2757194 both fall out. So one more term can take labels away, and in a small survey the aisle rule turns on a single label. On file, 161 of 204 surveys leave out 2,687 labels this way, 40 of them surveys of under 20 labels. Adding those labels back would give 22 entries a class they don’t warn of. A sample of each was read. Nearly all are other foods, such as hot dog rolls, hummus, and ravioli. Hot dogs and andouille are the exceptions.

**The comma.** 12 labels in 11 surveys on file match only across a comma, and all 12 are the food itself. Refusing such a match, as the branch of 152 suggests, would make chipotle in adobo’s survey thin and turn chocolate-covered raisins’ certain soy into possible soy. Only cookie butter’s record 2450685 is wrong. Print these labels, and don’t drop them.

## Counts

| Measure | Since checkpoint 09 | In all |
| --- | --- | --- |
| Entries changed | 193, of which 69 are new | 309 of 605 seed entries reviewed in batches, and 3 ahead of theirs |
| Faults caught by a check | Event 6, by a rule about sources | Not counted |
| Faults caught by a reviewer | Pimento cheese, cookie butter, brie, cheese sauce, and frozen yogurt | Not counted |
| Faults caught by the maintainer | Beer lost on battered fish, and the meats in gravies | Not counted |
| Score, public test lines | 859 of 1,404, from 737 of 1,280; 57 can’t be checked, from 29; 147 warn of more, from 103 | The same |
| Score, hidden test lines | **Not scored** | 19 of 300, at the Phase 0 gate |
| Entries left `unknown` | 22 more, most of them made foods with few labels | 41 |
| `mayContain` items added on belief | 33 seed entries, the seafood bases, ice cream, cheese sauce, and others | As `STATUS.md` has it |
| Items sent to the maintainer | 2 labels wait (149 and 152) | The same |
| Time and cost per batch | Not recorded in the repository | Not recorded |

The checker gives 0 errors, 117 warnings, and 380 known faults, and all 304 tests pass.

## Lessons

The file has 31 open lines. One waits for Phase 3, and none has been settled since checkpoint 08.

| Open lines | Become |
| --- | --- |
| Labels left out hold the food; one aisle too few; terms decide the answer; a stray label in a thin survey | Change 3, since the written rule failed |
| A certain allergen spreads to a group or a parent: gelatin, then bread, then dairy | Rule E. It is the third time, and a fault seen twice never stays a note |
| The scan never looks before a name | Change 4 |
| Names that end in a word that starts others; “tuna fish” | Rule F and change 5 |
| A parent’s warning reaches its kinds; a general food and its kinds need their own surveys | A line in the style guide, after question 3 |
| The can shares the fish’s name; masago; `mayNodes` first; one word catches a list | Rules A, C, and D of checkpoint 09, which were never written in |
| “Surveys first” had no list; a checkpoint’s own finding was lost | Rule G |
| Beer, wine, pork, and meat; run the report against today’s `main`; older sibling names; seed entries that warn of one class; “soup” in the notes; old records in the download | One line each under “How to work” |
| Waffles; wing sauces; ground foods; chicken parmesan; “imitation”; reading time | Settled by checkpoint 10’s changes or checkpoint 08’s answers, or held in changes 5 and 7 of checkpoint 09 |

## The rules

- **Rule E.** “An entry that holds an allergen for certain goes under a group only when the group’s other entries hold it too. Otherwise it goes under the group for prepared foods and says what it contains. Read ‘Allergens that grew’ in the change report after every move.” A `contains` should also name a food and not a group, as the two cream soups don’t.
- **Rule F.** “Before a name that ends in another name’s first word is sent for the label, give the entries it breaks the longer names.”
- **Rule G.** “Each change a checkpoint proposes, and each line it finds, has a row in `STATUS.md` until it is merged or dropped.” Checkpoint 10 counted egg on 5 of 5 pimento cheese labels and proposed nothing, and batch 8 was merged with the line still hidden. It was fixed 33 minutes later. The answer that ground meat may be `whole` hasn’t reached ground lamb or ground bison either.
- **A rule and a tool disagree.** The roadmap sends every new entry named after a general parent to the maintainer. The change report counts no loosening when the entry stays under that parent. Question 1 settles it.
- **Checkpoint 09’s rule B was broken again.** 152 holds frozen yogurt behind a label that frozen yogurt doesn’t need.

## The plan

1. Changes 1 and 2, then 3 and 4, and then **Nuts and Seeds**, at its planned size. Tree nuts and peanuts are the classes at stake, so scan butters, flours, milks, brittles, and coated nuts first, with words before and after each name.
2. The next checkpoint is due after two more groups. It should look first at whether rule G’s list is empty, and then score the hidden lines, which nobody has done since Phase 0.

## Questions for the maintainer

1. **How is a name such as “sheep’s milk cheese” to be approved?** *Longer names first, then one label for what is left:* in a trial the report counts 15. No line loses an allergen. Each only stops naming plain milk, and 14 of the 15 are lines hardly anyone writes. The egg on 6 of 13 labels gets its warning. *Waiting* leaves the egg hidden. **Recommend the first.** String cheese needs no entry: it reads as cheese and warns of milk, which is right.
2. **Is cream in a carton `whole`?** *Give cream, heavy cream, and light cream a survey on file* and the basis `surveyed`: no warning changes, and the gums are no longer called plain. *Defined* rests on a standard that allows additives without naming them all. **Recommend `surveyed`.** Milk with added vitamins stays `whole`.
3. **Should plain “cheese” warn of the egg and soy its kinds may hold?** *Yes* also warns on gouda cheese and brie cheese, which don’t hold them. Of 755 plain cheese labels, 7 declare egg. **Recommend no,** with the reason written beside the checker’s two warnings.
4. **Should “beef strips” warn, as chicken cutlets do?** Of 13 labels for the strips themselves, 8 declare soy and 3 wheat, and nearly all are seasoned, cooked, or dried. *Yes* puts a false warning on raw strips, and needs the label. **Recommend yes,** for soy and wheat.
5. **May coconut yogurt have an entry that lowers certain milk to possible milk?** In a full survey of 10 labels from 8 makers, 2 declare milk. *Yes* is a loosening with a source. *No* warns too much and hides nothing. **Recommend yes,** after the hidden allergens.
6. **Should a survey count a word such as “breaded”?** *Yes* lets such an entry look checked, though the food under the word can be anything. **Recommend no.** “Couldn’t check” is the right answer, and the script that made the counts goes into `tools/`.

## Changes proposed

Each is its own pull request, and none has been made. Changes 1 to 7 need no answer.

1. `catalogue/`: an entry for coconut milk powder under coconut milk, with possible milk, and possible soy listed for andouille and hot dogs.
2. `catalogue/`: frozen yogurt out of 152 and merged alone, unless 152 has its label first; and an entry for cream cheese frosting that contains cream cheese and may hold soy.
3. `tools/survey.py`: print each label left out for its aisle that declares a class the survey doesn’t show, with its record number, and each label counted across a comma.
4. `tools/scan.py`: read one word before a name as its own phrase, from 2 makers up.
5. `tools/report.py`: list the lines it joins from two names apart from the names and test lines themselves, with the same count and the same label.
6. `docs/`: rules E to G, rules A to D of checkpoint 09, and the lessons above.
7. `STATUS.md`: rule G’s list, with checkpoint 09’s changes 4 to 9 on it, and the finished notes moved to `docs/phase-1/`. The file has 32,664 words, up from about 20,000.
8. `catalogue/`: what the answers to questions 1 to 5 call for.
