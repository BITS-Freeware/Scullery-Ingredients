# Checkpoint 12: Phase 1, after nuts and seeds

- **Date:** 2026-12-28
- **Covers:** the 15 pull requests merged since checkpoint 11’s report (152, 154 to 159, 161 to 163, 166 to 168, 170, and 173), at commit 66ec938, and the six that are open and wait for the maintainer’s label (160, 164, 165, 169, 171, and 172).
- **Held because:** the schedule, and one event: the label reader takes two wordings of soybean oil for soy, which its tests didn’t catch.

## Verdict

**The nut and seed entries are sound, and work may go on, after fixes that need no label.** One line hides an allergen on `main` and was on no list: milk with added omega-3. Known lines still hide more, and several can be fixed today by an entry for one word, the way “breaded” was. That includes three foods now held behind the label in pull request 160. The fix drawn up for the label reader is right for oils, but one part of it drops real soy, so it shouldn’t be merged as drawn. The hidden lines score 28 of 300, up from 19 on the untouched seed.

## Lines on `main` that hide an allergen

| Line | Reads as | Labels show |
| --- | --- | --- |
| “Omega-3 milk,” “DHA omega-3 whole milk” (**new**) | Milk, with “omega-3” left over, and no fish warning | Fish on 6 of 22 labels of plain milk named so, from 5 makers: records 2465643, 2470540, 2476631, 2486532, 2620675, and 2620676. All six list fish oil, and four also list tilapia gelatin |
| “Salted macadamia nuts” (known) | Macadamia nut, in full, no peanut warning | Peanuts on 3 of 28 salted labels, from 3 makers: 2365439, 2609249, and 2629983 |
| “Salted pumpkin seeds” (known) | Pumpkin seed, in full, no wheat warning | Wheat on 7 of 65 salted labels, from 6 makers |
| “Coconut shrimp,” “cooked salami,” “honey roasted peanuts,” “potato wedges,” and “fried chicken” (known) | The plain foods | As “Open work” in `STATUS.md` has them. The first four read in full |

Plain milk without the words shows fish on 8 of 2,120 labels, so plain milk needs no warning.

## Audit of the sample

**The draw.** 41 ingredients changed between commits f4d6a34 and 66ec938 in their own text, their allergen listing, or their evidence, and 7 of them are new. From the sorted IDs, `random.Random(12)` drew 20 of those, and then 10 of the 405 others that have a basis. The 16 surveys behind the sample and 13 others were run again, and all 29 give the same record.

| Entries | Result |
| --- | --- |
| `almond`, `cream-cheese-frosting`, `heavy-cream`, `hot-dog`, `light-cream`, `milk-powder`, `mixed-nuts`, `yogurt-covered-raisin`, `bologna`, `cheese`, `chicken-bouillon`, `chili-seasoning`, `ghee`, `ground-chicken`, `pork-sausage` | Right. Each warns of every class its survey shows |
| `chestnut`, `hazelnut`, `hemp-seed`, `pine-nut`, `pistachio`, `walnut`, `steak`, `bell-pepper`, `lemon` | Right. The six nuts and seeds were counted again with the roasted and salted kinds, and no other class reaches the level |
| `macadamia-nut`, `pumpkin-seed` | Fault, known: the salted kinds above. No check looks at a kind the app can’t tell from the plain food |
| `frozen-greek-yogurt`, `chili-bean-paste` | Right, and `unknown` |
| `coconut-milk`, `rice-milk` | Seed entries with no basis yet; only their names changed. Coconut milk shows milk on 6 of 182 labels, 4 of them named as original or as a drink. Rice milk shows milk and soy on 1 of 11, a horchata |

**Every `whole` entry was tried for the same fault.** For all 193, the labels whose names add only words such as “roasted,” “salted,” “smoked,” or “canned” were read with the app’s reader. The macadamia nut is the only new kind of miss, and it was known. The rest are pies, hummus, meals, and jerky filed under a food’s name.

## Counts

