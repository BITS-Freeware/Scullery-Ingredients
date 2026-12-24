# Phase 1: Entries That Fail the Parent Test

**Proposed, and not yet approved.** [The roadmap](../ROADMAP.md#phase-1-review-the-seed) asks for this table before any seed entry changes: the maintainer approves it once, and later pull requests that follow it need no further approval for these moves. Nothing here has been carried out.

[moves.tsv](moves.tsv) lists 49 entries. Each sits under another ingredient today and fails the parent test: a recipe that asks for the parent isn’t satisfied by the entry. Of the 605 ingredients, 264 sit under another ingredient, and the other 215 pass.

## What the Moves Change

Every move was applied to a copy of the catalogue, alone and then all together, and the change report was run on the result.

- **One allergen warning is lost.** Plain `flour` stops warning that it may hold tree nuts, because almond flour was the only cause. That is the roadmap’s own example under rule 3. Almond flour keeps the warning itself.
- **No moved entry loses a warning,** as long as it gets the `contains` the table gives it.
- **One entry gains warnings.** Chili oil contains oil, so it may hold what plain oil may: peanuts, sesame, and tree nuts.
- **Each old parent stops being, possibly, the entry that left.** A line that names only “pork” no longer counts as possibly bacon. The report lists these as contents lost, and they are what the approval covers.
- **No new group is needed** beyond `alcohol`, which is approved already and arrives with the Drinks batch.

## How a Move Is Carried Out

- The entry gets the new parent and the `contains` in the table, in the batch for its group, with its `basis` and sources like any other entry.
- A `contains` marked “needs a source” isn’t named in the entry’s own name, so the batch finds its source: a standard, or a label survey that shows the class.
- **When that `contains` carries an allergen, the move waits for the source.** Tofu, tempeh, textured vegetable protein, and soy chorizo hold soy only through soybean. Roe, bonito flakes, and imitation crab hold fish only through fish. Without a source, such an entry stays where it is, and it is listed for the maintainer.
- When a `contains` that carries no allergen finds no source, the entry moves without it and loses only its old parent, as rule 3 allows on this approval.
- Entries under a moved entry go with it: prosciutto, serrano ham, and speck stay under ham, and lardon stays under bacon.

## Looked At and Left

These pass, some of them narrowly. The maintainer may rule otherwise on any of them.

- **A cut, a form, or a kind of the parent:** pumpkin under squash; dried porcini as a name of porcini; oxtail, veal, and roast beef under beef; half-and-half and whipped cream under cream; ghee under butter; Greek yogurt and labneh under yogurt; every cheese under cheese, American cheese and cottage cheese among them; coconut sugar under sugar; wild rice under rice; edamame under soybean; crushed and diced tomatoes under canned tomatoes; smoked paprika under paprika; sherry, marsala, and sparkling wine under wine.
- **Truly both,** as the roadmap says of chicken sausage: pork, chicken, and turkey sausage, the beef hot dog, and merguez each keep their meat as first parent and sausage as second. A hot dog is a sausage.
- **Kinds of pasta and bread:** egg noodles, gnocchi, tortellini, and ravioli under pasta, and every bread under bread, the bagel, the bun, and the croissant among them. Each holds wheat through that parent, and no entry for wheat exists to contain.
- **Kinds of oil, stock, and chocolate:** sesame, peanut, and walnut oil under oil, which is why plain oil warns of all three; dashi and clam juice under stock; milk and white chocolate under chocolate.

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
| the test lines that name it | How many test lines the app reads as this entry, with up to three of them |
| why it fails | The reason, in one line |
