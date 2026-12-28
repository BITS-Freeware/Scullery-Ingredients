# Scullery Ingredient Catalogue: roadmap for the initial work

Turn Scullery’s built-in list of 605 ingredients into a public, sourced catalogue of about 2,000, where every ingredient has its names, family, store aisle, allergens, and (where it matters) weights. This page stands alone: everything the work needs is here or in the public repository.

## The job

Build the catalogue as reviewed data files in a public repository, `BITS-Freeware/Scullery-Ingredients`, with the checks that keep it correct and a build that turns it into the files the Scullery app ships.

Scullery is a recipe manager for iPhone, iPad, and Mac. It reads each ingredient line of a recipe, finds the ingredients in it, and uses what it knows about them to match the pantry, sort shopping lists, convert cups to grams, warn about allergens, and answer filters such as “no pork.” A wrong entry can hide an allergen from someone, so correctness comes before size.

The app gives one of three answers about a recipe: it found something, it couldn’t check a line, or it found nothing. An ingredient the catalogue doesn’t know gives the second answer, which is honest. An ingredient the catalogue knows by name, with nothing recorded about what is in it, gives the third. So an entry is added only when its contents are known.

**Done means:**

1. Every ingredient in the starting data has been reviewed, and its known faults are fixed.
2. The catalogue holds about 2,000 ingredients. That is a guide, not a quota: stop earlier when the coverage gate passes and new entries stop being useful.
3. At least 98% of a test set of ingredient lines, kept outside this repository, reads correctly.
4. Every ingredient states the basis of its contents, and every weight and every allergen claim names its source.
5. The first release is built, checked with the app’s own reader, and ready for the app to adopt.

**Not part of this work:** nutrition figures, prices, shelf life, photos, branded products, health advice, translations, the website, and any change to the app. The Scullery project does the app and the website. Allergen lists other than the US one come after the first release, Europe first.

## What exists today

The starting data is in [`seed/`](../seed). It is original data, written for the app.

| Seed file | What it holds |
| --- | --- |
| `ingredient-taxonomy.json` | 605 ingredients and 35 groups in one tree, with 850 other names. 54 entries say what they contain, and 50 what they may contain. |
| `allergen-table.json` | The nine major US allergens, each mapped to ingredients in the tree |
| `densities.json` | Grams per milliliter for 63 names, with no sources |
| `substitutions.json` | 28 swaps, each with a one-sentence note |

**Known faults to fix:**

