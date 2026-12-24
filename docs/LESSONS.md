# Lessons

Things learned along the way that aren’t rules yet, one dated line each: what happened, and what would have prevented it. Nothing here is a rule. Each checkpoint works through the open lines and turns each into a proposed rule, a check, or an example, or drops it with a reason (see “Checkpoints” in [ROADMAP.md](ROADMAP.md)).

## Open

- 2026-12-23: A figure written from memory was wrong. The roadmap said the weight data had few can weights, and the file has about 230. Check every figure against the source file before it goes into a rule.
- 2026-12-23: Two survey thresholds set before any data was read were wrong: “every label” for `contains` and “two makers” for `mayContain`. Try a threshold on real data before writing it down.
- 2026-12-23: The pilot’s first survey script had a fault that only a reading of single labels showed. A total that looks plausible proves nothing, so read some of the records behind every count.
- 2026-12-23: The roadmap says a plain parent may hold whatever sits under it. The app looks only for a class’s own entries under the parent, so plain “bread” gives no egg or milk warning though brioche, under it, contains both. Bread, pasta, and fish are affected in the seed. A test written from the roadmap’s sentence found it. A check that compares each parent with its children would catch every case.
- 2026-12-23: The roadmap named three kinds of fault in the untouched seed, and the checker found five: 77 claims with no source and 9 substitution notes besides. The list was written before the checker existed. Count with the tool before writing a number into a rule.
- 2026-12-23: A list of known faults keyed by entry and rule would have let a new unsourced `contains` hide behind an old one on the same entry. Each fault now names the part of the entry it covers. Ask of every allowance what else it lets through.
- 2026-12-23: A substitution note is read for names as a line is, so “baking that creams butter” reads as cream. The rule can’t tell a verb from an ingredient. Notes that trip it are reworded, which the roadmap asks for in any case.
- 2026-12-23: The plural warning fires on words nobody writes in the plural, such as “couscouses” and “tofus”, 22 times in the seed. A warning that is mostly noise stops being read. Decide at the first checkpoint whether mass nouns need a way to say so.
- 2026-12-23: The first review found that a rule about `unknown` entries was skipped for every entry with no basis, which was all 605. A rule placed after an early exit ran for none of the data it was written for. Run each new rule against the real catalogue with a planted fault, not only against the fixture.
- 2026-12-23: Checks that compare an entry with its evidence worked on the source files, where an `unknown` child still lent its parent a warning. The app sees only what is built. Work out anything the app will act on from the built entries.
- 2026-12-23: The second review found that an entry left out of the build doesn’t always leave its line unread. With soy milk left out, “soy milk” reads as milk, and the soy warning is gone. The roadmap says an `unknown` entry’s line stays unread, which holds only when no other name matches inside it. The checker now reads each left-out name against the built names.
- 2026-12-23: The app refuses an alias that is the entry’s own ID, so an entry whose name is its ID, such as milk, can’t take a new name and keep the old one as an alias. If Phase 1 needs such a rename, it needs the maintainer.
- 2026-12-23: Two reviews in a row found ways past the checker that the writer’s own examples missed, eleven in all. A broken example proves a rule fires on the case its writer thought of. Have the reviewer attack every new rule before it is relied on, and keep each attack as a broken example.
- 2026-12-24: The roadmap has the maintainer approve a loosening on the pull request. GitHub doesn’t let a pull request’s author approve it, and anyone can write a line in the description of their own pull request. The approval became a label that names a fingerprint of the list. Ask of every approval who else could give it, and whether it still means the same after the next push.
- 2026-12-24: The change report counts a more exact name as a loosening, because it rules out what the broader reading might have been: “egg bread” as brioche no longer may be a bagel. That follows the roadmap, and it will be listed for nearly every new entry in Phase 3. A list that is always long stops being read. Weigh at a checkpoint whether a narrowing within one parent needs the same approval as a lost allergen.
- 2026-12-24: A check that runs the pull request’s own copy of a tool lets the pull request change the judge. `shrank` runs `main`’s copy of the report. `validate` still runs the pull request’s own checker, so a change to `tools/` is something the reviewer reads line by line.

## Settled

- 2026-12-23: A “Contains” note inside parentheses belongs to one ingredient, not to the whole label. Reading it as the label’s statement hid egg in three mayonnaise labels. Now in the roadmap: a statement adds to the ingredient list and never replaces it.
- 2026-12-23: A food’s name also matches flavored products and stand-ins, such as a za’atar snack or a vegan fish sauce. Now in the roadmap: a label counts only with at most one extra word and in the food’s usual store categories.
- 2026-12-23: Labels for imported foods are few, and a red curry paste survey found no shrimp. Now in the roadmap: a thin survey can add a warning and can never clear a food.