| Measure | Since checkpoint 11 | In all |
| --- | --- | --- |
| Entries changed | 41, of which 7 are new | 328 of 605 seed entries reviewed in batches, and 3 ahead of theirs |
| Faults caught by a check | None recorded | Not counted |
| Faults caught by the reviewer | 7 in pull request 173, 3 in 161, 3 in 154, and ten verdicts moved in 170 | Not counted |
| Faults caught by the maintainer | None recorded | Not counted |
| Score, public test lines | 889 of 1,439, from 859 of 1,404; 62 can’t be checked, from 57; 165 warn of more, from 147 | The same |
| Score, hidden test lines | 28 of 300 correct: 39 read in full, 45 but for preparation words, 179 lack something, 27 are misread, 36 warn of more, and 5 can’t be checked | From 19 of 300 on the untouched seed, with 29 read in full and 202 lacking something |
| Entries left `unknown` | 1 more, `frozen-greek-yogurt` | 44 |
| `mayContain` items added on belief | Andouille, hot dogs, frozen yogurt, and cookie butter | As `STATUS.md` has it |
| Items sent to the maintainer | 152 has its label and is merged; six labels wait; checkpoint 11’s six questions, all answered | The same |
| Time and cost per batch | Batch 9: about three hours, before review | Cost not measured |

The checker gives 0 errors, 116 warnings, and 360 known faults, and all 317 tests pass.

**How the hidden lines were scored.** The checkpoint’s own run failed: the reader stops when `tests/lines/differ.tsv` names a line that isn’t in the set, and the blind run replaces the set and leaves that file. A trial on 30 public lines failed the same way, and ran once the file held its first line only. The working session then ran the blind run with that step and read the line of counts and nothing else. The step still has to be written down (change 7).

## The notes, tested

- **The label reader (note 1).** The comma before the parentheses is safe: all 222 labels it touches list oils there. The labels it changes spell “soy bean” 1,303 times, and 1,207 of those come right before “oil.” But the fix also drops “soy bean” when a comma and another oil follow. Four old labels of fermented bean curd, records 391932, 1202431, 1494479, and 2027680, list “soy bean, sesame oil, salt,” and they would stop declaring soy. None is current. The fix also changes seven surveys on file, not two: sesame stick (soy on 4 of 44 to none), peanut (27 of 441 to 24), almond, cashew, mixed nuts, chili beans, and pork rind.
- **Raw and cooked nuts (note 3).** Of 326 labels in the five surveys that say “raw,” none declares peanuts. Of 744 that say “roasted,” 348 do. Nearly all of it is oil: 447 of the 453 labels that declare peanuts name them only in an oil. The rules say soybean oil isn’t soy and say nothing of peanut oil. Peanut’s soy is real on plain kinds, 13 of 128 dry roasted labels from 7 makers, so no flavored kind needs setting aside.
- **Earlier `whole` foods (note 4).** Trout (6 labels), anchovy (21), sardine (62), turkey (252), and dried shrimp (6) were surveyed again with the smoked, canned, and roasted kinds, and none hides a class at the level. Clam’s wheat, milk, and soy come from clam strips and stuffed clams; both have entries, and one of 32 labels is a smoked clam that declares soy.
- **“Fried chicken” (note 5).** An entry for the word “fried,” listed as “breaded” is, gives the line possible wheat, milk, egg, and soy with **no loosening** in a trial. Its cost is a false warning on “fried egg.” “Crispy” as a second name also puts one on “bacon, fried until crispy,” so leave it out.
- **Lines read in full on the Phase 3 list (note 8).** The roadmap’s “never” and practice disagree. The maintainer’s second answer to checkpoint 08 settles it and never reached the roadmap: an entry when the labels are for one dish, and none when they are several.
- **Ground and cured names (note 10).** Flaxseed is right as `surveyed`, since a ground food is a made food. No `whole` entry has a ground name. “Pickled herring” and “smoked trout” break the rule on cured foods. “Toasted sesame seed” doesn’t.
- **The six labels (note 12).** This isn’t over one in five, but some could wait less. In a trial, entries for the words “gefilte,” “malted,” and “process” give 160’s three foods their missing warnings as possible ones, with no loosening. The six merge one at a time with `main` and keep their label texts. Together, 160 and 165 collide in the catalogue, and the others only in the status file, the notes, and the score.

## Lessons

16 lines are open.

| Open lines | Become |
| --- | --- |
| Roasted and salted kinds; a survey’s terms decide its answer | Rule H |
| A thin survey with a stray label | One line in the roadmap under “A thin survey”: widen the terms first |
| A reason answers for every way its line is listed; the labels behind a scan line; reading time | Change 6, which is checkpoint 09’s change 5 |
| Moved names; a preparation word before a name; a nearby line that warns of more | One line each in the style guide’s example 13 |
| Kinds need their own surveys; a parent in `exactMayNodes` | Dropped: the style guide’s “Where an entry goes” says it |
| A tool never run over earlier work; a partial run that differs | One line under “How to work”; the second has its test |
| Search for an earlier answer before changing a tool | One line under “How to work” |
| “Imitation”; the forgiven words | Stay open: checkpoint 09’s change 7, and Phase 3 |

