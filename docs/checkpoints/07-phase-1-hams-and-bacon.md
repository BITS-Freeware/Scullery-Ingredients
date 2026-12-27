# Checkpoint 07: Phase 1, after hams, bacon, and deli meats

- **Date:** 2026-12-27
- **Covers:** the pull requests merged since checkpoint 06 (103, 104, 105, and 108), at commit 491a5c8. The draw reaches back to checkpoint 05, since 06 made none.
- **Held because:** two events in the fifth batch. “Pork skins” and “bacon bits” hid an allergen, and 6 of its 16 entries are `unknown`. The draw of 30 entries was also owed.

## Verdict

**The entries are mostly sound, but the search for hiding names is not.** All 74 surveys on file give the same result when run again, and the six `unknown` entries are right. Two more names that a cook buys hide an allergen on `main` today: “chicken tenders” and “chicken strips.” “Hot links” reads as nothing and looks read. All three got through the same gaps as the two that called this checkpoint. The fix for tenders and strips comes before any other work.

## How the two got through

Neither came in with the batch. Both were in the starting data, and the batch found them.

- **“Bacon bits”** was a name of bacon in the seed. The rules “Read every name of a `whole` entry” and “Read lines for the made foods named after a `whole` entry” stop at `whole`, and bacon is a made food. The bacon survey couldn’t show it: “bacon bits” wasn’t among its nine terms, though it was a name of the entry.
- **“Pork skins”** was no entry’s name. The app skips words for a shape or a cut, such as “skin,” “strip,” and “stick,” so the line read in full as pork. A line read in full looks checked.
- **What would have caught both sooner:** a scan of the label data for each entry’s names, with one more word after them or none. It keeps each line that is read in full and lacks a class its labels show. This checkpoint ran one over the names in `meat.json` in about a minute. It lists 60 phrases, dishes among them. “Pork skins,” “bacon bits,” “beef sticks,” “chicken tenders,” and “chicken strips” are all there. The labels and the names were the same before the fourth batch, so it would have found them then.
- **A quiet list.** The check on survey terms did flag “pork skins.” Its 17 terms then went into `tests/survey-terms.json`, which ends the warning. That list now excuses 30 terms, and nothing says which of them hide an allergen.

## Audit of the sample

The first pool is the 49 entries that gained a basis since commit 3c67fdb: the 37 made meats and 12 others. The second is the other 151 with a basis. The draws are `random.Random(7).sample(sorted(ids), 20)` and the same with 10. About 260 lines were read with the app’s reader, three or more for nearly every entry. Doubtful ones were checked against the labels.

| Entry | Result |
| --- | --- |
| `chicken-sausage` | **Fault.** 18 of 48 labels, from 14 makers, list a pork casing, and the entry doesn’t warn of pork. The style guide’s example 7 asks for it |
| `capicola` | **Fault.** “Capocollo,” a term of its own survey, reads as nothing, with the word left over |
| `pork-rind` | “Pork skins” is known. Pull request 109 fixes it |
| `beef-hot-dog` | “Beef frankfurters” and “beef wieners” give no soy warning. Known since batch 4. Pull request 101 fixes both |
| `sausage` | “Hot links” reads as nothing, with nothing left over (below) |
| `prosciutto` | No fault. Its 2 milk labels are packs with cheese |
| `canadian-bacon`, `lardon`, `linguica`, `speck` | `unknown`, rightly |
| `beef-salami`, `bologna`, `bratwurst`, `hot-dog`, `pepperoni`, `creamed-spinach`, `kale-chip`, `mashed-potato`, `onion-ring`, `sweet-potato-fry` | No fault. Flavored and shaped kinds keep the entry’s warnings |
| `bell-pepper`, `blackberry`, `broccoli`, `cake-flour`, `coconut-flour`, `mango`, `parsley`, `plum-tomato`, `swiss-chard`, `yukon-gold-potato` (earlier) | No fault |

**Found outside the draw.** Counts are the survey tool’s, unless marked.

