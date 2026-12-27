# Checkpoint 10: Phase 1, the survey tool

- **Date:** 2026-12-27
- **Covers:** `tools/survey.py` and the 92 surveys on file, at commit 1215ef4. Also the 57 surveys drawn up for Dairy and Eggs, which aren’t on file, and a proposed fix to the tool, which isn’t merged. Pull requests 132 and 137 were merged since checkpoint 09. They were reviewed on their own and aren’t reviewed again here.
- **Held because:** two events. A tool gave a wrong answer that its tests didn’t catch: a survey of buttermilk counted packs of waffles. And the same kind of fault turned up in two batches: the sixth batch’s survey counted wing sauces as buffalo wings (checkpoint 08).

## Verdict

**No survey on file gives a wrong allergen result because it counted another food, so no merged entry has to change for it.** The fault does reach the files: 18 of the 92 surveys counted 64 such labels. Most are harmless, but semolina’s survey is mostly pasta, and half of corned beef’s is hash. The proposed fix is right for dairy and too narrow for what is on file. Add the words below and have the tool print the extra words it let through. Dairy and Eggs may go on after that. One allergen turned up on the way: “grana padano” is a name of parmesan, and all 4 labels counted for it declare egg.

## Audit of the tool

This takes the place of the usual draw of 30 entries, as checkpoint 06 did for the label tool. For every counted label, a script listed the words beyond the terms that aren’t a size, a brand, or a plain descriptor. Those lists were read for all 149 surveys, and the descriptions behind each word that could name another food. The script’s own counts match all 92 files and all 57 dairy surveys exactly. Which words name another food is a judgment.

**On file.** Labels for another food, or for a made food named after the term:

| Survey | Counted | Without them |
| --- | --- | --- |
| `semolina` | 9 of 14 are pasta shapes (2308445, 2387642, 2401603, 2438688, 2495616, 2627996, 2627997, 2653006, 2679676) | **The kind changes, from full to thin:** 7 labels from 5 makers, all with wheat. Still “contains wheat” |
| `corned-beef` | 15 of 30 are hash, and none declares a class | 21 labels from 17 makers, since the deli aisle then counts. Milk on 1 (2388629), still nothing to declare |
| `creamed-spinach` | 3 of 12 are spinach with kale (2410974, 2461265, 2483300) | Still full, with milk, wheat, and soy as before. A casserole then enters and brings egg (2501365), and it is another food too |
| `sun-dried-tomato` | 6 of 27: bruschetta and a spread | The same. Its one label with milk and tree nuts was a bruschetta (2399544) |
| `prosciutto`, `pepperoni` | 2 of 38 and 1 of 65 are rolled with cheese | The same, with no milk left on either |
| `olive`, `roasted-red-pepper` | 6 of 360 and 5 of 59: stuffed olives, tapenade, bruschetta, ajvar, and a spread | The same |
| Ten more | 3 each for `meatball` and `sugar`; 2 each for `chorizo`, `smoked-salmon`, and `honey`; and 1 each for `salami`, `dried-cranberry`, `maple-syrup`, `molasses`, and `coconut-sugar` | The same |

**Corned beef is close.** With the hash out, two fewer plain labels would leave 19. In a survey that small, one label with milk adds the warning. **Semolina’s wheat stands.** Two of the 7 labels left are in the pasta aisle and may be pasta too. The other 5, from 3 makers, all declare wheat.

**The proposed fix.** It adds ten words, such as “waffle,” “spread,” and “candy.”

- All 92 surveys run again with no difference from the files on its branch, and its 300 tests pass. Four surveys lose one label each, and no result changes. It rules out one label for the food itself: 2393160, “horseradish sauce & spread.” “Ball” and “log” were rightly left out, since mozzarella and goat cheese are sold as both.
- It doesn’t reach the pasta, the hash, the bruschetta, or the tapenade.

**Other rules, tried on all 149 surveys:**

| Rule | On file: labels lost, results changed | Dairy and eggs: labels lost, results changed |
| --- | --- | --- |
| The proposed fix | 4, none | 121, 4 |
| No extra word at all | 1,708, 17 | 4,097, 14 |
| The fix, and a word after the term rules a label out unless it is a known form, such as “sliced” | 128, 1 | 251, 5 |
| **A longer list, most of it read only after the term** | 40, 1 (semolina) | 122, 4 |

- **No extra word** makes sugar, cake flour, masa harina, and turkey pepperoni thin, and loses real warnings. **The word after the term** needs a long list of forms, and still drops kinds of salami and chorizo. It costs andouille its milk warning by dropping a real sausage (2463368). It also misses “semolina, rigatoni,” because of the comma.
- **The longer list is recommended.** The tool already reads “sauce,” “paste,” and “seasoning” only after a term, up to a comma, “&,” or “with.” The new words go there, so “horseradish sauce & spread” stays. A list will always miss a word, so the tool must also show what it let through. A trial that dropped one extra word at a time flagged 20 of the 149 surveys whose result that word decides, buttermilk, corned beef, creamed spinach, brie, and dulce de leche among them. It misses semolina, where each shape is a different word, so the plain list has to be printed as well.

**Dairy and eggs.** 21 of the 57 surveys hold such labels. With the fix, buttermilk goes from 145 labels to 103 from 49 makers, and shows milk alone.