## The rules

- **Rule H, for the kinds (broken twice, in seafood and nuts).** “Before a food is `whole`, survey it with every kind the app reads as the plain food: raw, roasted, salted, smoked, canned, cooked, and dried. The pull request gives the count for each.”
- **Rule I, for the level (silent).** “Count the labels that carry the line’s own words, and hold them to the survey’s level: 5% from 2 makers. When a kind reaches it and the app can’t tell the kind from the plain food, the plain food warns through `exactMayNodes`. A count under a longer name says nothing about the plain one.” It changes no threshold. It adds a warning to macadamia nuts and pumpkin seeds. It adds none for salted peanuts (sesame on 2 of 269), beef jerky (sesame on 7 of 479), bratwurst (soy on 6 of 131, wheat on 5), or meatballs (sesame on 8 of 222).
- **Rule J, for one word (in place, and not followed in 160).** Add to “Add before you take away”: “When a word gives the missing warning with no loosening, merge that first. A name that needs the label comes after.”
- **Peanut oil (silent).** Say that it counts as peanut on purpose. Labels don’t say how refined an oil is.
- **The aisle rule (got in the way).** More names can shrink a survey. The tool should say when a run counts fewer labels than the file, and which aisle fell out. The 15% stays: checkpoint 11 found that dropping it adds wrong classes to 22 entries.

## The plan

1. Changes 1 to 3, and then the rows of “Open work” that only tighten.
2. **Breads** (26 entries), then **condiments** (38) in two halves, then **stocks and plant milks** (29), then checkpoint 13. These hold the most sesame, egg, milk, and fish. Give hummus, honey mustard, cashew butter, and pecan butter entries there, and make “blanched almond flour” a name of almond flour.
3. After it: grains, pasta, and beans (62) as one batch of mostly whole foods, then fats and vinegars (27), then the rest of baking (24).
4. **To spend less:** survey a whole batch in one run with `--foods`, with rule H’s kinds as terms from the start. One pass counted 29 foods here. Scan once, after the surveys. For snacks and candy, let the tool write the counts, and read by hand only lines read in full.
5. Checkpoint 13 looks first at whether the known hidden lines are fixed, then at the hidden score.

## Questions for the maintainer

1. **May the label reader stop taking “soy bean oil,” and oils in parentheses after a comma, for soy, and may sesame sticks lose the possible soy that rests on it?** A survey turns on it now. **Recommend yes,** without the part that drops soy from bean curd. *It lets through what is stopped today.* One label covers the sesame sticks.
2. **May raw almonds, raw cashews, and sliced, slivered, and blanched almonds have names that don’t warn of peanuts?** None of 161 labels of cut almonds declares them, nor any that says “raw.” **Recommend yes,** as one pull request with one label, after the six that wait. *It lets through what is stopped today.*
3. **Should chestnut stop warning of tree nuts?** The FDA no longer counts it, by the working session’s reading; all 12 labels of chestnuts proper still declare it, and the README already says that it counts here. **Recommend no.** *A yes would let a warning go.*
4. **May one pull request, with one label, hold several new names whose only loss is the general food they read as today?** The roadmap gives each its own, and 169 and 171 are of this kind. **Recommend yes.** *Nothing passes unseen: each loss is still listed and labeled.*
5. **Is “chicken fries” an ordinary name (pull request 171)?** Six makers use it. **Recommend yes.** *It adds warnings.*

## Changes proposed

None has been made. Each is its own pull request.

1. `catalogue/`: an entry for the word “omega-3,” with possible fish. No loosening in a trial. May merge after review.
2. `catalogue/`: possible peanuts for macadamia nuts and possible wheat for pumpkin seeds. May merge after review.
3. `catalogue/`: entries for the words “fried,” “gefilte,” “malted,” and “process.” May merge after review, and 160’s label text is checked again after it.
4. `docs/`: rules H, I, and J, peanut oil, checkpoint 08’s second answer, and the lessons above. May merge after review.
5. `tools/survey.py`: say when a run counts fewer labels than the file, and which aisle fell out. May merge after review.
6. `tools/scan.py`: write the counts and record numbers itself. May merge after review.
7. `docs/`: the step for `differ.tsv` in the blind run. May merge after review.
8. `catalogue/`: smoked trout and pickled herring as entries of their own. Needs the maintainer if the change report lists a loosening.
9. `tools/labels.py` and seven surveys: question 1. Needs the maintainer.
10. `catalogue/`: question 2. Needs the maintainer.
