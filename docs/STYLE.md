# How to write an entry

[ROADMAP.md](ROADMAP.md) has the rules. This page shows how to apply them when you name, place, and source an entry, with worked examples at the end. Where the two disagree, the roadmap wins, and the disagreement is a line for [LESSONS.md](LESSONS.md).

The examples show the shape of an entry and the reasoning behind it. They aren’t data. Each fact in them says where it came from, and nothing goes from this page into the catalogue: an entry’s own sources are opened for that entry.

## Before you write

Ask one question of every entry: would this hide something from someone with an allergy? Then work in this order.

1. **Find out what is there.** Search the catalogue for the name and for each word in it. `python3 tools/check.py` and the files under `catalogue/ingredients/` are the record, not memory.
2. **Read the name as the app would.** The app takes, at each word of a line, the longest name it knows. “Ice cream” is an entry, so the line reads as ice cream. Take the entry away and the same line reads as ice and as cream. A new name changes how lines that hold it are read, and so does a removed one.
3. **Decide the basis** before the contents: `whole`, `defined`, `surveyed`, or `unknown`. The basis says what evidence the entry needs.
4. **Write the entry**, run the checks, and read the change report: `python3 tools/report.py --base` with a copy of `main`. Whatever it lists as a loosening needs the maintainer.

## Names

- **`id`:** lowercase words joined by hyphens, from the US English name, singular. An ID is permanent. Seed IDs stay as they are, odd ones included.
- **`name`:** the US English name, singular, as a cook writes it.
- **`aliases`:** what else cooks write for the same food: regional names, other spellings, and common romanized names. An alias is the same food. A food that differs in what it holds is another entry.
- **Leave out** an alias that only adds a preparation word, such as “minced garlic”. The app skips those words. Such an alias also takes the words a longer name needs (example 11).
- **One name, one entry.** When cooks use one word for two foods, US usage wins: “coriander” is the seed and “cilantro” the leaf. When the word truly can’t say, the entry is a general one that lists what it may be in `mayContain`.

Three things follow from how the app splits words:

- **Hyphens and straight apostrophes are part of a word.** Give both spellings of a hyphenated name: “half-and-half” and “half and half”. One kind needs a single spelling: a hyphen before “covered”, “coated”, “dipped”, “filled”, “stuffed”, “crusted”, “glazed”, or “topped” is read as a space.
- **Six marks end a name:** a comma, a semicolon, a slash, parentheses, square brackets, and a plus sign. No name is read across one, so a name never holds one, and the checker refuses it. An ampersand is the word “and”: “half & half” reads as “half and half” does, with no alias of its own.
- **Any other mark is read as a space, a curly apostrophe included.** A phone types a curly one. Where a line with the curly one would go unread or lose its food, the name gets an alias with a space in its place, and one with nothing if cooks write it so: “za’atar”, “za atar”, and “zaatar”. A phone’s curly “za’atar” then reads as “za atar”. Where the food is read anyway, leave the spaced alias out (example 3).
- **Some plurals fold to a word the singular doesn’t.** “Olives” becomes “olif”, and “cookies” becomes “cooky”. List the plural as an alias. The checker warns when one is missing.

A new alias on an older entry is listed in `aliasesSince` with the catalogue version that added it, so that an older app, which doesn’t have the alias, isn’t told it does.

An alias can’t be the entry’s own ID: the app refuses it. So an entry whose name is its ID keeps that name. To add a more exact name, add it as an alias.

## Where an entry goes

