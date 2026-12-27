# Phase 1: Entries That Fail the Parent Test

[The roadmap](../ROADMAP.md#phase-1-review-the-seed) asks for this table before any seed entry changes: the maintainer approves it once, and later pull requests that follow it need no further approval for these moves.

**How it is approved.** The `shrank` check treats the table as a loosening: a pull request that adds it, changes it, or removes it fails until the maintainer adds the label that the check’s report names. So the table is on `main` only as the maintainer approved it, and a change to any row needs the approval again. Nothing here is carried out by the table itself.

[moves.tsv](moves.tsv) lists 56 entries. Each sits under another ingredient today and fails the parent test: a recipe that asks for the parent isn’t satisfied by the entry. Of the 605 ingredients, 264 sit under another ingredient. The other 208 are left where they are, some of them narrowly (see “Looked At and Left”). A reviewer who didn’t write the table read the whole tree against it, and seven of the 56 are entries the reviewer added.

## What the Moves Change

Every move was applied to a copy of the catalogue, alone and then all together, and the change report was run on the result. One thing differs from the table there: the three rice wines were tried under `drink`, because the group `alcohol` doesn’t exist yet.

- **One allergen warning is lost.** Plain `flour` stops warning that it may hold tree nuts, because almond flour was the only cause. That is the roadmap’s own example under rule 3. Almond flour keeps the warning itself.
- **No moved entry loses a warning,** as long as it gets the `contains` and the class listing the table gives it.
- **One entry gains warnings.** Chili oil contains oil, so it may hold what plain oil may: peanuts, sesame, and tree nuts.
- **Each old parent stops being, possibly, the entry that left.** A line that names only “pork” no longer counts as possibly bacon. The same holds for every entry that may be or may contain that parent: sausage, stock, and gelatin are among the 99 entries that lose such a “may be” and nothing else. The report lists these as contents lost, and they are what the approval covers.
- **No new group is needed** beyond `alcohol`, which is approved already and arrives with the Drinks batch. It was approved as a second parent of wine, beer, and spirits. As the first parent of rice wine, mirin, and sake it is new here.
- **A name stops covering what left it.** Whoever avoids flour by name no longer matches semolina or rye flour, and whoever avoids wine by name no longer matches rice wine, mirin, or sake. Each is matched by its own name and its new parent.
- **Some aisles would change,** because an entry takes its aisle from its first parent: tomato paste and tomato sauce would leave the canned goods, and the eight flours would join the baking aisle. Each batch sets `aisle` on a moved entry wherever the move would otherwise change it for the worse.

## How a Move Is Carried Out

- The entry gets the new parent, the `contains`, and the class listing in the table, in the batch for its group, with its `basis` and sources like any other entry.
- A `contains` or a listing marked “needs a source” isn’t backed by the entry’s own name, so the batch finds its source: a standard, or a label survey that shows the class.
- **No move goes ahead without that source.** Until it is found, the entry stays where it is and is listed for the maintainer. Otherwise tofu would lose soy, roe would lose fish, a croissant would lose wheat, and ham would stop holding pork, with everything under it or made with it.
- An entry whose table row gives no `contains` loses its old parent and nothing else: semolina, rye flour, buckwheat flour, and masa harina stop counting as plain flour. That is what rule 3 allows on this approval.
- Entries under a moved entry go with it: prosciutto, serrano ham, and speck stay under ham, and lardon stays under bacon.
- What else a moved food holds is its batch’s work, and not this table’s: a survey for chili oil, mortadella, marinara sauce, and soy chorizo, the wheat that the style guide says rice wine may hold, and `tomato` as a `contains` of canned tomatoes.

## Conditions on the Approval

The maintainer asked for a second assessment of the table before approving it. It applied all 56 moves to a copy and read every name and every test line with the app’s reader, before and after. It found the same single allergen warning lost, and it set three conditions, which the maintainer had added here on 2026-12-24. They add warnings and take none away, and they change no row.

1. **Flour blends come before almond flour moves.** The app’s reader reads “gluten-free flour,” “grain-free flour blend,” “paleo flour,” and “keto flour” as plain flour, with the other words left over. So each warns of tree nuts today only because plain flour does, and each would stop when almond flour leaves, though such blends are often made with almond flour. The change report can’t see this, because the approval covers flour’s loss. Almond flour therefore stays under flour until all of this is on `main`:
   - an entry for flour blends sold this way, under a group and not under flour, that reads those lines and may hold tree nuts, on a label survey like any other made food;
   - test lines for those names that must keep warning of tree nuts, so that the `reader` check holds them from then on.

   If the survey can’t be made, almond flour stays where it is and is listed for the maintainer.
2. **Chili oil and rice wine move with a warning each.** “Chili crisp” is a name of chili oil, and “Shaoxing wine” is a name of rice wine. Neither warns of anything today, and the test lines already record soy and wheat as lacking. Chili oil moves only together with a survey that settles soy, and rice wine only together with the source for the wheat it may hold. Until that source is found, the entry stays where it is.
3. **Sesame oil and walnut oil must still move.** Both fail the parent test, and the Phase 1 gate allows no entry that does. They can move with no warning lost if plain oil itself says that it may hold sesame and tree nuts. That is a change to this table, so it needs the maintainer’s approval again, and it comes as its own pull request before the gate.

## Looked At and Left

These stay. The reviewer would move some of them, and the maintainer may rule otherwise on any.

- **Kept for now because moving would cost a warning:** sesame oil and walnut oil under oil. A recipe that asks for oil isn’t satisfied by toasted sesame oil, but while it sits there, plain oil warns of sesame, tree nuts, and peanuts. Moving either is a loosening for the maintainer to choose, and the third condition above says how both move before the gate.
- **A cut, a form, or a kind of the parent:** pumpkin under squash; dried porcini as a name of porcini; oxtail, veal, and roast beef under beef; nduja under pork sausage; half-and-half under cream; ghee under butter; Greek yogurt and labneh under yogurt; every cheese under cheese, with American cheese, cottage cheese, and mascarpone among them; brown sugar and coconut sugar under sugar; self-rising flour under flour; wild rice under rice; edamame under soybean; crushed and diced tomatoes under canned tomatoes; balsamic vinegar under vinegar; smoked paprika under paprika; sherry, marsala, and sparkling wine under wine, since all three are grape wines.
- **Truly both,** as the roadmap says of chicken sausage: pork, chicken, and turkey sausage, the beef hot dog, and merguez each keep their meat as first parent and sausage as second. A hot dog is a sausage.
  - 2026-12-27: the maintainer’s answer to checkpoint 06’s third question replaces this for four of them. Chicken, turkey, and pork sausage sit under sausage alone, and beef hot dog under hot dog alone, each containing its meat, because a recipe that asks for the meat isn’t satisfied by the sausage. Merguez is left as it was.
- **Kinds of pasta and bread:** egg noodles and gnocchi under pasta, and every bread but the croissant under bread, the bagel and the bun among them.
- **Kinds of stock and chocolate:** dashi under stock, and milk chocolate under chocolate.
- **A name, and not the entry:** anchovy stays under fish. “Anchovy paste” is one of its names today, and whether the paste becomes an entry of its own is for the seafood batch.

## The Columns

| Column | Meaning |
| --- | --- |
| entry | The entry’s ID |
| parent now | Its first parent in the seed |
| new parent | The group it moves under |
| second parents | Its `alsoUnder`, which no move changes |
| what it stops holding | What it no longer certainly is or holds, by ID. “Nothing” means the `contains` keeps the old parent |
| each warning the old parent loses | Every allergen warning any other ingredient loses |
| the new contains | Its `contains` after the move |
| allergen classes that list it | Classes whose `nodes` must name the entry itself, because the old parent was what gave it the class |
| the test lines that name it | How many test lines the app reads as this entry, with up to three of them |
| why it fails | The reason, in one line |