- **Some things sit under a parent they can’t stand in for.** Almond flour is under flour, so a pantry with only almond flour “has” the flour a cake asks for. Rice flour, coconut flour, tofu (under soybean), and bonito flakes (under fish) have the same fault. Expect more: 43 ingredients have 269 others under them.
- **Some made foods say nothing about what is in them.** About 200 entries are made foods, such as sauces, pastes, and breads, and about 70 of them hold no allergen. Some of those are right, and none has a source. Start with `za-atar`, `gochujang`, `imitation-crab`, `chili-oil`, and `oyster-sauce`.
- **Some weights are wrong or missing.** Sweetened condensed milk is weighed as plain milk, 244 g a cup, where the USDA gives [306 g](https://fdc.nal.usda.gov/download-datasets/) (SR Legacy, food 171275). Plain “flour” and “sugar” have no weight at all.
- **Everyday items are missing.** MSG, gochugaru, liquid aminos, bone marrow, and sazón read as nothing. One such required line keeps the app from checking the whole recipe for any “leave out” filter.
- **A shop name can mislead.** “Everything bagel seasoning” reads as a bagel.
- **Six other names are trade names:** “crisco”, “nutella”, “cool whip”, “maldon salt”, “hondashi”, and “soyrizo”. They move to the trade-name list (rule 7).

## Rules that never bend

1. **An ID is permanent.** People’s saved filters and dietary needs store IDs. Never delete, rename, or reuse one, and never change what one means. An entry that turns out wrong is retired and names its replacement.
2. **The parent test.** Put B under A only when a recipe that asks for A is satisfied by B. Chicken thighs pass under chicken; almond flour fails under flour. When it fails, use a group as the parent, and say what the item contains.
3. **Never loosen an allergen quietly.** A change that makes any ingredient stop holding, or stop possibly holding, one of the nine allergens needs a cited source and the maintainer’s approval. So does a change that drops a `contains`. A move that fails the parent test and loses only the old parent itself needs the approval and the reason, not a source. The same holds when the old parent loses a warning as well, as long as the moved entry was that warning’s only cause and keeps the allergen itself: plain flour’s tree-nut warning comes only from almond flour.
4. **When unsure, say “may contain.”** Use `contains` for what the item always holds, and `mayContain` for what common versions hold. Never write that anything is safe or free from an allergen.
5. **Memory is not a source, and a missing source never clears a food.** Every ingredient states the basis of its contents: `whole`, `defined`, `surveyed`, or `unknown` (see “The basis of an entry’s contents”). A `contains`, a weight, and the finding that a made food holds none of the nine allergens each come from a definition or a survey recorded for this work. A `mayContain` may be added on belief alone; it is listed in `STATUS.md`, and only a source removes it. An entry whose basis is `unknown` is built with a mark, and no release holds one until the app reads the mark (see “An `unknown` entry in the build”). A name can back a `contains`. It never shows that a made food holds nothing else.
6. **Use only sources that allow it.**
   - **Weights:** the USDA’s FoodData Central, which is [public domain](https://fdc.nal.usda.gov/api-guide).
   - **Contents, in this order:** the federal standards of identity (21 CFR parts 130 to 169, such as [part 169](https://www.ecfr.gov/current/title-21/chapter-I/subchapter-B/part-169), [9 CFR part 319](https://www.ecfr.gov/current/title-9/chapter-III/subchapter-A/part-319), and 27 CFR parts 4 and 5 for wine and distilled spirits); Codex Alimentarius standards, for foods the federal ones don’t cover; and a survey of FoodData Central’s Branded Foods, made with `tools/survey.py` and cited by food number.
   - **Names:** [Wikidata](https://www.wikidata.org/wiki/Wikidata:Licensing) (CC0), for names and other names only.
   - **Facts, not text.** Take the fact a federal agency’s page or a standard states, and never its wording or its tables.
   - **Never the source of data:** Open Food Facts, whose [share-alike terms](https://support.openfoodfacts.org/help/en-gb/12-api-data-reuse/94-are-there-conditions-to-use-the-api) would bind the whole catalogue, Wikipedia text, cookbooks, shops, makers’ sites, the USDA’s survey recipes (FNDDS), and another app’s ingredient list or weight chart. Those may be read to understand an ingredient. What they suggest can go in as a `mayContain` under rule 5, and as nothing else.
7. **Entries are kinds of food, never products.** No brand name appears in an entry. A trade name that cooks write as the ingredient itself goes in `catalogue/trade-names.json`, pointing at the entry for that kind of food, after the maintainer’s review. It ships only when that entry holds, or may hold, everything the product’s current US label declares. A brand written beside a plain name needs nothing: the reader skips it.
8. **Public means public.** No email addresses, private project details, or internal links in files, commits, pull requests, or branch names. US English, with the serial comma.

## The data

```
catalogue/
  ingredients/<group>/<family>.json   entries, one family per file, 150 at most
  ingredients/index.json              the order in which the build reads those files
  allergens.json                      the US allergen classes, in the seed's shape, with a version of its own
  substitutions.json                  swaps
  trade-names.json                    trade names and the entries they read as
  version.json                        the catalogue's version, a whole number
evidence/<id>.json                    label surveys, written by tools/survey.py
evidence/fdc-<number>.json            the one label behind a trade name
schemas/                              JSON Schema for each file
tools/check.py  tools/build.py  tools/survey.py     Python 3 standard library only
tests/lines/                          ingredient lines and how each must read
docs/ROADMAP.md  docs/STYLE.md
seed/                                 the starting data, never edited
CLAUDE.md  README.md  STATUS.md
```

Field names match the seed, so the app’s current reader takes the built file as it is and skips fields it doesn’t know yet. `index.json` fixes the order of the files, which is what keeps the seed’s order in the built tree. The schemas set the shape of a survey’s record and of a label’s. The allergen table keeps its own `version`, apart from the catalogue’s.

```json
{
  "id": "whole-wheat-flour",
  "kind": "ingredient",
  "name": "whole wheat flour",
  "parentId": "flour",
  "aliases": ["wholemeal flour", "whole-wheat flour"],
  "basis": "whole",
  "weights": [{"unit": "cup", "grams": "120", "source": "fdc:168893", "portion": "1 cup"}],
  "since": 1
}
```

| Field | Rule |
| --- | --- |
| `id` | For a new entry: lowercase words joined by hyphens, from the US English name, singular. Seed IDs stay as they are. |
| `kind` | `ingredient`, or `category` for a group. Only ingredients match a recipe line. |
| `name`, `aliases` | US English name first, then what cooks write: regional names, spellings, and common romanized names. Leave out aliases that only add a preparation word, such as “minced garlic.” |
| `parentId`, `alsoUnder` | One parent by the parent test, and further parents only when the item passes that test under each. Chicken sausage doesn’t: a recipe that asks for chicken isn’t satisfied by it, so it sits under sausage alone and contains chicken |
| `basis` | `whole`, `defined`, `surveyed`, or `unknown`, on every ingredient |
| `contains`, `mayContain` | IDs of other entries. Children inherit `contains` but not `mayContain`. A new entry under a parent that has `mayContain` restates each item as `contains` or `mayContain`. Only a full survey of the new entry rules an item out. No claim in `sources` does. |
| `aisle` | One of Produce, Meat, Seafood, Dairy & Eggs, Bakery, Dry goods, Canned & Jarred, Spices & Baking, Beverages, or Frozen. The app’s “Other” is refused. Give it only where it differs from the parent’s. |
| `weights` | Grams for one unit, with the source’s food number and the portion it lists. Units: `cup`, `tbsp`, `tsp`, `piece`, `clove`, `stick`, `sprig`, `bunch`, or `can`. Optional `size` (small, medium, or large) and `form` (chopped, packed, sifted). At most one weight per unit has neither. A weight is never inherited. Give one volume weight per form, and let the app work out the other volume units. |
| `sources` | A list of `{claim, url, title, read}`. `claim` names what the source backs: `contains:anchovy`, `mayContain:pork`, `allergen:wheat`, `allergen-may:milk`, or `made-of`. A claim needs no source only when a name of what it holds appears as whole words in the entry’s own name (“peanut butter” contains peanut). |
| `since`, `aliasesSince` | The catalogue version that added the entry, and an object from each later alias to the version that added it (`{"wholemeal flour": 3}`). Seed entries are 1. |
| `status`, `replacedBy` | Only on a retired entry, which keeps its `id` and `name` and loses its aliases |

**Amounts are strings** (`"120"`), so no decimal is rounded on the way through.

**A name belongs to one entry.** When cooks use one word for two things, US usage wins: “coriander” is the seed and “cilantro” the leaf. When the word truly can’t say, use a general entry that lists the possibilities in `mayContain`, as “stock” does.

**Allergens** cover the nine the FDA names: milk, eggs, fish, crustacean shellfish, tree nuts, peanuts, wheat, soybeans, and sesame. A class lists entries that hold it (`nodes`), entries that commonly do (`mayNodes`), and entries that may only when the line names nothing more exact (`exactMayNodes`, such as plain “flour” for wheat). Coconut is not a tree nut here, which follows the FDA’s guidance of 2025. Chestnut stays one, as in the seed. When a whole food’s plain name is also what cooks call a made food, the entry stays `whole` and is listed in the `exactMayNodes` of each class the made food may hold: “horseradish” is the root and also the jar, which may hold egg.

Record what a food contains as a plain fact even where no US class uses it: barley, rye, mustard, celery, and mollusks. Another country’s list is then a second set of classes over the same facts.

**How the app works out allergens.** `check.py` does the same, and the Phase 0 gate proves it, but for the app’s three ways of reading a line that are listed below.

- An ingredient holds a class when it is one of the class’s `nodes`, sits under one, or contains one, directly or through what it contains.
- It may hold a class when the same is true of a `mayNodes` entry, when something it may contain holds the class, or when the line names an `exactMayNodes` entry itself.
- A plain parent may hold a class when one of the class’s `nodes` sits under it. Plain “oil” may hold peanuts, because peanut oil is listed under peanuts. When a child holds a class any other way, the parent says so in its own `mayContain`. So moving an entry changes its old parent as well.

**How the app reads a line.** It takes the longest name it finds at each word, and so do the tools. The app also reads a line in three ways that the tools don’t copy. They are the app’s own and may change with it. `STATUS.md` records how they were checked.

- **A stand-in word.** With one of fifteen words in the same part of a line as a food, and no entry for the two together, the app doesn’t read the food and leaves the word over: “vegan”, “vegetarian”, “veggie”, “dairy-free”, “non-dairy”, “nondairy”, “plant-based”, “meatless”, “meat-free”, “egg-free”, “eggless”, “nut-free”, “imitation”, “faux”, and “mock”. The hyphen matters: the app reads the yogurt in “dairy free yogurt”. “Gluten-free”, “soy-free”, and “lactose-free” aren’t among them.
- **A carried word.** A comma, a semicolon, parentheses, square brackets, “+”, “and”, “plus”, and “with” split a line into parts, and “&” is the word “and”. The app takes the last word of the last food it found in the line and tries it after the words of each other part. When that makes a name the catalogue knows, the part reads as that name too. So “butter (unsalted)” and “butter plus unsalted” read as butter and unsalted butter, and “green onions, white and green parts” reads as a white onion as well. A part that already holds two foods, or that ends with that word, is left alone. A dash, a colon, and a period don’t split a line.
- **A choice.** A slash and “or” start another choice. A class is certain only when every choice holds it. Otherwise it is possible. A choice that the app can’t read counts as one that doesn’t hold it, so “butter or margarine” holds milk only as possible, and so does “Gruyère or Comté” while Comté has no entry.

A test line that the two read differently is listed in `tests/lines/differ.tsv` with its reason: one of these three, or a fault of the tools. `reader` fails on a difference that isn’t listed, on a listed line that the two now read the same, and on a reason that the line doesn’t show. Each reason says which reader reads more, so a fault of the tools that goes the other way can’t take it. A fault of the tools is there to be fixed, and no gate passes while one is listed.

**A substitution** has `need`, `use`, and a one-sentence `note` in fresh words that says how much to use and what changes. A swap that needs more than one ingredient lists the others in `with`. The build works out which allergens a swap adds; the writer doesn’t.

**A substitution’s note** may name the ingredient it replaces, what the swap uses, and a broader word for what it uses, such as “oil” for olive oil. It names no other entry, since the build can’t see what a note adds.

### The basis of an entry’s contents

| Basis | Meaning | What it needs |
| --- | --- | --- |
| `whole` | One plant, animal, or mineral food, or a plain cut or form of it | Nothing |
| `defined` | Its contents follow from a standard | The standard, in `sources`: its own section of the regulations, or the Codex standard’s own file. A whole part is no standard |
| `surveyed` | Makers differ, and the contents come from labels | A record in `evidence/` |
| `unknown` | Not established yet | Nothing. The build keeps it, with its names and the warnings it has, and its `basis` marks it. The app reports its line as one it couldn’t check. |

**A part of one food.** A `whole` entry holds no other entry, with one exception. A part that is only cut, separated, or dried from one `whole` food, and that fails the parent test under it, sits under a group and names that food in one `contains`: egg yolk contains egg, and chicken liver contains chicken. Its own name names the food too, or a federal agency’s page says that it is that food and the entry cites the page for that `contains`: chipotle is a smoked jalapeño. A standard of identity is no such page, since it is the recipe of a made food, and the checker takes no page of the regulations or the Federal Register for one. A part of a plant may also be smoked, with nothing added. A food that is ground, pressed, or rendered, such as almond flour, a nut oil, or lard, is a made food and needs a standard or a survey. A puree of one food with nothing added is a plain form of it, and its name may stay on the `whole` entry, when a full survey’s labels list that food alone, as the labels for canned pumpkin do. The pull request that keeps the name shows the survey. The checker can’t see how a part was made or what a cited page says, so it warns of each such entry (`whole-part`), and the reviewer says in the pull request why each is a plain part and opens the page.

A made food is anything with a recipe of its own: a sauce, paste, mix, dough, baked good, cured meat, or stand-in. It is never `whole`. A plant food that is brined, cured, or pickled is a made food too, and files its survey: olives come in brine, salt, or oil, and their labels say what else. Count labels before calling a dried or canned food `whole`: nearly all dried cranberries are sweetened, and raisins are not. Every made food needs a standard or a survey, even one whose name says what is in it: peanut butter has a federal standard, and the entry cites it. A made food with neither stays `unknown`.

**An `unknown` entry in the build.** The build keeps an `unknown` entry like any other, with its names and its warnings, and the entry’s `basis` in the built file is the mark. The app reports a line that names it as one it couldn’t check. Leaving such an entry out would cost more: with “chili oil” left out, the line reads as chile and oil. The maintainer decided this on 2026-12-24, and that the catalogue’s half is built now. What follows from it:

- **It keeps every warning it has.** A warning on an `unknown` entry needs no source, since a warning only tightens. One it loses is a loosening, as for any entry. With a survey on file, it says at least what the labels show.
- **Nothing established leans on it.** A `whole`, `defined`, or `surveyed` entry can’t contain or may-contain an `unknown` one, in its own lists or through another entry or a group, since what that entry holds isn’t known. No swap names one, and no trade name sits on one. A group, a parent, or another `unknown` entry may name it. So a new entry under a parent that may contain an `unknown` entry can’t be established before that entry is, unless a full survey answers for it.
- **Its lines aren’t checked.** A test line read as an `unknown` entry counts as one that couldn’t be checked. It is never read in full and never correct.
- **No release ships one before the app reads the mark.** An app that doesn’t know the mark reads the entry as checked. The app’s half is its work for version 1.1. `tools/build.py --release` refuses to build while any entry is `unknown`, until it is told that the app’s released version reads the mark.
- **Giving it a basis is listed.** When an `unknown` entry becomes `whole`, `defined`, or `surveyed`, the app starts to check its lines, and to clear them where the entry warns of nothing. The change report lists each such entry with what it now holds.

**A definition** sets `contains` for what the standard requires, and `mayContain` for optional ingredients it names.

**A wine or a distilled spirit** is `defined` by its standard in 27 CFR part 4 or part 5. Those standards say what the drink is, and not everything it was made with. A wine may be fined with a major food allergen, and federal rules leave declaring it to the maker (27 CFR 4.32a and 5.82). So such a standard never shows that a drink holds none of the nine allergens, and no label survey can show it either. Wine keeps a `mayContain` for egg, milk, and fish, added on belief, and the checker refuses a wine that cites its standard and lacks any of the three (`wine-fining`). It warns of a spirit that cites its standard and carries no warning at all (`spirit-clear`), since a liqueur may hold cream, egg, or nuts, and the reviewer confirms each one. The standard is the part itself, its subpart of standards (part 4, subpart C, and part 5, subpart I), or a section of that subpart. Beer has no standard of identity in those parts, and stays `unknown`.

**A survey** is run by `tools/survey.py`. It reads a dated copy of the Branded Foods download, counts the US labels for the food itself, and writes `evidence/<id>.json`: the data’s date, the search terms, how many labels and makers it counted, how many declared each allergen, and the records’ numbers. It records no brand name. The reviewer runs it again and compares.

How it reads a label:

- It reads the ingredient list word by word, because few records carry a “Contains” statement. A statement adds to what the list shows and never replaces it: “natural flavor (contains mustard)” says nothing about the eggs listed before it.
- Soybean oil doesn’t count as soy. Names such as coconut milk, peanut butter, and cream of tartar don’t count as milk. Peanut oil counts as peanuts, on purpose: a label doesn’t say how refined its oil is.
- Precautionary lines such as “may contain traces” are ignored. They are voluntary, and the data can’t know what a kitchen adds.

The thresholds below were set by a pilot of 25 made foods on the download of 2026-10-29, and the maintainer approved them. Seventeen of the foods had a full survey, seven a thin one, and one had no label at all.

- **Labels that count:** one current US label per barcode for the food itself. A label is current when it was changed or made available since the start of 2022. It is for the food itself when its description holds the food’s name and at most one other word that isn’t a size, a brand, or a plain descriptor, and no word for another food or for a stand-in, such as “vegan.” A word that names a food made with this one, such as “waffles” or “hash,” rules a label out when it follows the name. It must also sit in one of the food’s usual store categories, which are those holding at least 15% of its labels.
- **A full survey:** at least 10 labels from at least 5 makers.
- **A thin survey:** at least 3 labels from at least 3 makers that fall short of a full survey: 3 to 9 labels, or 10 or more labels from 3 or 4 makers. It can add warnings, and it can never clear a food. A few makers can share one recipe, so many labels from them say little about the rest. Before a thin survey adds a warning, widen its terms: the labels it left out may be the plain food under longer names, and with them the survey may be full.
- **`contains`:** at least 95% of the labels in a full survey, or every label in a thin survey of 5 or more. The reviewer reads the exceptions, which are usually stand-ins.
- **`mayContain`:** in a full survey, at least 5% of the labels, from at least 2 makers. In a full survey of fewer than 20 labels, any label: one label there is already over 5%, and the survey is too small to set one maker’s label aside. In a thin survey, any label.
- **Nothing to declare:** a full survey in which no class reaches the `mayContain` threshold. Without a full survey, an entry that carries no warning stays `unknown`.
- **A survey never removes** what a definition, the seed, or an earlier survey records. That is a loosening, and it goes to the maintainer.

Labels for imported foods are thin in this data. A red curry paste survey finds few labels and no shrimp, though many such pastes hold shrimp paste. That is why a thin survey never clears a food, and why a `mayContain` added on belief stays until a source removes it. Such a warning stays while any counted label truly declares the class. Once a full survey shows no label that does, it may come off, with the maintainer’s label.

### Trade names

`catalogue/trade-names.json` holds one line per name: the name, the entry it reads as, the Branded Foods record that was checked, and the version that added it. The build adds each name to its entry as an alias.

- A trade name has no contents of its own.
- It ships only when its entry holds, or may hold, everything that record declares. Where the product holds more, either the entry gains a `mayContain` or the product gets its own generically named entry.
- It earns its place: cooks write it as the ingredient, it is in the test lines, and the line would otherwise be unread. No flavors, sizes, or product lines.
- A word that has become the ordinary name of a food is an alias like any other. The maintainer decides which words those are.

## The checks

`tools/check.py` runs on every pull request as the required check `validate`. It fails when:

- a file breaks its schema, or its keys or entries are out of the standard order;
- an ID is repeated, reused, changed from ingredient to group, or missing since the last release (since `seed/`, before there is one);
- a parent, `contains`, `mayContain`, allergen, substitution, or trade name names an entry that doesn’t exist, or the tree loops;
- an `exactMayNodes` entry is a group;
- two different entries share a name or alias after folding (below), a retired entry aside;
- an ingredient has no `basis`, a `defined` entry cites no standard, or a `surveyed` entry has no record in `evidence/` or disagrees with it;
- a weight or an allergen claim that needs a source has none, or a source isn’t on the allowed list;
- a substitution’s note names an entry other than the one it replaces, the ones in `use` and `with`, and the broader entries those sit under;
- an ingredient ends up with no aisle;
- a trade name’s entry doesn’t cover what its record declares;
- an email address, a brand name in an entry, or a link to a private place appears.

Three things are as the checker has them, and the maintainer accepted them on 2026-12-24. The hosts a source may come from are listed in `tools/rules.py`: the federal regulations and notices at ecfr.gov, govinfo.gov, and federalregister.gov, the pages of the FDA and of two USDA agencies, and Codex standards at fao.org. Only a standard of identity or a Codex standard makes an entry `defined`. A `whole` entry and a group need no source to be listed under an allergen. Of links to GitHub, only those to this project’s public home and to GitHub’s own actions count as public.

It warns, and a written reason in the pull request clears the warning, when:

- a derived density falls outside 0.05 to 2.0 grams per milliliter, taking a cup as 236.5882365 ml;
- a name’s plural folds to different words than the name, and the plural isn’t listed;
- a term of a survey on file, read as a recipe line, warns of less than the survey shows. Cooks write what labels say, so the entry takes the term as a name, or the reason goes in `tests/survey-terms.json`. A listing there that clears nothing is an error;
- a name of a `surveyed` entry isn’t a term of its survey. The survey never looked for a label sold under that name, so the name goes into the terms and the survey is run again;
- a `whole` entry has `whole` entries under it. One warning names them all, and the reviewer confirms that each is a kind or a cut of the parent with nothing added.

**Folding.** The app compares names in lowercase, without accents, as whole words, with simple plurals removed. For a word of more than three letters: *ies* becomes *y*, *oes* becomes *o*, *ves* becomes *f*, *es* drops after *ch*, *sh*, *ss*, or *x*, and otherwise a final *s* drops unless the word ends in *ss* or *us*. The checker folds the same way, and a test compares the two on a file of accented and hyphenated names.

Three things follow from how the app splits words:

- A hyphen or a straight apostrophe inside a word is part of it. Give both spellings of a hyphenated name. The exception is a hyphen before “covered”, “coated”, “dipped”, “filled”, “stuffed”, “crusted”, “glazed”, or “topped”, which is read as a space: “almond-stuffed olives” reads as “almond stuffed olives” does.
- A comma, a semicolon, a slash, parentheses, square brackets, and a plus sign end a name: no name is read across one, so no name may hold one. An ampersand is the word “and”, so “half & half” reads as “half and half” does.
- Any other mark is read as a space, a curly apostrophe included, and phones type curly ones. A name with an apostrophe gets an alias with a space in its place only where a line that has the curly one would otherwise go unread or lose its food, as with “za atar”. Where the food is read anyway, as milk is in “cow’s milk”, the alias is left out, since it narrows other lines.
- Some plurals fold to a word the singular doesn’t: “olives” becomes “olif”, and “cookies” becomes “cooky”. List the plural as an alias.

**The change report.** Each pull request gets a report, made by comparing the built catalogue with the last one on `main`:

- entries and aliases added, moved, or retired;
- **every ingredient whose full set of contents or allergens shrank**, worked out as the app does, which needs the maintainer’s approval;
- **every new name or alias, read as the last build would have read it.** Whatever that earlier reading held or might have held that the new entry doesn’t is listed with the “shrank” items, unless the reading only became more exact;
- **every test line that the app’s reader reads as less than it did,** by the readings recorded on `main` and in the pull request. It is listed with the “shrank” items, since the app reads some lines in ways the tools don’t;
- ingredients whose allergens grew because of a new or moved child, for the reviewer to read;
- names that now resolve to a different entry;
- weights that changed by more than 10%.

A second required check, `shrank`, fails while the report lists a loosening and the maintainer hasn’t approved the pull request.

**What needs the approval.** A lost allergen, a lost `contains`, anything else a reading held that isn’t covered below, and a test line that is removed or expects less. Four things go to the reviewer’s list and need no approval:

- **A reading that only became more exact.** It lost no allergen and nothing it certainly was or held. Every entry it reads as now sits under one it read as before. And all it lost is that it might have been another entry under those: “egg bread” as brioche no longer may be a bagel. A `mayContain` that the broader entry lists is never lost this way.
- **What a move of the approved Phase 1 table loses.** The report reads the table from `main`, never from the pull request, so the table counts only once it is approved and merged. A row counts when the pull request carries it out in full: the entry had the old parent, has the new one, contains at least what the row gives, and is listed in each class the row names. Then a loss is excused when the table’s moves alone, made to the last catalogue with nothing else changed, would lose at least as much from the same entries. A lost allergen is excused only when the row itself states that loss, with its levels. Anything further that the same pull request loses still needs the approval. So does the table itself: a pull request that adds it, changes it, or removes it needs the label, and approving that pull request approves the table as it stands there.
- **A test line whose `reads` or `also` changes as that table says.** It may stop expecting only what the moves alone make untrue. A line that is removed, or that expects less of an allergen, still needs the approval.
- **A test line whose `reads` follows a food to a newer entry.** The line stops expecting an entry in `reads` and expects instead an entry added since the seed, with an established basis, that certainly contains it: “prepared horseradish” read as horseradish, and reads as the jar’s own entry once that exists. Nothing else about the line may expect less. The maintainer decided this on 2026-12-25.

**The app’s own reader.** The public [Scullery-Recipes](https://github.com/BITS-Freeware/Scullery-Recipes) repository has a Linux program, `scullery-library-check`, in its `tools-v2` release. It reads lines with the app’s code and keeps its data in separate files. Copy the program’s folder, and replace both `ingredient-taxonomy.json` and `allergen-table.json` in `SculleryKit_RecipeCore.bundle` with the built ones. Put each test line in a recipe of its own, and run it with `--readings readings.tsv --report report.json`. The readings show what the app reads in each line and what it leaves over. The report shows the allergens the app finds in it. This was tried on 2026-12-23 with an added entry, and it works. Ignore its recipe findings, such as missing temperatures. A crash at startup means the tree is invalid.

A third required check, `reader`, downloads the program at a pinned SHA-256 and runs the test lines through it. The program doesn’t know `status` yet, so a retired entry still matches lines there. The first release holds no retired entry unless a newer program that knows it was used for the gates.

## The work, in phases

A phase starts when the gate before it has passed and the maintainer has merged the checkpoint held at that gate (see “Checkpoints”). Record each gate in `STATUS.md` with the command that was run and its output.

### Phase 0: Foundation

1. Move the seed into the new layout with a script, changing nothing. Write the schemas, `check.py`, `build.py`, and their tests, with a broken example for each rule. Where the untouched seed itself breaks a rule (it has no `basis` yet, six trade names, and two groups in `exactMayNodes`), list the entry and the rule in `tests/seed-faults.json`. `check.py` passes exactly those, and nothing may be added to the list.
2. Add the `validate`, `shrank`, and `reader` workflows on GitHub’s hosted Linux runner, with actions pinned to a commit and read-only permissions. The `serial comma` check on pull requests is already here. Making the checks required is a setting only the maintainer can change, so list it in `STATUS.md`.
3. Write `docs/STYLE.md`: how to name, place, and source an entry, with 10 worked examples that include hard ones.
4. Write 1,200 test lines in the way cooks write them, across cuisines, with trade names and curly apostrophes among them. Each line names the allergen classes it holds or may hold, any other ingredient a filter would leave out (pork, meat, fish, alcohol, or gelatin), and what it must not read as. It names entry IDs only for entries that exist; the reviewer adds the rest as entries arrive. Expected allergens may be written from knowledge: a test is a question, not a claim, and a disagreement is settled with a source. Add every ingredient line of the public recipe library as a second set.
5. A second session writes 300 more lines. Those are kept outside this repository, and only the reviewer scores them and records the result.
6. Write `tools/survey.py` and its tests, with a label for each way of reading one wrongly. Run it on the pilot’s 25 foods, and record any food whose result differs from the pilot’s. This needs FoodData Central’s Branded Foods download.

**Gate:** building the untouched seed gives the same tree, entry for entry; the app’s reader accepts it; `check.py` gives the same contents and allergens as the app’s reader for every seed entry; it gives the same for every test line too, or the line is listed in `tests/lines/differ.tsv` with one of the app’s three ways of reading as its reason, and none is listed as a fault of the tools; the reviewer who scores the hidden lines has given each of them that differs one of the three reasons as well, and has recorded the count for each; every broken example is refused; the first score on both sets of lines is recorded; and `survey.py` passes its tests.

Once the gate has passed, set `version.json` to 3 (the app ships version 2). From then on every new entry carries `since` 3, and every new alias on an older entry is listed in `aliasesSince`. The app’s reader refuses a tree whose entries are newer than its version.

### Phase 1: Review the seed

Before changing anything, list every entry that fails the parent test in one table, kept as a tab-separated file in `docs/phase-1/`: the entry, its parent now, the proposed parent or new group, its second parents, what it stops holding, each warning the old parent loses, the `contains` that replaces it, and the test lines that name it. The maintainer approves the table and the new groups once. Later pull requests that follow the table need no further approval for those moves.

One new group is approved already: `alcohol`, under `drink`, as a second parent of `wine`, `beer`, and `spirit`. No one entry stood for alcohol, so a test line had to name wine, beer, or a spirit. The group arrives with version 3, as every new entry does.

Then go through all 605 ingredients, one batch to a pull request, in this order:

1. Vegetables (72 entries), then fruit and herbs (49). Only a few are made foods.
2. Flours and sweeteners (26), ahead of the rest of Pantry, so that the first checkpoint sees standards, surveys, and moves.
3. Meat (71) in three batches, the made foods first, since they hide the most: sausages, salami, and meatballs (21); hams, bacon, and other cured or deli meats (16); then the plain cuts, ground meat included (34). Then Seafood (34), with imitation crab, fish sticks, and smoked or cured fish surveyed first. Then Dairy and Eggs (57) and Nuts and Seeds (19).
4. The rest of Pantry (208), with a checkpoint halfway.
5. Spices (47), then Drinks (22).

A batch holds up to 75 entries where most are whole foods, and up to 30 where most are made foods. Meat’s 71 entries hold 37 cured or prepared foods, which is why it is split. A standard for a meat product names the meat and seldom rules out milk, soy, or wheat, so survey each such food as well as citing its standard. The trial at the Phase 0 gate sorted 313 of the 605 as made foods, and not the 200 first guessed: 82 probably have a federal standard, 17 are alcoholic drinks, and 214 need a survey. Record the time and the cost of each batch in `STATUS.md`, so that a checkpoint can weigh them.

**Surveys first.** In 49 test lines the app reads the food and misses a class. Survey the foods behind those lines before their batch, even where a standard exists: breads, crackers, chocolates, tortillas, stocks, imitation crab, gochujang, oyster sauce, chili oil, and za’atar. Add a `mayContain` on belief where the survey isn’t full.

For each entry, apply the parent test, set its `basis`, then check its names, contents, allergens, and aisle, and add sources. For each made food, establish what it is made of even when the entry lists nothing: an entry with no contents is a claim too. Move the six trade names to `trade-names.json`.

A seed entry that ends the phase as `unknown` stays in the release with its warnings, and the app reports its lines as ones it couldn’t check. List each one for the maintainer.

**Gate:** every seed entry is marked reviewed in `STATUS.md` and has a `basis`; `tests/seed-faults.json` is empty; no entry fails the parent test; and the maintainer has cleared every item in the “shrank” part of the change reports.

### Phase 2: Weights

Use FoodData Central’s [SR Legacy download](https://fdc.nal.usda.gov/download-datasets/), which lists 7,793 foods; 2,646 of them give a cup weight. Cite the food’s number and the portion (`fdc:168893`, “1 cup”).

1. Start with what is measured by volume and matters most in baking: flours, sugars, starches, leaveners, fats, syrups, dairy, cocoa, oats, and nuts.
2. Then rice, grains, beans, and chopped vegetables, and whole items: an onion, an egg, a clove of garlic, a stick of butter.
3. Compare each with the seed’s density. Where they differ by more than 10%, open the source again and explain the choice in the pull request.

Plain “flour” takes all-purpose flour’s weight and plain “sugar” takes granulated sugar’s; say so in the entry’s source. When the source gives a cup weight only for a form, such as chopped, record the form and give the entry no plain cup weight. The source has about 230 `can` weights, each for a named can size, so record that size in `portion`. It has few for `bunch`, `sprig`, and `clove`, so expect those to stay empty for most entries.

**Gate:** the 63 names in the seed’s density file each have a sourced weight or a written reason for having none, plain flour and sugar have one, and at least 250 ingredients have a weight in all.

### Phase 3: New ingredients

Add them in batches of 50 to 100, in this order. The numbers are guides.

| Batch | Covers | About |
| --- | --- | --- |
| 1 | An allergen under another name: wheat as spelt, farina, or matzo meal; milk as whey, casein, or paneer; nut and sesame pastes and blends | 100 |
| 2 | Everyday gaps, bouillon, seasonings, MSG, and pantry basics | 150 |
| 3 | Plant-based, dairy-free, egg-free, and gluten-free stand-ins, flours, and starches | 120 |
| 4 | East Asian | 160 |
| 5 | Southeast Asian | 120 |
| 6 | South Asian | 130 |
| 7 | Middle Eastern, North African, Turkish, and Persian | 120 |
| 8 | Latin American and Caribbean | 150 |
| 9 | West, East, and southern African | 80 |
| 10 | European cheeses, cured meats, breads, and regional staples | 170 |
| 11 | Produce varieties, fish, and shellfish | 130 |
| 12 | Baking, confectionery, drinks, and ferments | 70 |

Add an ingredient only when a cook would write it in a recipe and the catalogue would otherwise read it wrongly or not at all. A mix or sauce gets `contains` for what it always holds and `mayContain` for what common versions hold. Use native names as aliases, in the usual romanization.

An entry may be written while its basis is `unknown`. A line that names it counts as one that couldn’t be checked until its contents are established, so the gate below measures lines the app can check. The change report lists each entry whose basis becomes `unknown` for the reviewer.

**Gate:** the app’s reader reads at least 98% of the 1,200 lines and of the 300 hidden lines in full, and no line in any set lacks an allergen or an ingredient its expected reading names.

- **“In full”** means all but preparation words: every word the app leaves over is in `tests/lines/preparation-words.txt`. The app leaves some such words over, such as “sifted”, and no entry can change that.
- **No line in any set is misread, or read as nothing,** unless the maintainer has listed it here as the app’s to fix. A line that is read as nothing leaves no word over, so it would otherwise count as read. None is listed now. “Half & half” was, until the app read “&” as “and”.
- **Amounts, units, and package sizes don’t count against a hidden line.** The app takes the amount and the unit off a recipe’s line before it reads the ingredient, so the reviewer scores the hidden lines with all three removed.

### Phase 4: Substitutions

Grow the 28 swaps to about 150 that work in ordinary cooking. Say when a swap fails, such as in baking or whipping. Never offer one as an answer to an allergy.

**Gate:** a reviewer who didn’t write them has checked every swap, and the build shows the allergens each one adds.

### Phase 5: First release

Run every survey again on the newest data. Add what the labels now declare, and list what they no longer declare with the “shrank” items. Build the release files with `tools/build.py --release`, and a summary of what changed, with the count of entries left `unknown` and of `mayContain` items added on belief. Run every gate again on the final data.

**Gate:** the maintainer approves the release. It holds no `unknown` entry unless the app’s released version reads the mark.

## Checkpoints

A checkpoint is a planned stop. No entry is written during one. It reads the rules again against the work that was done, writes down what was learned, and corrects the plan before more work rests on it. A batch asks whether its entries are right. A checkpoint asks whether the rules, the checks, and the plan are right.

### When

| Phase | Checkpoints |
| --- | --- |
| 0. Foundation | After step 1, after step 4, and at the gate |
| 1. Review the seed | After flours and sweeteners, after every second group from then on, halfway through the rest of Pantry, and at the gate |
| 2. Weights | After step 1 and at the gate |
| 3. New ingredients | After batch 1, after every second batch from then on, and at the gate |
| 4. Substitutions | After the first 50 swaps and at the gate |
| 5. First release | After the surveys are run again, and once more after the release |

Never let more than 250 changed entries go by without one. Hold one at once, whatever the schedule says, when any of these happens:

- a merged entry turns out to have hidden an allergen;
- the same kind of fault turns up in two batches;
- a score on either set of test lines falls (a correct line that can no longer be checked is no fall, when the only cause is that its entry is now `unknown` and no line lost a warning, and `STATUS.md` lists each such line);
- a rule can be read two ways, or two rules disagree;
- a tool gives a wrong answer that its tests didn’t catch;
- a batch leaves more than one entry in five `unknown`, or sends more than one in five to the maintainer.

**What counts as hiding.** A line hides an allergen when the app reads it as an entry, in full or with a word left over, and it gives no warning of an allergen that labels for the food the line names show. “French fried onions” read as plain onion and warned of nothing, and 36 of 40 labels declare wheat. When the food is one that cooks buy as an ingredient under a name that holds the entry’s own, as fried onions and prepared horseradish are, the entry hid an allergen: fix it at once, with an entry of its own and a test line, and the rules for a hidden allergen apply. A dish or a snack that only shares the word, and whose line leaves a word over, such as “spinach dip” or “sugar cookies,” is a food the catalogue lacks: list it in `STATUS.md` for Phase 3, and it holds up no batch. A line read in full is never put on that list: fix it at once. The one exception is a dish whose labels are several kinds of meal, such as “chicken pasta” and “chicken rice”: no one food goes by the name, so it gets no entry, and its reason in `tests/scan-lines.json` says that it hides an allergen (the maintainer, 2026-12-27). When it isn’t plain which of the two a food is, treat it as the first. The maintainer decided this on 2026-12-26.

### What it does

Run it in a fresh session that starts from the files alone, so it reads the rules without the habits of the session that did the work. Take the steps in order.

1. **Read the rules again, in full:** `CLAUDE.md`, “Rules that never bend,” “How to work,” and `docs/STYLE.md`.
2. **Audit a sample.** Draw 20 entries at random from those merged since the last checkpoint and 10 from earlier work, and record how they were drawn so the draw can be repeated. Check each against the rules as they stand now, sources included. An entry that hides an allergen is fixed in its own pull request before anything else goes on.
3. **Count.** Since the last checkpoint: faults by kind, and who caught each (a check, the reviewer, or the maintainer); the scores on both sets of test lines; entries left `unknown`, with the reason; `mayContain` items added on belief; what was sent to the maintainer and how each item was decided; and the time and cost of each batch.
4. **Go through `docs/LESSONS.md`.** Each open line becomes a proposed rule, check, broken example, or worked example in the style guide, or it is dropped with a reason. A fault seen twice never stays a note.
5. **Go through the rules.** For each one, ask whether it was broken, whether it got in the way of a right answer, and whether it was silent on a case that came up. Propose wording where it was.
6. **Correct the plan.** Set the size and order of the next batches from the counts, and say what the next checkpoint should look at first.
7. **List questions for the maintainer,** each with a recommendation.

### What it writes

One pull request that holds the report and nothing else: `docs/checkpoints/NN-<phase>-<slug>.md`, built from `docs/checkpoints/TEMPLATE.md` and no longer than two pages, plus the checkpoint’s line in `STATUS.md`. Each proposed change to a rule, a check, a threshold, the style guide, or this roadmap goes in its own pull request that names the checkpoint.

A checkpoint proposes and never decides. The maintainer decides, in the maintainer’s own words, recorded in `STATUS.md`: anything on the “Stop and ask” list, any change that lets through what a rule or a check stops today, and every question a report asks. Any other proposed change may be merged once its checks are green and a reviewer who didn’t write it agrees that it is none of these.

### What waits

- **At a gate:** the next phase waits until the report is merged and the maintainer has answered each question that phase rests on. A merge by anyone else is never an answer.
- **Inside a phase:** once the report is open, work goes on, except on anything a proposed change would touch.
- **After a hidden allergen:** the fix comes first. No other work is written until the fix is written, reviewed, and green. When the checkpoint has said how the entry got through and the fix waits only for the maintainer’s label, other work goes on, on entries and names the fix doesn’t touch, and no release is made until the fix is merged.

### Between checkpoints

Write down anything learned that isn’t a rule yet as one dated line in `docs/LESSONS.md`: what happened, and what would have prevented it. Nothing in that file is a rule. It is the list the next checkpoint works through, and the next session starts from it.

## How to work

- **One batch, one pull request.** Keep each under about 100 changed entries and inside one family or cuisine, so a person can read it. Never push to `main`.
- **Writer and reviewer are different.** With two agents, one writes and the other reviews, and they trade roles by batch. With one, start the review in a fresh session that sees only the files, this roadmap, and the style guide.
- **The reviewer checks the facts, not only the format.** Open the standard behind every `defined` entry, run the survey again for every `surveyed` one, and open the source behind every weight. For the rest, sample at least one entry in five, and the whole batch if one is wrong. Ask of each entry: would this hide something from someone with an allergy?
- **Merge when `validate`, `reader`, and `shrank` are green and the review passes,** except for what waits on the maintainer (below). Until all three run, no entry changes.
- **A merge shows no decision.** Since 2026-12-24 pull requests are merged for the maintainer once their checks are green and the review passes. The maintainer’s decisions are words: an answer recorded in `STATUS.md`, or the label that approves a loosening, which nobody else adds.
- **Count before you write.** A figure comes from the file or the tool, and the pull request shows the command.
- **A new or changed check is attacked before it is relied on.** A reviewer tries it on the real catalogue, and again after its fixes, until nothing found hides an allergen. Each attack is kept as a broken example.
- **A new or changed tool is run over all the earlier work,** not only over the batch it arrived with. The scan arrived with the sixth batch, and run over every entry it listed 491 lines that nobody had read.
- **Before changing a tool, search `STATUS.md` and the checkpoint reports for an earlier answer.** A fault that a review finds may be one the maintainer has already decided to keep.
- **Keep `STATUS.md` current:** the phase, the last batch, the last checkpoint and the next one due, scores on the test lines, open questions, entries left `unknown`, and `mayContain` items added on belief. The next session starts there.
- **Never weaken a check or change a test line to get a pass.** If a line’s expected reading is wrong, fix it in its own pull request and say why.
- **Ask of every check what the change it judges controls.** A pull request that can edit its judge, or a list its judge reads, isn’t judged. A workflow that can’t be tried before it is merged goes in alone, and its first run is watched.
- **A change to how lines are read is reviewed with a reader that shares no code with the tools.** The app’s reader is one. A test built on the tools’ own reading shares their blind spots.
- **A set of expectations is reviewed whole, never by sample.** One writer’s knowledge misses whole kinds of food, and a sample misses them too.
- **A change to how labels are read is run over every label.** Run the changed `tools/labels.py` and the version before it over every current label in the download, and have the reviewer read the classes that were lost. A pattern that drops words is the dangerous kind.
- **The reviewer reads a survey’s terms.** Which labels count moves the counts more than how a label is read. Try other terms when a survey isn’t full, or when it clears a food.
- **Read lines that name the parent, before a move that costs it a warning.** A line with other words beside the parent’s name rides on the parent’s warnings: “gluten-free flour” reads as plain flour. Read such lines with the app’s reader before the move and after it.
- **Read every name of an entry, `whole` or not.** Ask of each whether it is that food, a plain form of it, or a food with a recipe. A food with a recipe gets its own entry, as prepared horseradish did. “Bacon bits” was a name of bacon, which is a made food, and the jars declare soy.
- **Read lines for the made foods named after any entry.** Cooks name them fried, stuffed, covered, coated, filled, and as a dip, a bar, a gravy, a base, a seasoning, a soup, or a roll, with a hyphen and without. Read each with the app’s reader. When labels show an allergen that such a line doesn’t warn of, the made food gets its own entry and a test line, or goes on the list for Phase 3, as “What counts as hiding” says.
- **A dish that reads in full gets an entry when its labels are for one dish.** Where a general word can add the warning, that word’s entry comes first. Chicken parmesan and chicken marsala have entries. “Chicken pasta” and “chicken rice” get none, since their labels are several kinds of meal. The maintainer decided this on 2026-12-27.
- **Read the samples of every survey,** one that only adds a warning included. A term that ends in a bare food word draws in sauces and other foods. When a survey is thin, look through the labels’ own descriptions for other wordings.
- **Read the list of extra words the tool prints for every survey,** and give a reason for each word that could name another food.
- **Say what a survey leaves out.** With every survey, list the commonest label descriptions that hold the entry’s name and aren’t counted, with a reason for each kind. When a result rests on one or two labels, or on one maker, read those labels and say so.
- **Read the labels behind a number.** Before a survey’s numbers or a reason that a line hides nothing is written down, read the description of every counted label that declares a class, and of every one left out for its aisle. A sentence says “every” or “none” only when the count is beside it.
- **Count the casings** on the labels of any food sold in one, before its entry says which meats it may hold. A survey counts allergen classes and never a meat.
- **Scan the label data before a batch** with `tools/scan.py`. It takes each name of the batch’s entries by itself, with one more word after it, and with the one word before it. The app skips words such as “strips” and “skins,” so “chicken strips” read in full as chicken, and a line read in full looks checked. It also lists the lines the app reads with a word left over, such as “turkey gravy,” which read as turkey. Give each line the scan lists an entry, a name, or a reason in `tests/scan-lines.json`.
- **A reason’s numbers come from the tool.** `tools/scan.py --behind` writes, for each line, how many labels declare each class, and the record number of every label that does, whichever set of labels it is in. Copy those counts into the reason, and never type one. It counts no makers and no kinds of food: a reason that gives such a count says how it was made.
- **A reason says whether the line hides an allergen.** That holds for a reason in `tests/survey-terms.json` and for one in `tests/scan-lines.json`, and `STATUS.md` counts the lines that do.
- **End each batch with the pass for made foods** named after its entries, and fix what it finds before the next batch.
- **Add before you take away.** When a made food hides an allergen under a plain food’s name, look first for the word that makes it that food, such as “gravy.” An entry for that word alone adds its warnings to every line that holds it and takes nothing away. The entry for the whole name comes after, with the label if it needs one. When a word gives the missing warning with no loosening, merge that first. A name that needs the label comes after.
- **Keep what needs the label apart.** A pull request that needs the label holds nothing that could merge without it. A warning that waits behind someone else’s label is a warning cooks don’t have.
- **Give the entries a name breaks the longer names first.** A name that ends in a word that starts other names takes that word out of them: “tuna fish” took “fish” out of “tuna fish sticks.” Before such a name is sent for the label, give each entry it breaks the longer name, so that the label is asked for what is left.
- **A made food with a certain allergen of its own doesn’t go under a group that other entries contain.** An entry that holds a class for certain makes its parent, and everything that contains the parent, hold the class as a possibility: pimento cheese under dairy, with egg for certain, made cream of mushroom soup, which contains dairy, warn of possible egg. So before a made food is placed under a group or a food that another entry contains, check that the group’s other entries hold that class too. Where they don’t, the made food goes under the group for prepared foods and says what it contains, naming a food where it can and not a group. The moves in the approved Phase 1 table stand. Read “Allergens that grew” in the change report after every move.
- **Survey the canned, smoked, cured, and sauced names of a `whole` food as foods of their own.** A cook writes the fish’s name for the can, and canned tuna’s labels declare soy that no fillet’s do.
- **Before a food is `whole`, survey it with every kind the app reads as the plain food:** raw, roasted, salted, smoked, canned, cooked, and dried. The pull request gives the count for each. The first survey for pecans counted peanuts on 2 of 239 labels, and with “roasted salted pecans” as a term it counted 23 of 337, from peanut oil.
- **Count the labels that carry a line’s own words, and hold them to the `mayContain` threshold above:** 5% from 2 makers, or any label when there are fewer than 20 or the count is thin. When a kind reaches it and the app can’t tell the kind from the plain food, the plain food warns through `exactMayNodes`: salted and roasted macadamia nuts declare peanuts on 3 of 30 labels from 3 makers, so plain macadamia nuts warn of possible peanuts. A count under a longer name says nothing about the plain one. This changes no threshold.
- **When few labels are sold under a name, search the ingredient lists of every label for it,** whatever the label is called, and give the count. No label is sold as masago, and the packs that spell their masago out declare soy.
- **Read the test lines that still lack a class, for each batch’s foods and at every checkpoint.** A line that the app reads in full and that is scored as lacking something is a lead to a hidden allergen: one had expected soy for cream of mushroom soup since Phase 0, and that list is how checkpoint 09 found oyster sauce.
- **When a food gets an entry, read its sibling names and the seed entry it came from.** A made food can hide behind an older name as well as behind a word left over: “chicken base” was a name of chicken stock. A seed entry that warns of one class can hide another, as cream of mushroom soup hid soy behind its milk.
- **When a name takes a food out of a line, look for beer, wine, pork, and meat as well as allergens,** and say in the pull request what was lost. “Beer battered cod” read as beer and cod, and as a name of breaded fish it kept every allergen and lost the beer.
- **Run the change report against today’s `main` before saying that no allergen is lost,** and again each time `main` moves while a pull request waits for the label. A change that lost nothing when it was written can lose a warning that `main` gained the same day.
- **Before adding a general name such as “soup,” search the notes and the test lines for the word.** It is an ordinary word too, and it met a substitution note that says “soups” and a line for soup bones.
- **Count labels as the survey tool does.** The download keeps old records of the same package, so a count made from `food.csv` alone counts one package many times. `survey.labels_for` takes the newest current label for each barcode.
- **What a checkpoint proposes or finds has a row in `STATUS.md` until it is merged or dropped.** That holds for each change it proposes, each line it finds that hides an allergen, and each piece of work a rule asks for ahead of a batch. A finding with no row was lost twice: oyster sauce reached its batch with no survey, and pimento cheese’s egg was counted by one checkpoint and still hidden at the next.
- **Write a test line’s expectation from the food,** never from what the catalogue says today, and give the reason when a cook wouldn’t expect it. Correcting a line that expects too much still needs the label, since a check can’t tell a wrong expectation from a lost one.
- **An entry has enough names** when every wording that two makers use on labels reads right, and a round of 50 new lines, read by the reviewer, finds none that loses a warning. The reviewer closes the set. Lines left over are listed in `STATUS.md`, and one that loses a warning always goes to the maintainer.
- **Try every open pull request together before calling any of them ready.** Two that each change a sentence or two can collide, and merging them all on a trial copy finds it.
- **Break a new rule on purpose and watch its test fail.** A test that can’t reach a rule says nothing about it.
- **Stop at every checkpoint.** The schedule and the steps are in “Checkpoints.” The first three set the size and order of the long run, so don’t plan past them in detail.
- **Write lessons down as they happen,** one line each in `docs/LESSONS.md`. The next session can’t see what this one learned.

**Stop and ask the maintainer** about:

- anything that loosens an allergen or a `contains`;
- retiring an entry;
- a new field, group, aisle, or allergen class;
- a trade name, or a word that may have become an ordinary name;
- a new entry whose names read today as a general parent, even when every warning stays: the line stops holding the parent’s other kinds, so the change report counts a loosening for each name, and one label covers the pull request. One pull request, with one label, may hold several such names when all that any of them loses is the general food it reads as today. A name that loses an allergen, meat, or alcohol goes in a pull request of its own. The maintainer decided this on 2026-12-28;
- a source that isn’t on the allowed list, or a change to the survey thresholds;
- the license, legal wording, or the trade-name list as a whole;
- a release.

Keep working on other batches while you wait.

## Releases, and what comes after

`tools/build.py` writes three files into `dist/`, with a SHA-256 for each: `ingredient-taxonomy.json` (every entry, each after all of its parents, with trade names added as aliases, and each `unknown` entry marked by its `basis`), `allergen-table.json`, and `substitutions.json`. Each keeps the top-level fields the seed’s file has, the `version` among them. Entries under one parent keep the order of their source file, because the app lists them in that order. The same source always gives the same bytes. A published release never changes; a correction is the next version.

The app ships one release inside each app version and doesn’t download updates on its own. Recipes keep the words and amounts they were written with, so a new release changes how a recipe is read, never what it says.

The Scullery project does the rest, in this order:

1. **The app adopts the catalogue** in version 1.1: weights, aisles, and substitutions all come from the release. Three things to raise with it: treating a curly apostrophe as a straight one; how a line picks a weight’s form; and reading the mark on an `unknown` entry, so that the entry is kept for the pantry and shopping list and its line is reported as one that couldn’t be checked, with the warnings the entry has (see “An `unknown` entry in the build”).
2. **Custom ingredients** in the app: a household adds its own, or changes one of ours, and catalogue updates still reach whatever it left alone.
3. **Public pages** on scullery.cc, made from the same files: a page per ingredient, search, and a “Suggest a change” link. They wait for the first release, since they show its data.
4. **Suggestions from the app,** sent only when the person chooses to. Each becomes an issue for review, never a direct change.
5. **Europe.** A second set of allergen classes over the same entries. Germany and France come first. We know of no label data in the public domain for either, so the catalogue’s license decides what can be surveyed there.

## Sources

- [FoodData Central API guide](https://fdc.nal.usda.gov/api-guide): the data is public domain, and the USDA asks to be credited
- [FoodData Central downloads](https://fdc.nal.usda.gov/download-datasets/): SR Legacy, April 2018, is the set with household measures; food and cup counts come from that file. Branded Foods is the set with label ingredient statements.
- [Branded Foods documentation](https://fdc.nal.usda.gov/docs/Branded_Foods_Documentation_Update_Dec2026.pdf): where the label data comes from, and how often it changes
- [21 CFR part 169](https://www.ecfr.gov/current/title-21/chapter-I/subchapter-B/part-169) and [9 CFR part 319](https://www.ecfr.gov/current/title-9/chapter-III/subchapter-A/part-319): examples of the federal standards of identity
- [27 CFR part 4](https://www.ecfr.gov/current/title-27/part-4) and [part 5](https://www.ecfr.gov/current/title-27/chapter-I/subchapter-A/part-5): the standards of identity for wine, in subpart C, and for distilled spirits, in subpart I
- [Codex Alimentarius standards](https://www.fao.org/fao-who-codexalimentarius/codex-texts/list-standards/en/): international standards for foods the federal ones don’t cover
- [FDA, Food Allergies](https://www.fda.gov/food/nutrition-food-labeling-and-critical-foods/food-allergies): the nine major allergens
- [The FDA’s questions and answers on allergen labeling](https://www.fda.gov/food/food-allergensgluten-free-guidance-documents-regulatory-information/frequently-asked-questions-food-allergen-labeling-guidance-industry): coconut and the tree nuts
- [Wikidata licensing](https://www.wikidata.org/wiki/Wikidata:Licensing): CC0 for its structured data
- [Open Food Facts terms](https://support.openfoodfacts.org/help/en-gb/12-api-data-reuse/94-are-there-conditions-to-use-the-api): attribution and share-alike
