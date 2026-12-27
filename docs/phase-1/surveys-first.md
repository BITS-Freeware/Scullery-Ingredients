# Surveys first: warnings added ahead of a batch

The roadmap’s “Surveys first” asks for a survey of each food whose test line the app reads in full and that still lacks an allergen class. Checkpoint 09 found that most of them had not been run. This page records the surveys run on 2026-12-27, over the download of 2026-10-29, and what each one added.

Nothing here reviews an entry. Each entry below is still a seed entry with no `basis`, and its batch files the survey, sets the level, and checks the names. What changed is `catalogue/allergens.json` alone: each class a survey shows is now listed for the entry, as possible. No warning was taken away, and no name moved.

## How to read the tables

- **Labels** gives the labels counted and their makers, as `tools/survey.py` counts them.
- **Declared** gives the labels that declare each class. A number in parentheses is the count of makers.
- **Added** gives the classes now listed as possible. A class the entry already held isn’t repeated.
- A class goes in when it meets the roadmap’s line for `mayContain`: 5% of the labels from two makers in a full survey of 20 labels or more, and any label in a smaller survey.
- The descriptions of the labels that declare an added class were read, and so were the labels left out for their aisle. Where they show something the numbers don’t, the note says so.

## Sauces, seasonings, and other pantry foods

| Entry | Terms | Labels | Declared | Added |
| --- | --- | --- | --- | --- |
| `oyster-sauce` | oyster sauce, oyster flavored sauce, oyster flavoured sauce | 11 from 8 | wheat 8, soy 5, fish 2, crustacean shellfish 2 | wheat, soy, fish, crustacean shellfish |
| `hoisin-sauce` | hoisin sauce, hoisin | 12 from 12 | soy 12, sesame 8, wheat 5 | sesame |
| `gochujang` | gochujang, gochujang sauce, gochujang paste, korean chili paste, korean hot pepper paste, korean red pepper paste, red pepper paste, gochu jang | 9 from 9 | soy 5, wheat 2, sesame 1 | wheat, sesame |
| `chili-oil` | chili oil, chili crisp, chilli oil, chili crunch, chile oil, chile crisp | 9 from 8 | sesame 4, soy 2 | sesame, soy, and peanuts on belief |
| `barbecue-sauce` | barbecue sauce, bbq sauce | 161 from 108 | soy 26 (20), fish 15, wheat 6, sesame 3, milk 3, egg 1 | soy |
| `teriyaki-sauce` | teriyaki sauce, teriyaki marinade | 53 from 43 | soy 51, wheat 36, sesame 16 (16), fish 1 | sesame |
| `ponzu` | ponzu, ponzu sauce | 1 from 1 | soy 1, wheat 1 | wheat |
| `xo-sauce` | xo sauce | 1 from 1 | soy 1, crustacean shellfish 1 | soy, and wheat on belief |
| `za-atar` | za’atar, zaatar, zatar, za atar | 6 from 6 | sesame 6 | sesame, and wheat on belief |
| `rice-wine` | shaoxing wine, shaoxing cooking wine, chinese cooking wine, rice cooking wine, rice wine | 3 from 2 | wheat 2 | wheat |
| `dashi` | dashi, dashi powder, dashi stock, bonito soup stock | 3 from 3 | fish 3, wheat 2, soy 1, milk 1 | wheat, soy, milk |
| `seitan` | seitan | 4 from 3 | wheat 4, soy 4 | soy |
| `hazelnut-spread` | hazelnut spread, chocolate hazelnut spread, hazelnut spread with cocoa | 32 from 17 | tree nuts 32, milk 29, soy 4 (3) | soy |
| `whipped-topping` | whipped topping | 65 from 26 | milk 63, soy 5 (4) | soy |