- **The parent test.** Put B under A only when a recipe that asks for A is satisfied by B. Chicken thighs pass under chicken. Almond flour fails under flour.
- **When it fails,** the parent is a group, and the entry says what it contains.
- **A second parent** goes in `alsoUnder` when the item is truly both, which means it passes the parent test under each. Chicken sausage doesn’t: a recipe that asks for chicken isn’t satisfied by it, so it sits under sausage alone and contains chicken.
- **A parent’s `contains` reaches its children.** Its `mayContain` doesn’t. A new entry under a parent that says `mayContain` restates each item as `contains` or `mayContain`.
- **A plain parent warns only of what its class entries hold.** The app gives plain “bread” no egg warning though brioche, under it, contains egg. When a child holds an allergen that its parent doesn’t warn of, say `mayContain` on the parent. The checker warns of a parent that lacks one (`parent-lacks`). Each new child of that parent then restates the item.
- **A parent’s warning also shows on a line that names a kind and then the parent’s word,** unless that whole phrase is a name of the kind. A child doesn’t take its parent’s `mayContain`, but “gouda cheese” reads as gouda and cheese, so an egg warning on plain “cheese” would show there, though not on “gouda” or on “cheddar cheese,” which is a name of cheddar. When the few kinds that hold the allergen warn under their own names and the parent’s own survey doesn’t show it, the parent may stay as it is. That is the maintainer’s decision, and its reason goes in `tests/parent-reasons.json`, where the checker prints it beside the warning. A general food and its kinds each need their own survey.
- **`aisle`** is given only where it differs from the parent’s.
- **Moving an entry** changes what it holds and what its old parent may be. The change report lists both.

## What an entry holds

| Basis | Use it for | What it needs |
| --- | --- | --- |
| `whole` | One plant, animal, or mineral food, or a plain cut or form of it | Nothing |
| `defined` | A made food whose contents follow from a standard | The standard in `sources`, opened for this entry and cited by its own section, such as 21 CFR 169.140 for mayonnaise |
| `surveyed` | A made food that makers make differently | A record in `evidence/`, written by `tools/survey.py` |
| `unknown` | Not established yet | Nothing. The build keeps it and marks it, and the app can’t check its lines. |

- **A made food is never `whole`.** It has a recipe of its own: a sauce, paste, mix, dough, baked good, cured meat, or stand-in.
- **A plain part of one food may be `whole` and say what it contains.** Egg yolk is separated from egg and nothing more, so it is `whole`, sits under the group for eggs, and has `contains: ["egg"]`. That takes one `contains`, of a `whole` food that the entry’s own name names. It holds only for a part that is cut, separated, or dried. Ground, pressed, and rendered foods are made foods. The checker warns of each such entry (`whole-part`), and the pull request says why it is a plain part.
- **Every made food needs a standard or a survey,** even one whose name says what is in it. One with neither stays `unknown`.
- **`contains`** is what the food always holds. **`mayContain`** is what common versions hold. When unsure, say `mayContain`.
- **A `mayContain` may be added on belief.** It is listed in `STATUS.md`, and only a source removes it.
- **A `contains` needs a source,** unless a name of what it holds appears as whole words in the entry’s own name.
- **A listing in a class’s `nodes` needs a source too,** with the claim `allergen:` and the class, unless the class is named in the entry’s name. A listing in `mayNodes` may rest on belief.
- **Nothing here says a food is safe or free from anything.** An entry with no warning is a whole food, or a made food whose definition or full survey shows nothing to declare.
- **`unknown` is not a place to park a seed entry.** It stays in the build with its names and its warnings, and the app reports its lines as ones it couldn’t check, which helps nobody who cooks from them. Give an entry a basis whenever a standard or a survey allows one. An `unknown` entry keeps every warning it had, no `whole`, `defined`, or `surveyed` entry may contain it, and no swap names it. The change report lists every entry whose basis becomes `unknown`.

Sources, in the roadmap’s order: a federal standard of identity; a Codex standard where there is none; a label survey. A source is a link, its title, the date it was read, and the claim it backs: `contains:egg`, `mayContain:pork`, `allergen:wheat`, `allergen-may:milk`, or `made-of`. Take the fact and never the wording.

## What needs the maintainer

The roadmap’s list under “How to work” is the full one. Stop and ask before:

- anything that loosens an allergen or drops a `contains`, a move or a new name that the change report lists among them;
- retiring an entry;
- a new field, group, aisle, or allergen class;
- a trade name, or a word that may have become an ordinary name;
- a source that isn’t on the allowed list, or a change to the survey thresholds;
- a release.

A new group is the one to watch here: “the parent becomes a group” means a group that exists. The `shrank` check holds a pull request until the maintainer has added the label its report names.

## Worked examples

### 1. A brined food, and its plural: olive

