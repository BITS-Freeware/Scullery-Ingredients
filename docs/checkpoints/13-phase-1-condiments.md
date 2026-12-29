# Checkpoint 13: Phase 1, after breads and condiments

- **Date:** 2026-12-29
- **Covers:** the 19 pull requests merged since checkpoint 12’s report (160, 164, 165, 169, 171, 172, and 175 to 187), at commit 8c2e313. The open ones, 188 to 191, weren’t reviewed here.
- **Held because:** one kind of fault turned up in several batches (lines read in full were put on the list for Phase 3), and the condiments left 11 of 45 entries `unknown`.

## Verdict

**The bread and condiment entries are sound, and work may go on once the lines below are fixed.** The fault is in the reasons, not in the entries: 25 of them park a line that the app reads in full for Phase 3. One such line, “crab soup,” hides fish on `main`, and its reason is out of date.

## Lines on `main` that hide an allergen

| Line | Reads as | Labels show |
| --- | --- | --- |
| “Crab soup” (**its reason is wrong**) | Crab and soup, in full, with no fish warning | Fish on 4 of 10 labels, from 2 makers: 2620758, 2652421, 2652422, and 2652426. The reason says that “soup” is left over, and soup has an entry now |
| “Cream sauce,” “butter sauce,” “blue cheese spread,” and “Greek yogurt dressing” (**no row in `STATUS.md`**) | The dairy food, with a word left over | Egg on 10 of 16, soy on 2 of 6, egg on 2 of 4, and egg on 5 of 10 |
| 37 dips and dressings, such as onion dip and ginger dressing (known) | The plain food, with a word left over | Onion dip: milk on 68 of 75. The list keeps most of them for the condiments, and that batch is done |

**The 25 parked lines, by kind.** Entries were tried on a copy of the catalogue:

| Kind | Lines | What should happen |
| --- | --- | --- |
| An entry costs nothing | Lemon squares, potato skins, wasabi peas, almond thins, cinnamon pecans, bourbon pecans, and cherry topping | Add the entries now. The change report lists no loosening |
| An entry loses something, on made-up lines only | Crab soup (1 line), wasabi peanuts (6), chocolate peanuts (6), garlic shrimp (15), lime rice (19), cinnamon almonds (19), coconut almonds (19), orange chicken (177), and sesame chicken (177). Marshmallow eggs, not tried, would lose its egg warning | Crab soup needs no label if “crab soup base” gets an entry with it. The others need one |
| Part of a longer name, or several kinds of snack | Butter almonds, butter eggs, butter peanuts, milk cream cheese, cashew peanuts, corn sticks, and chocolate hazelnut | A truer reason, if question 1 is answered yes |
| Nothing hidden at the survey’s level | Mints: 17 labels from 13 makers declare nothing | A truer reason |

**Dips and dressings.** Entries for the words “dip” and “dressing,” with possible milk, egg, wheat, soy, and sesame, add those warnings to all 37 lines with **no loosening**, and one fewer test line lacks something. The cost is a false warning on lines such as “vinegar, for dressing”: one more test line warns of too much, and one more can’t be checked.

## Audit of the sample

**The draw.** 109 ingredients changed between commits b9c9f76 and 8c2e313 in their own text, allergen listing, or evidence, and 20 of them are new. From the sorted IDs, `random.Random(13)` drew 20 of those, and then 10 of the 420 others that have a basis. All 306 surveys on file were run again: no difference. Every name of every surveyed entry, read by the app, warns of each class its survey shows.

| Entries | Result |
| --- | --- |
| 29 of the 30 | Right. `cracker` and `soy-sauce` warn of too much on rice crackers and tamari, and `sunflower-butter` holds a trade name; all three are known. The one cited standard, for whole wheat flour, couldn’t be opened from here |
| `potato` | Fault, known: potato skins (milk on 18 of 19 labels) and potato wedges read as the plain vegetable |

## Counts

| Measure | Since checkpoint 12 | In all |
| --- | --- | --- |
| Entries changed | 109, of which 20 are new | 392 of 605 seed entries reviewed in batches, and 3 ahead of theirs |
| Faults caught by the reviewer | 7 parked lines and 3 miscounts in 187; 2 lines and 6 overstated reasons or counts in 186; and 1 in 180 | Not counted |
| Faults caught by a check, or by the maintainer | None recorded | Not counted |
| Score, public test lines | 917 of 1,485, from 889 of 1,439; 85 can’t be checked, from 62; 141 warn of more, from 165 | The same |
| Score, hidden test lines | 28 of 300 correct, from 29 after checkpoint 12’s changes; 174 lack something, from 178; 27 misread and 36 warn of more, both unchanged; 6 can’t be checked, from 5; and 39 read in full, from 40 | From 19 on the untouched seed |
| Entries left `unknown` | 18 more | 62 |
| `mayContain` items added on belief | 13 warnings in the breads, 8 items in the condiments, and those for malted milk powder | As `STATUS.md` has it |
| Items sent to the maintainer | Eight labels, all given (160, 164, 165, 169, 171, 172, 179, and 180); four wait | The same |
| Time and cost per batch | Breads about five hours, condiments about four, before review | Cost not measured |