- **Oyster sauce.** The two labels that declare fish and crustacean shellfish are one maker’s. In a full survey of fewer than 20 labels any label counts.
- **Gochujang.** Most of the nine labels are sauces made with gochujang, and four declare nothing, though the paste is made with soybeans. The entry already held soy for certain. “Hot pepper paste” alone finds pepper pastes of other kitchens, so it isn’t a term.
- **Chili oil.** One more label, left out for its aisle, declares sesame. No label declares peanuts. Some chili crisps are made with them, and the survey is thin, so peanuts are listed on belief.
- **Za’atar.** All six labels declare sesame. The checker asks for a source on file before a made food holds a class for certain, so sesame is listed as possible until the spices batch files the survey. The same is true of the other levels a survey here could raise: milk in tortellini, ravioli, and whipped topping, and wheat in saltines and flour tortillas. Each already warns.
- **Wheat for za’atar and XO sauce** is on belief: some blends are cut with roasted wheat, and the sauce is seasoned with soy sauce.
- **Seitan.** “Vital wheat gluten” is a name of this entry, so it now warns of possible soy too. The one label sold under that name declares wheat alone. Giving it an entry of its own is for the pantry batch.

## Bread, crackers, and tortillas

| Entry | Terms | Labels | Declared | Added |
| --- | --- | --- | --- | --- |
| `bread` | sandwich bread, white bread, bread | 426 from 143 | wheat 413, soy 233, milk 57 (32), sesame 44 (29), egg 21 (21), tree nuts 3 | soy, milk, sesame, egg, for the entry alone |
| `whole-wheat-bread` | whole wheat bread, 100% whole wheat bread | 82 from 44 | wheat 82, soy 50, milk 7 (5), sesame 6 (6) | soy, milk, sesame |
| `bagel` | bagels, plain bagels, bagel | 72 from 45 | wheat 66, soy 16 (11), sesame 13, egg 3, milk 3 | soy |
| `croissant` | croissants, croissant, butter croissants | 33 from 15 | wheat 33, milk 32, egg 20, soy 16 (8), fish 1 | egg, soy |
| `sourdough` | sourdough bread, sourdough | 73 from 44 | wheat 70, soy 13 (8), milk 6 (5), sesame 1 | soy, milk |
| `baguette` | baguette, french baguette, baguettes | 35 from 27 | wheat 30, soy 5 (4), sesame 2 (2), egg 1 | soy, sesame |
| `brioche` | brioche, brioche bread, brioche loaf | 31 from 19 | wheat 31, milk 24, egg 20, soy 11 (6) | soy |
| `challah` | challah, challah bread | 15 from 10 | egg 15, wheat 12, sesame 2 (2), soy 1 | sesame, soy |
| `pita` | pita bread, pita, pita pockets | 21 from 16 | wheat 21, milk 2 (2), soy 1 | milk |
| `naan` | naan, naan bread | 17 from 8 | wheat 16, milk 13, egg 7 (3), soy 1, sesame 1 | egg, soy, sesame |
| `english-muffin` | english muffins, english muffin | 50 from 33 | wheat 48, soy 20 (11), milk 16 (8), egg 2 | soy, milk |
| `ciabatta` | ciabatta, ciabatta bread, ciabatta rolls | 42 from 29 | wheat 41, soy 3 (3) | soy |
| `rye-bread` | rye bread, jewish rye bread, seeded rye bread | 46 from 29 | wheat 42, soy 13 (7), milk 1 | soy |
| `flatbread` | flatbread, flat bread, flatbreads | 26 from 19 | wheat 23, soy 8 (5), sesame 5 (3), milk 4 (3), egg 2 (2) | soy, milk, egg |
| `breadcrumbs` | breadcrumbs, bread crumbs, plain bread crumbs, plain breadcrumbs | 75 from 46 | wheat 68, soy 40, milk 39, sesame 37, egg 15 (11) | soy, milk, sesame, egg |
| `cracker` | saltine crackers, saltines, crackers | 316 from 101 | wheat 308, soy 157, milk 90 (18), sesame 20 (12), egg 4 | soy, milk, sesame |
| `graham-cracker` | graham crackers, graham cracker crumbs, graham cracker | 22 from 15 | wheat 21, soy 10 (8), milk 2, egg 1 | soy |
| `tortilla` | flour tortillas, flour tortilla | 110 from 67 | wheat 108, soy 9 (7), milk 2, egg 1 | soy |

