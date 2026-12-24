# Scullery Ingredient Catalogue: roadmap for the initial work

Turn Scullery’s built-in list of 605 ingredients into a public, sourced catalogue of about 2,000, where every ingredient has its names, family, store aisle, allergens, and (where it matters) weights. This page stands alone: everything the work needs is here or in the public repository.

## The job

Build the catalogue as reviewed data files in a public repository, `BITS-Freeware/Scullery-Ingredients`, with the checks that keep it correct and a build that turns it into the files the Scullery app ships.

Scullery is a recipe manager for iPhone, iPad, and Mac. It reads each ingredient line of a recipe, finds the ingredients in it, and uses what it knows about them to match the pantry, sort shopping lists, convert cups to grams, warn about allergens, and answer filters such as “no pork.” A wrong entry can hide an allergen from someone, so correctness comes before size.

**Done means:**

1. Every ingredient in the starting data has been reviewed, and its known faults are fixed.
2. The catalogue holds about 2,000 ingredients. That is a guide, not a quota: stop earlier when the coverage gate passes and new entries stop being useful.
3. At least 98% of a test set of ingredient lines, kept from whoever writes the entries, reads correctly.
4. Every weight and every allergen claim names its source.
5. The first release is built, checked with the app’s own reader, and ready for the app to adopt.

**Not part of this work:** nutrition figures, prices, shelf life, photos, branded products, health advice, translations, the website, and any change to the app. The Scullery project does the app and the website.

## What exists today

The starting data is in [`seed/`](../seed). It is original data, written for the app.

| Seed file | What it holds |
| --- | --- |
| `ingredient-taxonomy.json` | 605 ingredients and 35 groups in one tree, with 850 other names. 54 entries say what they contain, and 50 what they may contain. |
| `allergen-table.json` | The nine major US allergens, each mapped to ingredients in the tree |
| `densities.json` | Grams per milliliter for 63 names, with no sources |
| `substitutions.json` | 28 swaps, each with a one-sentence note |

**Known faults to fix:**