**The hidden score isn’t a lost warning.** One line went from correct to unchecked. The cause is an entry that is `unknown` now: with its basis changed back on a trial copy, the counts are 29 and 5. So it is “a correct line that can no longer be checked” and no fall, except that `STATUS.md` can’t list a hidden line (question 3).

## Lessons

Seven lines are open, five of them misplaced under “Settled.”

- **Lines read in full, listed for Phase 3:** a check (change 3), since it was seen twice.
- **A label let through whose extra word names another food:** change 5.
- **Count the `unknown` entries before the write-up; give a survey no term that no recipe uses; run the change report as soon as an entry is written:** one line each (change 6).
- **“Imitation,” and the forgiven words:** stay open, for checkpoint 09’s change 7 and for Phase 3.

## The rules

- **A line read in full (broken).** Nothing compares a reason with today’s reading, and the exception for “several kinds of meal” is silent on snacks and on parts of names.
- **“Until its batch” (silent).** Add: “A batch isn’t done while a line kept for it has no entry, name, or new reason.”
- **One in five `unknown` (two readings).** The condiments are over it with new entries, 11 of 45, and under it without, 7 of 38.
- **The survey tool’s extra word.** Setting aside every label whose extra word names an entry would reach 1,616 of 25,129 counted labels, and 163 even when that word comes last. The ones read are nearly all the food itself in a flavor or a form, such as beef patties. Don’t; change 5 is narrower.
- **Optional allergens in a standard.** Gochujang stays `unknown`: a standard that makes soybeans optional doesn’t settle the soy that the entry holds for certain.
- **No change:** the twelve seed claims of `contains` above their surveys, which hide nothing, and “everything,” since the breads sold so warn of possible sesame.

## The plan

1. Changes 1 to 4, then the rows of “Open work” that only tighten.
2. Stocks and plant milks (29 entries), and then **the scheduled checkpoint, which is still held.** This one stands at 64 of Pantry’s 208 entries, and no earlier unscheduled checkpoint replaced a scheduled one.
3. Checkpoint 14 looks first at whether the lines above warn, and then at the hidden score.

## Questions for the maintainer

A yes to any of 1 to 4 lets through something that is stopped today. A yes to 5 needs a label, and a yes to 6 sets a threshold.

1. **May a line read in full keep a reason and no entry when its labels are several kinds of snack or candy, or when it is only part of a longer name?** Recommend yes: it covers 7 of the 25 lines, such as “corn sticks” and “butter eggs.”
2. **May several new dish and snack entries share one pull request and one label when everything they lose is on lines the change report makes up?** Recommend yes: in the trial, all the losses of eight such foods were on made-up lines.
3. **When a hidden line goes from correct to unchecked, may `STATUS.md` give only the count and the trial that shows why?** Recommend yes: naming the line or its entry would give the hidden set away.
4. **Should the one-in-five limit on `unknown` entries count only the seed entries of a batch?** Recommend yes: a new `unknown` entry adds a warning to a line that lacked one.
5. **Should tamari get its own entry, with soy for certain and wheat as possible?** Recommend yes: 2 of 21 labels declare wheat, both from one maker.
6. **Should a content that isn’t an allergen, such as honey, wine, or gelatin, become possible at the allergens’ level, 5% of labels from two makers?** Recommend yes: barbecue sauce lists honey on 20 of 212 labels and doesn’t say so.

## Changes proposed

None has been made. Each is its own pull request. **Changes 1 to 6 need only a separate reviewer, and 7 to 9 need the maintainer.**

1. `catalogue/`: crab soup with possible fish, and crab soup base with it.
2. `catalogue/`: the words “dip” and “dressing,” and the seven entries that cost nothing.
3. `tools/` and `tests/`: a check that fails when the app reads a line in full and its reason puts it on the list for Phase 3 or says that a word is left over.
4. `STATUS.md` and `tests/scan-lines.json`: rows for the four lines that have none, and truer reasons for mints and the stale ones.
5. `tools/survey.py`: mark an extra word that names an entry, and set “peas” aside after a food’s name. No survey on file counts such a label.
6. `docs/`: the line on “until its batch” and the lessons above.
7. `catalogue/`: the entries that lose something on made-up lines. They need the label.
8. `docs/`: the answers to questions 1 to 4 and 6.
9. `catalogue/`: tamari, with the label, if question 5 is answered yes.