- **Plain bread warns for itself alone.** The four classes are listed in `exactMayNodes`, so a line that reads as bread and names no kind warns, and each kind under bread warns of what its own labels show. White and sandwich bread alone, 143 labels from 55 makers, declares soy on 105, milk on 20, and sesame on 11. French, Italian, and crusty bread, 54 from 36, declare soy on 25, sesame on 7, and milk on 4.
- **Egg for plain bread** is just under the line, at 21 of 426 labels, each from a different maker. It is listed because brioche, challah, buns, and croissants are kinds of bread that hold egg, and a line that says only “bread” may be one of them.
- **Flatbread gets no sesame.** Four of the five labels that declare it are sesame or “everything” flatbreads, which a line would name. The milk and egg are mostly on flatbreads sold as naan, which a cook may well mean.
- **Focaccia** has two labels, and both declare wheat alone. Nothing was added.
- **Panko** is a name of `breadcrumbs`. Its own 29 labels from 20 makers declare soy on 4, milk on 3, and egg on 2, and none declares sesame. It warns of sesame with the entry.
- **Saltines** are a name of `cracker`. Their own 68 labels from 44 makers declare soy on 14 and milk on 4, and none declares sesame. Much of the milk in the wider survey is on cheese crackers.
- **Corn tortillas** are a name of `tortilla`. Their own 54 labels from 36 makers declare wheat on 4 and no soy. They warn of soy with the entry until the batch gives them an entry.
- **Buns** already held soy, sesame, milk, and egg as possible. Their 218 labels from 58 makers bear each out.

## Stock, broth, and bouillon

| Food | Terms | Labels | Declared |
| --- | --- | --- | --- |
| Chicken bouillon | chicken bouillon, chicken bouillon cubes, chicken bouillon cube, chicken flavor bouillon, chicken flavored bouillon | 33 from 18 | soy 6 (6), wheat 4 (3), milk 2 (2) |
| Beef bouillon | beef bouillon, beef bouillon cubes, beef flavor bouillon, beef flavored bouillon | 22 from 17 | soy 14 (13), wheat 3 (2), milk 1 |
| Vegetable bouillon | vegetable bouillon, vegetable bouillon cubes, vegetarian bouillon | 2 from 2 | nothing |
| Chicken broth | chicken broth, chicken stock | 150 from 61 | wheat 2, soy 2 |
| Beef broth | beef broth, beef stock | 81 from 37 | soy 4, wheat 3, sesame 2 |
| Vegetable broth | vegetable broth, vegetable stock | 40 from 24 | nothing |
| Bone broth | bone broth, chicken bone broth, beef bone broth | 69 from 36 | nothing |

- **Plain stock now warns of possible soy, wheat, and milk, for itself alone.** “Bouillon,” “bouillon cube,” and “stock cube” are names of `stock`, and dashi is a kind of it. Cartons of broth rarely declare anything, so chicken stock, beef stock, and vegetable stock don’t take the warning.
- **“Chicken bouillon” and “beef bouillon” still give no warning.** They are names of chicken stock and beef stock. An entry of their own takes a name away from those entries, which the change report counts as a loosening, so it follows in a pull request that needs the maintainer’s label.

## Left for later

- **Spring roll wrappers** are a name of rice paper. Of its five labels, four declare nothing, three of them sold as rice paper, and one wheat pastry wrapper declares wheat and soy. Listing rice paper would put a false wheat warning on rice paper, so the wrapper gets an entry of its own, in the pull request with bouillon.
- **Coconut yogurt** reads as coconut and yogurt, and warns of milk for certain. Two of its 10 labels declare milk. An entry of its own lowers that warning, so it is the maintainer’s to decide, with the dairy batch.
- **Amaretto** reads as liqueur. No label is sold under the name, since spirits aren’t in the label data. It waits for the drinks batch.
- **Chili oil and rice wine** each draw a checker warning, because oil and wine give no warning and a kind under them now does. Both go away when the two entries move as the Phase 1 table says.