```json
{
  "id": "olive",
  "kind": "ingredient",
  "name": "olive",
  "parentId": "produce",
  "aliases": ["olives", "kalamata olive", "kalamata olives", "black olive", "black olives", "green olive", "green olives"],
  "basis": "surveyed",
  "aisle": "Canned & Jarred",
  "since": 1
}
```

- **Basis:** one plant food, but it comes brined or cured, so it is a made food and `surveyed`. Its record in `evidence/` counts 357 labels from 110 makers, and none of the nine allergens reaches the threshold, so the entry lists no contents. A plant food with nothing added, such as an onion, is `whole` and needs no source. Giving an entry its basis fixes one of the seed’s listed faults, and the line for it comes off `tests/seed-faults.json` in the same pull request.
- **Names:** “olives” is listed because it folds to “olif”, which isn’t “olive”. Without the alias, the line “olives” goes unread. Most plurals need no alias: “onions” folds to “onion”.
- **Every alias of the seed stays.** A removed name changes how lines read: without “black olive”, the line “black olive oil” reads as olive oil alone, and the change report lists what the old reading held.
- **Aisle:** it differs from the parent’s, so it is given.
- **Where the facts come from:** the folding rule in the roadmap, the seed’s own entry, and the survey.

### 2. A name with an apostrophe, and a mix that looks plain: za’atar

Where the entry is headed, once its survey is on file:

```json
{
  "id": "za-atar",
  "kind": "ingredient",
  "name": "za'atar",
  "parentId": "spice",
  "aliases": ["zaatar", "za atar"],
  "basis": "surveyed",
  "contains": ["sesame-seed"],
  "since": 1,
  "aliasesSince": {"za atar": 3}
}
```

- **Names:** a phone types a curly apostrophe, which the app reads as a space, so the line reads as “za atar”. That alias catches the line in the app, and “zaatar” catches the spelling without one.
- **Basis:** a spice mix has a recipe, so it is a made food and never `whole`, though it sits among spices that are.
- **First, the belief.** The seed records nothing. The belief that it holds sesame goes in as `mayContain` at once, since that only tightens and needs no source. The entry has no basis yet, and its line on the list of the seed’s faults stays.
- **Then the survey.** The pilot found 6 labels from 5 makers, a thin survey, and every one listed sesame. Every label of a thin survey of 5 or more supports `contains`. So once `tools/survey.py` has written `evidence/za-atar.json`, the entry becomes `surveyed`, the `mayContain` becomes `contains`, and the fault comes off the list. A thin survey can’t clear the other eight classes, and it doesn’t have to: the entry carries a warning.
- **Not `unknown`.** Marking it `unknown` in the meantime would have the app report every za’atar line as one it couldn’t check, when a survey can settle it.
- **Where the facts come from:** the pilot’s results, which Phase 0, step 6 runs again.

### 3. A name that is the ID: milk

```json
{
  "id": "milk",
  "kind": "ingredient",
  "name": "milk",
  "parentId": "dairy",
  "aliases": ["dairy milk", "cow's milk"],
  "basis": "whole",
  "since": 1
}
```

- **The wish:** a more exact name, “cow’s milk”, since oat milk and soy milk are entries too.
- **Why the name stays:** renamed, the entry would need “milk” as an alias so that the plain line still reads. The app refuses an alias that is the entry’s own ID, and the ID can’t change. So the name stays “milk”, and the exact name is an alias.
- **The apostrophe:** no alias with a space. A phone’s curly “cow’s milk” reads as “cow s milk”, and the app finds milk in it and leaves “cow s” over. The food is read, so the alias isn’t needed.
- **What the alias would cost:** a longer name is taken first, so a line such as “cow s milk powder”, which reads as milk powder, would read as milk with “powder” left over. The milk warning would stay, and the reading would be narrower. The change report listed four such lines when the alias was tried. Read the report for every new alias that ends in a word other names begin with.
- **Where the facts come from:** the checker’s rule `alias-is-id`, which mirrors the app, the app’s reader run on both lines, and the change report run on the alias when it was tried.

### 4. A made food with a standard: mayonnaise