| Survey | What it counted | Without them |
| --- | --- | --- |
| `buttermilk` | 42 waffles, all the egg and soy, and 42 of the 43 with wheat | Milk alone |
| `egg-yolk` | 2 nougats, its only labels | No survey |
| `dulce-de-leche` | 4 lollipops, then 1 mochi ice cream (2338103) that the fix lets in | 2 labels from 1 maker, so no survey |
| `brie` | 1 with a topping | Tree nuts go; still thin, with milk |
| `cheese` | 5 spreads, 7 pimento cheeses, and 3 fondues | The same. Egg falls from 9 of 760 to 1 of 745 |
| `cheddar` | 19 “cheddar style,” 9 of them with no milk; 7 spreads; and 5 cheese balls | The same |
| `mozzarella`, `gouda`, `monterey-jack`, `swiss-cheese`, `provolone`, `parmesan` | 8, 6, 3, 3, 2, and 6 “style” labels, 11 of them with no milk; also 2 gouda balls or logs with tree nuts | The same |
| `yogurt` | 3 almondmilk, 6 coconut, and 1 oat; 9 have no milk | The same: milk on 306 of 308 |
| `cream-cheese`, `american-cheese`, `blue-cheese` | 44, 3, and 2 spreads, and 1 frosting | The same |
| `milk`, `egg`, `butter`, `ice-cream`, `milk-powder` | 2 coconut milks, 1 egg replacer, 3 blends or balls, 7 cones and rolls, and 3 drinks or soy milk | The same |

**Classes beyond milk or egg that stand,** once those labels are out:

- **American cheese, soy:** 12 of 61 labels from 7 makers. The 12 were read, and each lists soy lecithin. It may contain soy.
- **Milk powder, soy:** 8 of 56, all soy lecithin in dry whole milk, from 2 makers. Seven are one maker’s, so record 2491279 decides it. Nonfat dry milk needs a survey of its own.
- **Ice cream:** egg on 63 of 328, soy on 38, and wheat on 21, all over the line.
- **Cotija, soy:** 1 of 8 (2595227), in a thin survey, where any label counts. **Queso fresco, soy:** 6 of 35, all one maker’s, so not shown. Widen the terms before believing either.
- **Parmesan, egg:** 5 of 312, under the line. **It hides in the name:** 4 of the 5 are grana padano, and those are all 4 of its counted labels, from 4 makers. A fifth, left out for its other words, declares egg as well. The four list egg lysozyme, a preservative.
- **Pimento cheese, egg:** 5 of 5 labels with that name, from 5 makers. No entry has the name.

## Counts

| Measure | Since the last checkpoint | In all |
| --- | --- | --- |
| Entries changed | 33 seed entries gained warnings (137) | 252 of 605 seed entries reviewed |
| Faults caught by a check | None in the surveys | Not counted |
| Faults caught by the writer or a reviewer | The waffles, by reading labels | The same kind four times: tortillas, prosciutto with cheese, wing sauces, and waffles |
| Score, public test lines | 764 of 1,288; 29 can’t be checked | The same |
| Score, hidden test lines | Not scored | 19 of 300 on the untouched seed |
| Entries left `unknown`, warnings on belief, items sent to the maintainer, and time and cost | Not counted again | As `STATUS.md` has it |

The checker gives 0 errors, 442 known faults, and 97 warnings, and all 299 tests pass on `main`.

## Lessons

- **A note was dropped that should have stayed.** Checkpoint 07 dropped the note on prosciutto with cheese, since reading had caught it. By then tortillas had been the same fault. “A fault seen twice never stays a note” asked for more. It becomes changes 1 and 2.
- **Dropping labels can add others.** Taking out the hash brought the deli aisle back, and taking out the kale brought in a casserole. Run a survey again. Don’t subtract from its counts.
- The open lines in `docs/LESSONS.md` don’t touch this fault, and wait for the next scheduled checkpoint.

## The rules

- **“Read the labels behind a number” worked,** and caught the waffles. It is silent on labels that declare nothing or only what is expected, so the hash and the pasta passed. Proposed addition: “Read the list of extra words the tool prints for every survey, and give a reason for each word that could name another food.”
- **“Labels that count”** gets one more sentence: “A word that names a food made with this one, such as ‘waffles’ or ‘hash,’ rules a label out when it follows the name.” The thresholds stay.

## The plan

1. Merge the survey tool’s changes, and then run the dairy and egg surveys again. No number from the old run goes into an entry.
2. Fix grana padano before the batch. It is a warning that only grows.
3. In the batch, survey pimento cheese, cheese spreads, and dry whole milk as foods of their own, and give dulce de leche and egg yolk wider terms.
4. The next checkpoint stays due after Nuts and Seeds. It should look first at the lists of extra words.

## Questions for the maintainer

None. No change below loosens an allergen, moves a threshold, or adds a kind of field.

## Changes proposed

Each is its own pull request. None has been made. None needs the maintainer, if the change report finds no loosening.

1. `tools/survey.py`, its tests, and `evidence/`: the proposed fix, with these words read only after a term: waffle, biscuit, muffin, spread, nougat, lollipop, candy, replacer, cone, hash, bruschetta, tapenade, terrine, casserole, frosting, and mochi. “Topping” and the pasta shapes count anywhere. Tests hold “corned beef hash,” “semolina, rigatoni,” and “horseradish sauce & spread.” In the trial, seven surveys on file change their counts, and only semolina changes its kind.
2. `tools/survey.py`: under each result, print every extra word it let through with its count, and mark a word whose labels decide the result.
3. `catalogue/`: parmesan may contain egg, for the name “grana padano,” with its thin survey on file. A separate entry can follow in the batch.
4. `docs/ROADMAP.md`: the two sentences above.
5. `STATUS.md`: semolina’s “14 of 14” and corned beef’s “30 from 21” once change 1 is in. Correct these now: roast beef is given as 32 labels from 20 makers with soy on 1, and its file has 13 from 10 with none, so file the wider survey or correct the note. Whole wheat flour is given as a thin survey of 7 labels, and its file has 34 from 23. The line on checkpoints still says that the next is due after seafood.