| Line | Reads as | Labels show |
| --- | --- | --- |
| “Chicken tenders” | Chicken breast, in full, no warning | 8 labels from 8 makers: wheat on 6, soy on 2, and milk on 1 |
| “Chicken strips” | Chicken, in full, no warning | 27 labels from 14 makers: wheat on 15, milk on 6, egg on 4, and soy on 3 |
| “Hot links” | Nothing, and nothing left over | The tool counts too few. By description, 19 labels from 15 makers: milk on 8 and soy on 5 |

- **The first two hide an allergen.** “Chicken tender” is a seed name of chicken breast, and its test line expects no allergen. That line is wrong. Correcting it asks for more, not less.
- **“Hot links”** breaks the gate’s rule that no line reads as nothing unless the maintainer lists it. Batch 4 saw its milk and filed it for Phase 3.
- **Turkey sausage** has the same fault as chicken sausage: 5 of 30 labels list a pork casing, and 6 a beef one.
- **Leads for the plain cuts, not findings:** chicken wings (wheat and soy on 4 of 15 each, several of them flavored), beef patties (soy on 6 of 54, and the line leaves a word over), and chicken tenderloins (wheat on 6 of 15 from 2 makers, on packs of the breaded kind). Rotisserie chicken (10 labels) and deli turkey (136) show nothing to declare.

## The six `unknown` entries

They are right. Serrano ham (5 labels), Canadian bacon (8), and salt pork (6) have thin surveys that declare nothing, and a thin survey never clears a food. Speck has 2 labels, guanciale has 1, and lardons have none. The count over one in five comes from the kind of food, not from the work.

- **Canadian bacon** needs 2 more labels, and salt pork needs 4. A newer download may bring them.
- **Lardons** are bacon cut into strips. The rules have no way for a plain cut of a surveyed food to use its survey (question 2).
- **Speck, guanciale, and serrano ham** are imported or niche. A European specification says what a protected name requires. It doesn’t say what every US pack under that name holds (question 3).

## Counts

| Measure | Since the last checkpoint | In all |
| --- | --- | --- |
| Entries changed | 16 | 184 of 605 seed entries reviewed; 200 entries state a basis, `unknown` included |
| Faults caught by a check | 4 names: “chicharrones,” “cracklins,” “lunchmeat,” and “pork skins” | Not counted |
| Faults caught by the reviewer | Roast beef’s narrow terms, and names for bacon bits | Not counted |
| Faults caught by the maintainer | None | Not counted |
| Score, public test lines | 715 of 1,250, from 719 of 1,248; 17 can’t be checked. No fall, since no line lost a warning | The same |
| Score, hidden test lines | Not scored | 19 of 300 on the untouched seed |
| Entries left `unknown` | 6 | 13 |
| `mayContain` items added on belief | Milk for deli meat. Turkey bacon’s soy stays | 14 classes over 11 entries |
| Items sent to the maintainer | 5 pull requests wait for the label: 100, 101, 106, 107, and 109 | Those, and earlier reports’ |
| Time and cost per batch | Batch 5: 20 minutes from opening to merge. Writing time and dollars not measured | As `STATUS.md` has it |

Surveys on file: 74. The checker gives 0 errors, 510 known faults, and 68 warnings. All 276 tests pass.

## Lessons

| Open lines | Become |
| --- | --- |
| Flavored kinds under a plain name; one kind drawn by the terms; terms too narrow for one maker’s result | Dropped as notes. Rule T covers them, and it found the pork rinds’ milk. Change 5 adds that each name of the entry is a term |
| Another food counted as the food (cheese packs, a meatless loaf); a term that lets its own words through | Dropped. “Read the samples of every survey” caught each. A single word such as “provolone” or “style” can’t be ruled out safely for every food |
| Left-out list matches inside words | Change 6 |
| Three names read as nothing, and one as its parent | Change 4 |
| Hyphened foods; plurals; short names; names that take a word; a preparation word or a number in a name | Still owed: change 6 of checkpoint 06, one worked example. Change 7 here |
| A precaution that ends at a comma swallows the list after it | Stays open. Up to 17 labels, and any fix is run over every label |
| A `whole` entry under a `whole` parent gets no warning | Change 5: the checker lists each for the reviewer |
| A hiding line left as an open question; work while a fix waits; the made-food pass; tests drawn from labels | Dropped. Checkpoint 06’s answers, rule U, and pull request 104 settle them |
| A merge before its review; new names that count as loosenings | Dropped, as checkpoint 06 said |
| Older lines with no fate: a rule needs its check; a change in basis is reported; a table is guarded; a standard names its section; an entry under an `unknown` one | Dropped. Each is in the roadmap or a check now |