```json
{
  "id": "mayonnaise",
  "kind": "ingredient",
  "name": "mayonnaise",
  "parentId": "condiment",
  "aliases": ["mayo"],
  "basis": "defined",
  "contains": ["egg"],
  "sources": [
    {
      "claim": "contains:egg",
      "url": "https://www.ecfr.gov/current/title-21/chapter-I/subchapter-B/part-169/subpart-B/section-169.140",
      "title": "21 CFR 169.140, Mayonnaise",
      "read": "2026-12-24"
    },
    {
      "claim": "allergen:egg",
      "url": "https://www.ecfr.gov/current/title-21/chapter-I/subchapter-B/part-169/subpart-B/section-169.140",
      "title": "21 CFR 169.140, Mayonnaise",
      "read": "2026-12-24"
    }
  ],
  "since": 1
}
```

- **Basis:** the federal standard of identity for mayonnaise requires an ingredient that contains egg yolk. That makes the entry `defined`, and the egg a `contains`.
- **Two claims, one source.** The seed lists mayonnaise in the egg class’s `nodes` as well, and that listing needs its own claim, `allergen:egg`.
- **Optional ingredients:** a definition sets `mayContain` for the optional ingredients it names. This one names salt, sweeteners, spices, and a few additives, and ties none of those to one of the nine classes. It also requires a vegetable oil without naming the plant, and allows natural flavorings and lecithin. A broad term like these clears nothing: peanut oil and sesame oil are vegetable oils. The reviewer decides whether it calls for a `mayContain`, and the entry says so in its pull request.
- **The stand-in:** vegan mayo is its own entry. It is never an alias here, because it differs in the one thing this entry is sure of.
- **Where the facts come from:** the standard, opened on the date in the entry.

### 5. A made food named for what it holds: peanut butter

```json
{
  "id": "peanut-butter",
  "kind": "ingredient",
  "name": "peanut butter",
  "parentId": "condiment",
  "aliases": ["creamy peanut butter", "natural peanut butter"],
  "basis": "defined",
  "contains": ["peanut"],
  "sources": [
    {
      "claim": "made-of",
      "url": "https://www.ecfr.gov/current/title-21/chapter-I/subchapter-B/part-164/subpart-B/section-164.150",
      "title": "21 CFR 164.150, Peanut butter",
      "read": "2026-12-24"
    }
  ],
  "since": 1
}
```

- **What the name settles:** “peanut” appears as a whole word in the entry’s own name, so `contains` needs no source of its own.
- **What the name doesn’t settle:** anything else in the jar. A name never shows that a made food holds nothing else, so the name alone doesn’t make the entry `defined`, and the checker refuses one that rests on it.
- **Basis:** peanut butter has a standard of identity, 21 CFR 164.150, and the entry cites it with the claim `made-of`. The standard allows seasoning and stabilizing ingredients up to a tenth of the weight, and the reviewer decides whether those call for a `mayContain`.
- **With no standard:** a food named for what it holds that has no standard needs a label survey. Until it has one, it stays `unknown`.
- **A name can also mislead.** “Butter” is in the name too, and the entry is not under butter and doesn’t contain it. The parent test and `contains` decide what an entry holds, never the words of its name.
- **Where the facts come from:** the standard’s page, and the roadmap’s rule on names.

### 6. The parent test fails: almond flour

The seed has it under `flour`:

```json
{
  "id": "almond-flour",
  "kind": "ingredient",
  "name": "almond flour",
  "parentId": "flour",
  "aliases": ["almond meal", "ground almond"],
  "contains": ["almond"],
  "since": 1
}
```