- **Some things sit under a parent they can’t stand in for.** Almond flour is under flour, so a pantry with only almond flour “has” the flour a cake asks for. Rice flour, coconut flour, tofu (under soybean), and bonito flakes (under fish) have the same fault. Expect more.
- **Some weights are wrong or missing.** Sweetened condensed milk is weighed as plain milk, 244 g a cup, where the USDA gives [306 g](https://fdc.nal.usda.gov/download-datasets/) (SR Legacy, food 171275). Plain “flour” and “sugar” have no weight at all.
- **Everyday items are missing.** MSG, gochugaru, liquid aminos, bone marrow, and sazón read as nothing. One such required line keeps the app from checking the whole recipe for any “leave out” filter.
- **A shop name can mislead.** “Everything bagel seasoning” reads as a bagel.

## Rules that never bend

1. **An ID is permanent.** People’s saved filters and dietary needs store IDs. Never delete, rename, or reuse one, and never change what one means. An entry that turns out wrong is retired and names its replacement.
2. **The parent test.** Put B under A only when a recipe that asks for A is satisfied by B. Chicken thighs pass under chicken; almond flour fails under flour. When it fails, use a group as the parent, and say what the item contains.
3. **Never loosen an allergen quietly.** A change that makes any ingredient stop holding, or stop possibly holding, an allergen or another ingredient needs a cited source and the maintainer’s approval. Moving an entry to a new parent counts, because it can lose what the old parent passed down.
4. **When unsure, say “may contain.”** Use `contains` for what the item always holds, and `mayContain` for what common versions hold. Never write that anything is safe or free from an allergen.
5. **Memory is not a source.** An allergen claim or a weight comes from a page or dataset that was opened for this work. If there is none, leave the field out and list the entry in `STATUS.md`.
6. **Use only sources that allow it.** The USDA’s FoodData Central is [public domain](https://fdc.nal.usda.gov/api-guide). US government pages and [Wikidata](https://www.wikidata.org/wiki/Wikidata:Licensing) (CC0) are also fine. Don’t copy from Open Food Facts, whose [share-alike terms](https://support.openfoodfacts.org/help/en-gb/12-api-data-reuse/94-are-there-conditions-to-use-the-api) would bind the whole catalogue, or from Wikipedia text, cookbooks, shops, or another app’s ingredient list or weight chart. Those pages may be read to understand an ingredient, never as the source of its data.
7. **No brand names in the data.** When cooks write a brand for the ordinary thing, record it in `docs/brand-names.md` for legal review and leave it out of the entry.
8. **Public means public.** No email addresses, private project details, or internal links in files, commits, pull requests, or branch names. US English, with the serial comma.

## The data

```
catalogue/
  ingredients/<group>/<family>.json   entries, one family per file, 150 at most
  allergens.json                      allergen classes, in the seed's shape
  substitutions.json                  swaps
  version.json                        the catalogue's version, a whole number
schemas/                              JSON Schema for each file
tools/check.py  tools/build.py        Python 3 standard library only
tests/lines/                          ingredient lines and how each must read
docs/ROADMAP.md  docs/STYLE.md  docs/brand-names.md
seed/                                 the starting data, never edited
CLAUDE.md  README.md  STATUS.md
```

Field names match the seed, so the app’s current reader takes the built file as it is and skips fields it doesn’t know yet.

```json
{
  "id": "whole-wheat-flour",
  "kind": "ingredient",
  "name": "whole wheat flour",
  "parentId": "flour",
  "aliases": ["wholemeal flour"],
  "weights": [{"unit": "cup", "grams": "120", "source": "fdc:168893"}],
  "since": 1
}
```

| Field | Rule |
| --- | --- |
| `id` | Lowercase words joined by hyphens, from the US English name, singular |
| `kind` | `ingredient`, or `category` for a group. Only ingredients match a recipe line. |
| `name`, `aliases` | US English name first, then what cooks write: regional names, spellings, and common romanized names. Leave out aliases that only add a preparation word, such as “minced garlic.” |
| `parentId`, `alsoUnder` | One parent by the parent test, and further parents when the item is truly both (chicken sausage is a sausage and chicken) |
| `contains`, `mayContain` | IDs of other entries. Children inherit `contains` but not `mayContain`. |
| `aisle` | One of Produce, Meat, Seafood, Dairy & Eggs, Bakery, Dry goods, Canned & Jarred, Spices & Baking, Beverages, or Frozen. Give it only where it differs from the parent’s. |
| `weights` | Grams for one unit. Units: `cup`, `tbsp`, `tsp`, `piece`, `clove`, `stick`, `sprig`, `bunch`, or `can`. Optional `size` (small, medium, or large) and `form` (chopped, packed, sifted). At most one weight per unit has neither. |
| `sources` | For each allergen or `contains` claim that isn’t plain from the name: the URL, its title, and the date it was read |
| `since`, `aliasesSince` | The catalogue version that added the entry or the alias. Seed entries are 1. |
| `status`, `replacedBy` | Only on a retired entry |

**Amounts are strings** (`"120"`), so no decimal is rounded on the way through.

**A name belongs to one entry.** When cooks use one word for two things, US usage wins: “coriander” is the seed and “cilantro” the leaf. When the word truly can’t say, use a general entry that lists the possibilities in `mayContain`, as “stock” does.

**Allergens** cover the nine the FDA names: milk, eggs, fish, crustacean shellfish, tree nuts, peanuts, wheat, soybeans, and sesame. A class lists entries that hold it (`nodes`), entries that commonly do (`mayNodes`), and entries that may only when the line names nothing more exact (`exactMayNodes`, such as plain “flour” for wheat).

**A substitution** has `need`, `use`, and a one-sentence `note` in fresh words that says how much to use and what changes. The build works out which allergens a swap adds; the writer doesn’t.

## The checks

`tools/check.py` runs on every pull request as the required check `validate`. It fails when:

- a file breaks its schema, or its keys or entries are out of the standard order;
- an ID is repeated, reused, missing since the last release, or changed from ingredient to group;
- a parent, `contains`, `mayContain`, allergen, or substitution names an entry that doesn’t exist, or the tree loops;
- two entries share a name or alias after folding (below);
- a weight or an allergen claim that needs a source has none, or a source isn’t on the allowed list;
- a derived density falls outside 0.05 to 2.0 grams per milliliter;
- an ingredient ends up with no aisle;
- an email address, a brand on the refused list, or a link to a private place appears.

**Folding.** The app compares names in lowercase, without accents, as whole words, with simple plurals removed. For a word of more than three letters: *ies* becomes *y*, *oes* becomes *o*, *ves* becomes *f*, *es* drops after *ch*, *sh*, *ss*, or *x*, and otherwise a final *s* drops unless the word ends in *ss* or *us*. The checker folds the same way.

**The change report.** Each pull request gets a report, made by comparing the built catalogue with the last one on `main`:

- entries and aliases added, moved, or retired;
- **every ingredient whose full set of contents or allergens shrank**, worked out after inheritance, which needs the maintainer’s approval;
- names that now resolve to a different entry;
- weights that changed by more than 10%.

**The app’s own reader.** The public [Scullery-Recipes](https://github.com/BITS-Freeware/Scullery-Recipes) repository has a Linux program, `scullery-library-check`, in its `tools-v1` release. It reads lines with the app’s code and keeps its ingredient tree in a separate file. Copy the program’s folder, replace `SculleryKit_RecipeCore.bundle/ingredient-taxonomy.json` with the built one, put the test lines in a recipe file, and run it with `--readings readings.tsv`. The output shows what the app reads in each line and what it leaves over. This was tried on 2026-12-23 with an added entry, and it works. Ignore its recipe findings, such as missing temperatures. A crash at startup means the tree is invalid.

## The work, in phases

A phase starts when the gate before it has passed. Record each gate in `STATUS.md` with the command that was run and its output.

### Phase 0: Foundation

1. Move the seed into the new layout with a script, changing nothing. Write the schemas, `check.py`, `build.py`, and their tests, with a broken example for each rule.
2. Add the `validate` workflow on GitHub’s hosted Linux runner, with actions pinned to a commit and read-only permissions. The `serial comma` check on pull requests is already here.
3. Write `docs/STYLE.md`: how to name, place, and source an entry, with 10 worked examples that include hard ones.
4. Write 1,200 test lines in the way cooks write them, each with the entries it must read as, across cuisines. A second agent or session writes 300 more, and whoever writes entries never opens them.

**Gate:** building the untouched seed gives the same tree, entry for entry; the app’s reader accepts it; every broken example is refused; and the first score on both sets of lines is recorded.

### Phase 1: Review the seed

Go through all 605 ingredients, one group at a time: Produce, Meat, Seafood, Dairy and Eggs, Nuts and Seeds, Pantry, Spices, then Drinks. For each entry, apply the parent test, then check its names, contents, allergens, and aisle, and add sources.

**Gate:** every seed entry is marked reviewed in `STATUS.md`; no entry fails the parent test; and the maintainer has cleared every item in the “shrank” part of the change reports.

### Phase 2: Weights

Use FoodData Central’s [SR Legacy download](https://fdc.nal.usda.gov/download-datasets/), which lists 7,793 foods; 2,646 of them give a cup weight. Cite the food’s number (`fdc:168893`).

1. Start with what is measured by volume and matters most in baking: flours, sugars, starches, leaveners, fats, syrups, dairy, cocoa, oats, and nuts.
2. Then rice, grains, beans, and chopped vegetables, and whole items: an onion, an egg, a clove of garlic, a stick of butter.
3. Compare each with the seed’s density. Where they differ by more than 10%, open the source again and explain the choice in the pull request.

**Gate:** the 63 names in the seed’s density file each have a sourced weight or a written reason for having none, plain flour and sugar have one, and at least 250 ingredients have a weight in all.

### Phase 3: New ingredients

Add them in batches of 50 to 100, in this order. The numbers are guides.

| Batch | Covers | About |
| --- | --- | --- |
| 1 | Everyday gaps, bouillon, seasonings, MSG, and pantry basics | 150 |
| 2 | Plant-based, dairy-free, egg-free, and gluten-free stand-ins, flours, and starches | 120 |
| 3 | East Asian | 160 |
| 4 | Southeast Asian | 120 |
| 5 | South Asian | 130 |
| 6 | Middle Eastern, North African, Turkish, and Persian | 120 |
| 7 | Latin American and Caribbean | 150 |
| 8 | West, East, and southern African | 80 |
| 9 | European cheeses, cured meats, breads, and regional staples | 170 |
| 10 | Produce varieties, fish, and shellfish | 130 |
| 11 | Baking, confectionery, drinks, and ferments | 70 |

Add an ingredient only when a cook would write it in a recipe and the catalogue would otherwise read it wrongly or not at all. A mix or sauce gets `contains` for what it always holds and `mayContain` for what common versions hold. Use native names as aliases, in the usual romanization.

**Gate:** the app’s reader reads at least 98% of the 1,200 lines and of the 300 hidden lines in full, and no line in either set reads an allergen as absent when it’s there.

### Phase 4: Substitutions

Grow the 28 swaps to about 150 that work in ordinary cooking. Say when a swap fails, such as in baking or whipping. Never offer one as an answer to an allergy.

**Gate:** a reviewer who didn’t write them has checked every swap, and the build shows the allergens each one adds.

### Phase 5: First release

Set the version to 3 (the app ships version 2), with `since` 3 on every new entry. Build the release files and a summary of what changed, and run every gate again on the final data.

**Gate:** the maintainer approves the release.

## How to work

- **One batch, one pull request.** Keep each under about 100 changed entries and inside one family or cuisine, so a person can read it. Never push to `main`.
- **Writer and reviewer are different.** With two agents, one writes and the other reviews, and they trade roles by batch. With one, start the review in a fresh session that sees only the files, this roadmap, and the style guide.
- **The reviewer checks the facts, not only the format.** Open the source behind every allergen claim and every weight. For the rest, sample at least one entry in five, and the whole batch if one is wrong. Ask of each entry: would this hide something from someone with an allergy?
- **Merge when `validate` is green and the review passes,** except for what waits on the maintainer (below).
- **Keep `STATUS.md` current:** the phase, the last batch, scores on the test lines, open questions, and entries left without a source. The next session starts there.
- **Never weaken a check or change a test line to get a pass.** If a line’s expected reading is wrong, fix it in its own pull request and say why.

**Stop and ask the maintainer** about:

- anything that loosens an allergen or a `contains`;
- retiring an entry;
- a new field, group, aisle, or allergen class;
- a source that isn’t on the allowed list;
- the license, legal wording, or the brand-name list;
- a release.

Keep working on other batches while you wait.

## Releases, and what comes after

`tools/build.py` writes three files into `dist/`, with a SHA-256 for each: `ingredient-taxonomy.json` (every entry, parents before children), `allergen-table.json`, and `substitutions.json`. The same source always gives the same bytes. A published release never changes; a correction is the next version.

The app ships one release inside each app version and doesn’t download updates on its own. Recipes keep the words and amounts they were written with, so a new release changes how a recipe is read, never what it says.

The Scullery project does the rest, in this order:

1. **The app adopts the catalogue** in version 1.1: weights, aisles, and substitutions all come from the release.
2. **Custom ingredients** in the app: a household adds its own, or changes one of ours, and catalogue updates still reach whatever it left alone.
3. **Public pages** on scullery.cc, made from the same files: a page per ingredient, search, and a “Suggest a change” link. They wait for the first release, since they show its data.
4. **Suggestions from the app,** sent only when the person chooses to. Each becomes an issue for review, never a direct change.

## Sources

- [FoodData Central API guide](https://fdc.nal.usda.gov/api-guide): the data is public domain, and the USDA asks to be credited
- [FoodData Central downloads](https://fdc.nal.usda.gov/download-datasets/): SR Legacy, April 2018, is the set with household measures; food and cup counts come from that file
- [FDA, Food Allergies](https://www.fda.gov/food/nutrition-food-labeling-and-critical-foods/food-allergies): the nine major allergens
- [Wikidata licensing](https://www.wikidata.org/wiki/Wikidata:Licensing): CC0 for its structured data
- [Open Food Facts terms](https://support.openfoodfacts.org/help/en-gb/12-api-data-reuse/94-are-there-conditions-to-use-the-api): attribution and share-alike