## The rules

- **Broken.** The style guide’s rule on restating a parent’s `mayContain`: chicken sausage and turkey sausage list no other meat (change 3).
- **In the way.** A name that hides an allergen needs the label when it leaves a general parent, so five fixes wait at once. The label is right. Sending such names together would cost the maintainer less.
- **Silent on made foods.** Proposed: “Read every name of an entry, `whole` or not,” and “Read lines for the made foods named after any entry.”
- **Silent on skipped words.** Proposed: “Before a batch, scan the label data for its entries’ names, with one more word after them and without. Give each line that is read in full and warns of less than its labels an entry, a name, or a reason.”
- **Silent on excused terms.** Proposed: “A reason in `tests/survey-terms.json` says whether the line hides an allergen, and `STATUS.md` counts those that do.”

## The plan

1. **First, the fix for chicken tenders and strips** (change 1). Until it is written, reviewed, and green, nothing else is written.
2. **Then changes 2 to 5,** since the next batch rests on the scan.
3. **Batch 6, the plain cuts (34 entries), in one pull request.** Most are `whole`, so few should be `unknown`. The risk is in the names: read all of them, and survey wings, patties, cutlets, and canned chicken before calling any plain.
4. **Seafood (34) after it.** Run the scan first, then survey fish sticks, imitation crab, and smoked or cured fish. Expect many `unknown` entries among the imported ones.

The next checkpoint is due after seafood. It should look first at what the scan missed, then at fish the label tool can’t name.

## Questions for the maintainer

1. **Should “chicken tenders” and “chicken strips” warn of possible wheat, milk, egg, and soy, even when a cook means raw chicken?** *Yes* gives them an entry of their own that contains chicken. A cook who slices raw chicken sees a warning that doesn’t apply. *No* leaves the frozen, breaded kind hidden. **Recommend yes.** The pull request still needs the label.
2. **May a plain cut of a surveyed food rest on that food’s survey?** *Yes* lets lardons use bacon’s 330 labels, when the cut sits under the food and nothing is added. *No* leaves them `unknown`. **Recommend yes.**
3. **Should European product specifications join the allowed sources?** *Yes* could settle a few hams, by what the name requires. *No* leaves them `unknown` until labels come. **Recommend no.** The app will mark those lines as unchecked, which is true.
4. **Should the label tool stop reading “soy bean oil” and six like it as an allergen?** This is change 4 of checkpoint 06, not yet made. It ends false warnings in the counts, and no survey on file rests on one. It also drops words, which is the dangerous kind of change. **Recommend no,** until a survey turns on one.

## Changes proposed

Each is its own pull request. None has been made.

1. `catalogue/` and `tests/lines/`: an entry for breaded chicken tenders and strips, the seed’s name taken off chicken breast, and the test line corrected. Needs the maintainer.
2. `catalogue/`: an entry for hot links, and a test line. It takes no line from another entry. May merge after review if `shrank` lists nothing.
3. `catalogue/`: possible pork for chicken sausage, possible pork and beef for turkey sausage, and “capocollo” as a name of capicola. It only adds. It goes after pull request 107, which edits the same entries.
4. `tools/`: the scan, with tests that hold the five names above, and the three proposed rules in `docs/ROADMAP.md`. May merge after review.
5. `tools/check.py`: warn when a name of a surveyed entry isn’t among its survey’s terms (113 of 336 names today, over 21 entries), and list each `whole` entry under a `whole` parent. May merge after review.
6. `tools/survey.py`: match whole words in the list of labels left out. May merge after review.
7. `docs/STYLE.md` and `docs/LESSONS.md`: the example on names, and the settled lines. May merge after review.
8. What the answers to questions 2 to 4 call for. Needs the maintainer.