- **The test:** a recipe that asks for flour is not satisfied by almond flour. It fails.
- **The fix:** the parent becomes a group, here `baking`, and the entry keeps `contains: ["almond"]`, which is what gives it the tree-nut warning. “Almond” is a whole word of its name, so the `contains` needs no source.
- **The basis:** the name doesn’t settle it. An entry that contains another is a made food to the checker, and every made food needs a standard or a survey. If no standard defines almond flour, the entry needs a label survey, and its basis is `surveyed` once `tools/survey.py` has written `evidence/almond-flour.json`. The survey goes in the same pull request as the move: a seed entry can’t be left `unknown` while its line would read as other entries.
- **In the files:** an entry comes after its parent, and `baking` is in another file, so the entry moves to that file. The checker refuses it otherwise. Its aisle changes with its parent, from the pantry’s to the baking group’s, which suits it. Give `aisle` when the new parent’s is wrong.
- **What stays to do:** the seed also lists almond flour in the tree-nut class’s `nodes`, and that listing needs a source of its own, `allergen:tree-nuts`. Its fault stays on the list until one is cited.
- **What the move costs:** the entry stops being flour. Plain flour also loses its “may contain tree nuts” warning, which it had only because almond flour sat under it. The change report lists that under “Allergen warnings lost”. Say so in the pull request.
- **Who decides:** the maintainer. Rule 3 lets a move that fails the parent test go ahead on the approval and the reason, without a source, when it loses only the old parent itself. Here plain flour loses a warning too, and rule 3 covers that as well: no source is needed, because almond flour was the warning’s only cause and keeps the allergen itself. The approval and the reason are still needed, and `shrank` waits for the label.
- **Where the facts come from:** the roadmap’s own example of the parent test.

### 7. One parent, and a parent that says “may”: chicken sausage

```json
{
  "id": "chicken-sausage",
  "kind": "ingredient",
  "name": "chicken sausage",
  "parentId": "sausage",
  "aliases": ["chicken italian sausage", "chicken apple sausage"],
  "contains": ["chicken"],
  "mayContain": ["pork", "beef"],
  "since": 1
}
```

- **Parent:** sausage alone. A recipe that asks for sausage is satisfied by it, and one that asks for chicken isn’t, so chicken is something it contains and not a second parent. Someone who leaves out chicken still finds it, through `contains`.
- **Restating:** `sausage` says it may contain pork, beef, chicken, turkey, and lamb. A child doesn’t inherit that. Chicken is certain, so it is a `contains`. Each of the others is restated as `mayContain` unless a full survey of the entry rules it out. This entry’s survey is full, with 50 labels from 30 makers. Of them, 24 list a pork or hog casing, from 17 makers, so pork is restated. Two list a beef collagen casing, from two makers, which is under one label in twenty. But two more, from the same two makers, list a collagen casing and name no animal, so the survey doesn’t rule beef out, and beef is restated. Two labels from one maker list a lamb casing and none lists turkey, so those two aren’t. Without a full survey, all four would be restated, because no source rules one out.
- **Basis:** none is shown, because none is settled. A sausage is a made food, so it is never `whole`. It becomes `defined` or `surveyed` when a standard or a survey is on file, and until then it keeps its line on the list of the seed’s faults. It isn’t marked `unknown` while a standard or a survey can settle it: the app couldn’t check a line that names it.
- **Where the facts come from:** the seed’s `sausage` entry, the roadmap’s rule on `mayContain`, and the labels counted in `evidence/chicken-sausage.json`, read on 2026-12-27.

### 8. One word, several foods: rice wine

The seed has one entry, under `wine`, with “shaoxing wine” and “chinese cooking wine” as aliases. Mirin and sake are entries of their own.

- **The parent test:** a recipe that asks for wine is not satisfied by rice wine. It fails, so the parent should be a group. Moving it is a loosening for the maintainer, as in example 6.
- **One food per entry:** “rice wine” is a general word. Shaoxing wine is one food it can mean, and “chinese cooking wine” raises the same question. If an alias differs from the entry in what it holds, the alias is wrong, and that food needs its own entry with a new ID.
- **Do they differ?** The belief is that Shaoxing wine often holds wheat. A belief is enough for a “may” and for nothing stronger. So the careful order is: list `rice-wine` under the wheat class’s `mayNodes` now, which only tightens; survey the labels; then split the entry if the survey shows a difference.
- **The general entry** that remains lists what it may be in `mayContain`, as “stock” does.
- **What the split does to lines:** “shaoxing wine” stops reading as `rice-wine` and reads as the new entry. The change report reads the name both ways and lists anything the old reading held that the new one doesn’t.
- **Where the facts come from:** the seed’s entries. The wheat is a belief, marked as one.

### 9. A food that makers make differently: soy sauce

- **Basis:** `surveyed`. `tools/survey.py` writes `evidence/soy-sauce.json`: the data’s date, the search terms, the count of labels and makers, how many declared each class, and the records’ numbers. The entry carries no figures of its own.
- **What the pilot found:** 74 labels from 38 makers, a full survey. Soy on enough of them for `contains`, and wheat on enough for `mayContain` only.
- **What the seed says:** soy sauce is listed under the wheat class’s `nodes`, which is “contains”. That is stricter than the labels. A survey never removes what the seed records, so wheat stays “contains” unless the maintainer approves the loosening.
- **The alias:** “tamari” is an alias, and tamari is often made without wheat. As an alias it shares the entry’s wheat warning, which over-warns and hides nothing. Its own entry would need its own survey.
- **A thin survey is different.** Red curry paste had 5 labels from 4 makers in the pilot, and none listed shrimp, though many such pastes hold shrimp paste. A thin survey can add a warning and can never clear a food. The seed’s `mayContain` for shrimp and fish stays.
- **Where the facts come from:** the pilot’s results and the roadmap’s thresholds.

### 10. A trade name

The seed lists “nutella” as an alias of its hazelnut spread. It is a brand.

- **Out of the entry.** No brand name appears in an entry. The alias comes out, and the fault comes off `tests/seed-faults.json`.
- **In one pull request.** Taken out alone, the name goes unread, and its line loses the milk and tree-nut warnings it had. So the alias leaves in the same pull request that adds the trade-name line, or it stays until then.
- **Into `catalogue/trade-names.json`, perhaps.** A trade name earns a line there when cooks write it as the ingredient, it is in the test lines, and the line would otherwise be unread. The line gives the name, the entry for that kind of food, the Branded Foods record that was checked, and the version.
- **The entry must cover the product.** The name ships only when its entry holds, or may hold, everything that record declares. Where the product holds more, the entry gains a `mayContain`, or the product gets its own generically named entry.
- **Who decides:** the maintainer reviews every trade name before it is added. A word that has become the ordinary name of a food is an alias like any other, and the maintainer decides which words those are.
- **Where the facts come from:** the roadmap’s section on trade names, and the seed.

### 11. An alias that takes a longer name’s words: unsweetened coconut

The seed lists “unsweetened coconut” as an alias of `coconut`.

- **What it does:** the app takes the longest name at each word. In “unsweetened coconut milk” it finds “unsweetened coconut” first, and “milk” is left to read on its own. So the line reads as coconut and milk, and warns of milk, though `coconut-milk` is an entry.
- **What the alias adds:** nothing. Without it the app still reads “unsweetened coconut” as coconut, since it skips the first word.
- **The fix:** the alias comes out. “Unsweetened coconut milk” then reads as coconut milk.
- **What the change report says:** tried on a copy, with the seed’s “blanched almond” taken out as well, it lists 71 loosenings. Each is a line that read as two foods and now reads as the one it names: “unsweetened coconut cream” no longer holds milk, and “blanched almond flour” no longer may hold wheat. Every one of those losses is right, and every one still needs the maintainer’s label. The pull request says, for each kind, why the old reading was wrong.
- **What it doesn’t fix:** “blanched” isn’t a word the app skips, so “blanched almonds” then reads as almond with a word left over. The warning stays.
- **The test lines catch these.** A line such as “unsweetened coconut milk”, with milk in its `not` column, is misread until the alias is gone.
- **Where the facts come from:** the seed’s entries, the app’s reader, and the change report, each run on 2026-12-24.

### 12. A plain name that is also a jar: horseradish

The seed lists “prepared horseradish” as an alias of `horseradish`, a `whole` root.

- **What is wrong:** the jar is a made food. Of 33 labels from 22 makers, 4 from 3 makers declare egg, and horseradish sauce nearly always does (16 of 18 labels). A line that named either read as the root and warned of nothing.
- **The fix, in three parts:** `prepared-horseradish` and `horseradish-sauce` are entries of their own, each `surveyed` and each containing `horseradish`. The alias leaves the root. The root stays `whole` and is listed in egg’s `exactMayNodes`, because cooks write “horseradish” for the jar too, and three of the four labels that declare egg are named “extra hot horseradish”, which reads as the root.
- **Read the survey’s samples.** The first survey used the bare term “horseradish”, which drew in sauces, and it said that 17 of 51 labels declare egg. Terms for the jar alone gave 4 of 34, and 4 of 33 once the survey tool set a sauce aside.
- **A name that holds an allergen’s word stays out.** “Cream style horseradish” and “horseradish cream” were tried as names of the sauce. Each takes “cream” out of the line, so a line that held milk for certain held it only as possible, and the change report listed 710 such lines. The names came out. “Cream-style horseradish”, with the hyphen, takes no word from another entry and stayed.
- **What the test lines expect:** “horseradish” and “extra hot horseradish” may hold egg, and “cream style horseradish” holds milk and may hold egg.
- **Where the facts come from:** the records in `evidence/`, the app’s reader, and the change report, each run on 2026-12-25.

### 13. Before you add a name

A new name changes how other lines read, because the app takes the longest name at each word. Each point below went wrong once in Phase 1.

- **Read the plural.** “Olives” folds to “olif,” so the name “cheese-stuffed olive” alone left “cheese-stuffed olives” reading as plain olive. The plural is listed as a name too. Write the test line the way a cook writes it.
- **Read it joined by a hyphen.** A hyphen makes one word of two, so “almond-coconut flour” read as plain flour, and “almond-flour tortillas” as a tortilla with no tree-nut warning. Each spelling a cook writes is a name. Only a hyphen before a coating word, such as “covered” or “stuffed,” reads as a space, so “yogurt-covered raisins” needs no second spelling.
- **Ask what else a short name means.** With “soy” as a name of soybean, “2 tablespoons soy” read in full as soybean and gave no wheat warning, though the cook means soy sauce. A line read in full looks checked. The entry now says it may hold wheat.
- **Take no word from a stronger entry.** “Milk chocolate covered cherry,” as a name of a coated cherry that only may hold milk, would have taken the line from milk chocolate, which holds milk for certain. The change report caught it, and the entry was dropped. Example 12 has another.
- **A preparation word in a name catches the cook’s own preparing.** The app carries a word across a comma, so with the name “mashed potato” the line “2 potatoes, mashed” reads as the made food and gains its possible milk and soy. A name of that shape has a cost. The pull request states it, and the maintainer chooses.
- **A number in a name catches amounts.** “1:1 flour” can’t be a name: the app reads “1:1” as two numbers, and the name would also catch “1 1/2 cups flour.” The name is “1-to-1 flour.” Read a few ordinary lines with amounts whenever a name starts with a number.
- **Expect the change report to count made-up lines.** A new name followed by a word that starts another name makes a line the report counts as a loosening: “fried onion powder” read as onion powder, and “cheese-stuffed olive oil” as olive oil. Nobody writes such lines, and the pull request still needs the label. The roadmap’s “Stop and ask the maintainer” says when several such names may share one pull request and one label, and when a name needs its own.
- **Keep a move and a new entry under one parent apart.** A new entry for a name of a parent, in the same pull request as a move of another entry out of that parent, makes the change report count loosenings on lines it makes up from the new names. Give the move and the new entry a pull request each.
- **A name that moves takes the new entry’s contents.** “Korean chili paste” became a name of gochujang, which didn’t say that it holds the pepper, so the line lost it. Before a name moves, compare what the two entries hold, and read the same words with one more word among them: “Korean red chili paste” still read as plain chili paste.
- **A preparation word before a name can make a new name.** “Frozen yogurt” took “yogurt” out of “frozen yogurt-covered raisins.” The older entry got the longer names, and the line kept its soy. The app also skips such a word, so a new name for the raw or cut kind takes the roasted kind with it: with “sliced almond” as a name that doesn’t warn of peanuts, “roasted sliced almonds” would have lost the warning too.
- **Fix a nearby line that now warns of more in the same pull request.** “String cheese sticks” warned of possible wheat once cheese sticks had an entry. Taking a warning back later counts as a loosening.
- **Read the change report before the checker’s tally.** The report is what shows a line that lost a warning.
- **Where the facts come from:** the dated lines in [LESSONS.md](LESSONS.md), and the app’s reader, run on 2026-12-27.
