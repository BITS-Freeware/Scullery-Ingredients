"""tools/survey.py: how a label is read, which labels count, and what the
record holds. The data is a download, so these tests write a small one."""

import csv
import os
import subprocess
import sys
import tempfile
import unittest

import helpers
import catalogue
import check
import rules
import survey

FOOD = ["fdc_id", "data_type", "description"]
BRANDED = ["fdc_id", "brand_owner", "brand_name", "subbrand_name", "gtin_upc", "ingredients",
           "branded_food_category", "modified_date", "available_date", "market_country",
           "discontinued_date"]


def label(number, description, ingredients, maker="Acme", barcode=None, category="Sauces",
          date="2024-05-01", country="United States", discontinued=""):
    return ({"fdc_id": str(number), "data_type": "branded_food", "description": description},
            {"fdc_id": str(number), "brand_owner": maker + " Foods Inc", "brand_name": maker,
             "subbrand_name": "", "gtin_upc": barcode or f"000{number}", "ingredients": ingredients,
             "branded_food_category": category, "modified_date": date, "available_date": date,
             "market_country": country, "discontinued_date": discontinued})


def write_data(folder, labels, name="FoodData_Central_branded_food_csv_2026-10-29"):
    data = os.path.join(folder, name)
    os.makedirs(data)
    for file, columns, rows in (("food.csv", FOOD, [one for one, _ in labels]),
                                ("branded_food.csv", BRANDED, [two for _, two in labels])):
        with open(os.path.join(data, file), "w", encoding="utf-8", newline="") as handle:
            out = csv.DictWriter(handle, columns, quoting=csv.QUOTE_ALL)
            out.writeheader()
            out.writerows(rows)
    return data


class ReadingTests(unittest.TestCase):
    """One label for each way of reading one wrongly."""

    CASES = [
        # (ingredients, what it declares, why)
        ("Soybean oil, egg yolks, vinegar, natural flavor (contains mustard).", {"egg"},
         "a note inside parentheses isn't the label's statement, and soybean oil isn't soy"),
        ("Water, sugar, salt. Contains: wheat, soy.", {"wheat", "soy"},
         "a statement adds what the list doesn't show"),
        ("Wheat flour, sugar. Contains: milk.", {"wheat", "milk"},
         "a statement never replaces the list"),
        ("Sugar, cocoa butter, coconut milk, cream of tartar, peanut butter.", {"peanuts"},
         "names that hold a class word and aren't that class"),
        ("Almond milk (water, almonds), cashew butter.", {"tree-nuts"},
         "almond milk is a tree nut and not milk"),
        ("Soy milk, soy lecithin.", {"soy"}, "soy milk is soy and not milk"),
        ("Tomatoes, salt. May contain traces of peanuts and tree nuts.", set(),
         "a precautionary line is ignored"),
        ("Chili, vinegar. Manufactured in a facility that also processes milk and eggs.", set(),
         "so is a line about the facility"),
        ("Contains 2% or less of: salt, whey, spices.", {"milk"},
         "'contains 2% or less of' opens a list and isn't a statement"),
        ("Eggplant, buckwheat, nutmeg, water chestnuts, butternut squash.", set(),
         "words that only hold a class word inside them"),
        ("Coconut, coconut cream, creamed coconut.", set(), "coconut is not a tree nut here"),
        ("Codfish, salt.", {"fish"}, "a fish named in one word"),
        ("Crawfish tails, shellfish stock.", {"crustacean-shellfish"},
         "a word that ends in 'fish' and isn't a fish"),
        ("Pollock, imitation crab flavor, artificial lobster flavoring.", {"fish"},
         "a flavor named for a crustacean isn't one"),
        ("Fish paste (pollock), crab extract.", {"fish", "crustacean-shellfish"},
         "crab extract is crab"),
        ("Milkfat, nonfat milk.", {"milk"}, "milk written into another word"),
        ("Gluten-free tamari (water, soybeans, salt).", {"soy"},
         "'gluten-free' names what the food lacks"),
        ("Non-dairy creamer (corn syrup, sodium caseinate).", {"milk"},
         "'non-dairy' is no milk, and caseinate is"),
        ("Egg-free mayo: canola oil, pea protein.", set(), "'egg-free' is not egg"),
        ("Free range eggs, salt.", {"egg"}, "'free range' is not 'egg-free'"),
        ("Sesame oil, tahini (sesame seeds).", {"sesame"}, "sesame by either name"),
        ("ANCHOVIES (FISH), TAMARIND, WHEAT.", {"fish", "wheat"}, "capitals read the same"),
        ("Spelt flour, durum semolina.", {"wheat"}, "wheat by its other names"),
        ("Walnuts, pine nuts, hazelnut paste.", {"tree-nuts"}, "tree nuts by name"),
        ("Vegan cream cheese (cashews, coconut oil), dairy-free butter (palm oil).", {"tree-nuts"},
         "a stand-in is named for the food it replaces, and what it is made of is still read"),
        ("Imitation crab (pollock, egg whites, wheat starch).", {"fish", "egg", "wheat"},
         "imitation crab is not crab"),
        ("Vegan almond milk, plant-based egg (mung bean).", {"tree-nuts"},
         "only the class a stand-in rules out is dropped"),
        ("Vegan mayonnaise, eggs.", {"egg"}, "a stand-in doesn't hide what is listed after it"),
        ("Dairy-free. Cheese cultures, milk.", {"milk"},
         "a qualifier doesn't reach past a period"),
        ("No sugar added. Milk, cocoa.", {"milk"},
         "'no ...' must not swallow the list after it"),
        # Most lists hold no period, so a precaution is dropped forward and never backward.
        ("Tomatoes, whey, salt, may contain peanuts", {"milk"},
         "a precaution with no period before it takes nothing that came first"),
        ("Soybean oil, salted eggs [cured with salt, may also contain smoke flavoring], "
         "buttermilk powder, soy lecithin", {"egg", "milk", "soy"},
         "'may also contain' followed by an ingredient is no precaution"),
        ("Enriched wheat flour, vegetable oil (may contain soybean, palm), whey", {"wheat", "milk"},
         "the oils of a blend aren't a precaution, and what follows the brackets is read"),
        ("Cooked eggs (packed in water), mayonnaise", {"egg"}, "'packed in water' is no facility"),
        ("Sesame seeds, salt, contains wheat, sesame, processed in a facility that also "
         "processes milk", {"sesame", "wheat"}, "a facility line takes only what follows it"),
        ("Sugar, pectin. Produced by equipment handling pecans.", set(), "equipment is a facility"),
        ("Oats. Packaged on machines that also pack peanuts, tree nuts, and milk.", set(),
         "so are machines"),
        ("Corn masa flour, trace of lime, whey", {"milk"}, "'trace of lime' is an ingredient"),
        ("Brown rice flour, eggs. Product free of milk, fish, shellfish, tree nuts, peanuts, "
         "gluten, and soy.", {"egg"}, "a line that says what the food is free of"),
        ("Spices. Contains no wheat.", set(), "'contains no' is not 'contains'"),
        ("Anchovy sauce (no shrimp), sugar", {"fish"}, "'no shrimp' is not shrimp"),
        ("Wheat flour (contains malted barley flour), soybean oil", {"wheat"},
         "a 'contains' note ends with its brackets and is read like the rest"),
        # Words inside words, and words missing.
        ("Pasteurized cultured goat milk, salt, enzymes", {"milk"},
         "goat milk is not oat milk"),
        ("Sesame seed, wheat, dried yolk powder", {"sesame", "wheat", "egg"}, "yolk is egg"),
        ("Enriched flour (flour, niacin, reduced iron), sugar", {"wheat"},
         "flour with no grain named is wheat flour"),
        ("Unbleached all-purpose flour, water, yeast", {"wheat"}, "however it was milled"),
        ("Rice flour, tapioca flour, potato starch, mustard flour", set(),
         "a flour that names its plant is not wheat"),
        ("Gluten free flour blend (rice flour, potato starch), flour blend (millet flour)", set(),
         "a blend of flours names them in its brackets"),
        ("Mahi-mahi.", {"fish"}, "a fish with a hyphen"),
        ("Smoked sprats, olive oil", {"fish"}, "more fish by name"),
        ("Corn, goldfish shapes", set(), "a goldfish is not a fish to eat"),
        ("Pinenuts, salt", {"tree-nuts"}, "pine nuts written as one word"),
        ("Hazel nuts, sugar", {"tree-nuts"}, "hazelnuts written as two"),
        ("Sturgeon roe, salt", {"fish"}, "roe is fish"),
        ("Oyster juice concentrate (oyster [molluscan shellfish], water, salt)", set(),
         "molluscan shellfish is not a crustacean"),
        ("Crust (unenriched flour, butter)", {"wheat", "milk"}, "flour that wasn't enriched"),
        ("Bread (made from enriched flour, water)", {"wheat"}, "enriched flour, wherever it stands"),
        ("Enriched rice flour, corn flour", set(), "enriched flour that names its grain"),
        ("Coconut (tree nut), sugar. Contains: tree nuts: coconut.", set(),
         "coconut called a tree nut in two more ways"),
        ("Coconut yogurt, oat milk (water, oats), rice milk, kefir water", set(),
         "more that is named for milk and holds none"),
        ("Almond yogurt, soybean curd", {"tree-nuts", "soy"}, "and that holds something else"),
        ("Imitation vanilla extract and butter, sugar", {"milk"},
         "a stand-in's name is two words at most"),
        ("Vegetarian oyster sauce, vegetarian fish sauce (soybeans, salt)", {"soy"},
         "a vegetarian fish sauce holds no fish"),
        ("Eggless mayonnaise (canola oil, pea protein), egg free mayonnaise", set(),
         "mayonnaise is egg unless it says otherwise"),
        ("Surimi, natural & artificial crab flavor", {"fish", "crustacean-shellfish"},
         "the same flavor written with an ampersand"),
        ("Shortening (soybean, palm), salt", set(), "the oils of a shortening"),
        ("Vegetable oil (soybean and lecithin)", {"soy"}, "lecithin after soybean is soy lecithin"),
        ("Sugar, cocoa (may contain milk [whey] and eggs), salt", set(),
         "a precaution ends with its own brackets, not with those inside it"),
        ("Sugar, salt. May contain 0.5% milk.", set(), "a decimal point ends no sentence"),
        ("Whole eggs free range, salt", {"egg"}, "'eggs free range' is not 'eggs free'"),
        ("Oats (made in a facility that uses tree nuts, contains wheat and soy)", {"wheat", "soy"},
         "a statement after a facility line in the same sentence is read"),
        ("Fior di latte mozzarella", {"milk"}, "a cheese by its name alone"),
        ("Cr\u00e8me fra\u00eeche", {"milk"}, "a name with accents"),
        ("Yeast, may contain one or more of the following: milk, eggs, soy flour",
         {"milk", "egg", "soy"}, "'may contain one or more of' lists ingredients"),
        ("Wheat-free tamari (water, soybeans, salt)", {"soy"},
         "'wheat-free' names what the food lacks"),
        ("Natural flavor (peanut free, tree nut free), sugar", set(), "and so do these"),
        ("Gluten free all-purpose flour (garbanzo bean flour, potato starch)", set(),
         "a gluten-free flour is not wheat flour"),
        ("Sandwich cookie (sugar, palm oil, creme filling)", set(), "creme is not cream"),
        ("Water kefir culture, coconut creme, cacao butter", set(), "more names that aren't milk"),
        ("Bean curd, water", {"soy"}, "bean curd is tofu"),
        ("Coconut milk powder, coconut sugar. Contains: tree nuts (coconut).", set(),
         "coconut is not a tree nut here, whatever the label's statement calls it"),
        ("Coconut, almonds. Contains: tree nuts (coconut, almonds).", {"tree-nuts"},
         "and an almond beside it still is"),
        ("Egg plant, egg replacer (potato starch)", set(), "more names that aren't egg"),
        ("Pollock, natural and artificial crab flavor", {"fish", "crustacean-shellfish"},
         "a flavor that is partly natural may be crab"),
        # Soybean oil in its other shapes.
        ("Vegetable oil (canola, soybean and/or sunflower), salt", set(),
         "soybean in the brackets of an oil is soybean oil"),
        ("Canola and/or soybean and/or palm oil, soybean, cottonseed oil", set(),
         "soybean first in a list of oils"),
        ("Shortening (palm oil, soy lecithin)", {"soy"},
         "soy lecithin in an oil's brackets is still soy"),
        ("Soybeans, salt and canola oil", {"soy"}, "soybeans before an oil are soybeans"),
        ("Wheat flour, soy bean oil, sesame seeds", {"wheat", "sesame"},
         "soybean oil spelled as two words isn't soy"),
        ("Canola and/or soy bean oil", set(), "nor is it at the end of a list of oils"),
        ("Peanuts, vegetable oil, (peanut, cottonseed, soybean and/or sunflower seed), salt",
         {"peanuts"}, "a comma before the parentheses of an oil doesn't part them from it"),
        ("Soy bean, sesame oil, salt", {"soy", "sesame"},
         "soy beans before another oil are soy beans, as in fermented bean curd"),
        ("Soy bean and/or canola oil", {"soy"}, "and two words first in a list of oils are still read as soy"),
        ("Vegetable oil (soy bean, palm)", {"soy"}, "as are two words inside an oil's parentheses"),
        ("Soy beans, salt", {"soy"}, "soybeans spelled as two words are soy"),
        ("Soy bean protein, canola oil", {"soy"}, "and so is what is made from them"),
        ("Vegetable oil, (soybean and lecithin)", {"soy"},
         "lecithin after soybean is still soy lecithin with the comma"),
        ("Corn oil, salt, (soybean lecithin)", {"soy"},
         "parentheses that follow another item aren't an oil's"),
        # Wordings found by reading every label (checkpoint 06).
        ("Shark fillet, water, salt", {"fish"}, "shark is a fish"),
        ("Cobia, salt", {"fish"}, "so is cobia"),
        ("Scad, sunflower oil", {"fish"}, "and scad"),
        ("Pacific saury, water", {"fish"}, "and saury"),
        ("Grey mullet roe, salt", {"fish"}, "and mullet"),
        ("Tomatoes, anchoves, olive oil", {"fish"}, "anchovies, misspelled"),
        ("Capers, anchovis, anchoives", {"fish"}, "and misspelled two more ways"),
        ("Imitation crab, mayonnaise (soybean oil, egg yolks)", {"fish", "egg"},
         "imitation crab is made of fish and is no crab"),
        ("Imitation crabmeat, rice", {"fish"}, "the same, as one word"),
        ("Coffee, half & half, sugar", {"milk"}, "half and half is milk and cream"),
        ("Potatoes, half and half, salt", {"milk"}, "the same, spelled out"),
        ("Raisins, cashewnuts, brazils", {"tree-nuts"}, "cashews and Brazil nuts by other names"),
        ("Sugar, egges, eggalbumen", {"egg"}, "eggs, misspelled or run together"),
        ("Cocoa butter, so lecithin, vanilla", {"soy"}, "soy lecithin, misspelled"),
        ("Sunflower oil, sy lecithin", {"soy"}, "and misspelled another way"),
        ("Chicken, panko bread crumbs, salt", {"wheat"}, "panko is made of wheat bread"),
        ("Shrimp, rice panko (rice flour, salt)", {"crustacean-shellfish"},
         "panko that names rice is no wheat"),
        ("Cod, gluten free panko (rice flour)", {"fish"}, "nor is gluten free panko"),
        ("Cod, panko (gluten-free), salt", {"fish"}, "said after the word"),
        ("Cod, GF panko, salt", {"fish"}, "or in two letters"),
        ("Cod, glutenfree Japanese panko", {"fish"}, "or run together, with a word between"),
        ("Cod, soy free panko", {"fish", "wheat"}, "panko free of something else is still wheat"),
        ("Cauliflower, panko style coating (rice flour, pea protein)", set(),
         "panko whose own list opens with rice flour"),
        ("Chicken, panko bread crumbs [rice flour, wheat flour]", {"wheat"},
         "and one whose list goes on to wheat"),
        ("Coating (may contain milk, panko)", {"milk", "wheat"},
         "panko is an ingredient, so this is no precaution"),
        ("Rice, imitation snow crab, imitation crabs", {"fish"}, "imitation crab by other names"),
        ("Lecithin (sunflower), also lecithin", set(), "a word that ends in so is no soy"),
        # What an ingredient is said not to come from.
        ("Turkey, salt, lactic acid starter culture (not from milk), spices", set(),
         "a culture that isn't from milk is no milk"),
        ("Beef, lactic acid starter culture (non from milk), sodium nitrite", set(),
         "the same, as some labels misspell it"),
        ("Rice flour, calcium lactate (not derived from dairy), whey", {"milk"},
         "milk named elsewhere in the list is still milk"),
        ("Glucose syrup (not from wheat), sugar", set(), "a syrup that isn't from wheat"),
        ("Dextrose (non-wheat sourced), non-soy lecithin, non-peanut spread (peas)", set(),
         "non before wheat, soy, or peanut names what the ingredient isn't"),
        ("Palm kernel oil, non milk, titanium dioxide", {"milk"},
         "non milk alone may be nonfat milk, so it is read"),
        ("Non milk fat solids, non egg powder", {"milk", "egg"},
         "and so are non milk fat and non egg"),
        ("Pork, milk (not from concentrate), salt", {"milk"},
         "not from something else leaves the milk before it"),
        ("Lactic acid (not from milk) and nonfat milk", {"milk"},
         "nonfat milk is milk"),
    ]

    def test_each_label_is_read_as_it_says(self):
        for ingredients, expected, why in self.CASES:
            with self.subTest(ingredients, why=why):
                self.assertEqual(survey.declared(ingredients), expected)


class SizeTests(unittest.TestCase):
    """What counts as a full survey and as a thin one (docs/ROADMAP.md,
    “Label surveys”)."""

    def kind(self, labels, makers, declared=0, from_makers=0):
        classes = {"soy": {"labels": declared, "makers": from_makers}} if declared else {}
        return rules.survey_levels({"labels": labels, "makers": makers, "classes": classes})

    def test_a_full_survey_takes_ten_labels_from_five_makers(self):
        self.assertEqual(self.kind(10, 5)[0], "full")
        self.assertEqual(self.kind(9, 5)[0], "thin")
        self.assertEqual(self.kind(10, 4)[0], "thin")

    def test_many_labels_from_three_or_four_makers_are_a_thin_survey(self):
        self.assertEqual(self.kind(200, 4)[0], "thin")
        self.assertEqual(self.kind(200, 3)[0], "thin")
        self.assertIsNone(self.kind(200, 2)[0])

    def test_a_thin_survey_takes_three_labels_from_three_makers(self):
        self.assertEqual(self.kind(3, 3)[0], "thin")
        self.assertIsNone(self.kind(2, 2)[0])
        self.assertIsNone(self.kind(9, 2)[0])

    def test_a_thin_survey_of_many_labels_warns_of_one_label_and_never_says_less(self):
        """One label in forty would be under the full survey's 5%."""
        self.assertEqual(self.kind(40, 4, 1, 1), ("thin", {"soy": "may"}))
        self.assertEqual(self.kind(40, 5, 1, 1), ("full", {}))
        self.assertEqual(self.kind(40, 4, 40, 4), ("thin", {"soy": "contains"}))
        self.assertEqual(self.kind(40, 4, 39, 4), ("thin", {"soy": "may"}))

    def test_a_full_survey_of_fewer_than_twenty_labels_keeps_every_class_a_label_declares(self):
        """One label of thirteen is over 5%, and only the two-maker rule
        dropped it."""
        self.assertEqual(self.kind(13, 8, 1, 1), ("full", {"soy": "may"}))
        self.assertEqual(self.kind(19, 19, 1, 1), ("full", {"soy": "may"}))
        self.assertEqual(self.kind(10, 5, 1, 1), ("full", {"soy": "may"}))

    def test_from_twenty_labels_on_one_makers_label_is_set_aside(self):
        self.assertEqual(self.kind(20, 20, 1, 1), ("full", {}))
        self.assertEqual(self.kind(20, 20, 2, 1), ("full", {}))
        self.assertEqual(self.kind(20, 20, 2, 2), ("full", {"soy": "may"}))

    def test_a_small_full_survey_still_says_contains_at_95_percent(self):
        self.assertEqual(self.kind(13, 8, 13, 8), ("full", {"soy": "contains"}))
        self.assertEqual(self.kind(13, 8, 12, 8), ("full", {"soy": "may"}))
        self.assertEqual(self.kind(13, 8), ("full", {}))
        none = {"labels": 13, "makers": 8, "classes": {"soy": {"labels": 0, "makers": 0}}}
        self.assertEqual(rules.survey_levels(none), ("full", {}))

    def test_too_small_a_record_still_shows_its_warnings(self):
        self.assertEqual(self.kind(30, 2, 1, 1), (None, {"soy": "may"}))


class TheFoodItselfTests(unittest.TestCase):
    def itself(self, description, terms=("soy sauce",), brand=("acme",)):
        return survey.is_the_food(description, set(brand), list(terms))

    def test_a_plain_label_counts(self):
        self.assertTrue(self.itself("ACME SOY SAUCE 10 FL OZ"))
        self.assertTrue(self.itself("Organic Soy Sauce, Reduced Sodium"))

    def test_one_other_word_is_allowed_and_two_are_not(self):
        self.assertTrue(self.itself("Mushroom Soy Sauce"))
        self.assertFalse(self.itself("Mushroom Garlic Soy Sauce"))

    def test_sauce_paste_and_seasoning_rule_a_label_out_unless_a_term_holds_them(self):
        self.assertFalse(self.itself("Buffalo Wing Sauce", terms=("buffalo wing",)))
        self.assertFalse(self.itself("Steak Seasonings", terms=("steak",)))
        self.assertFalse(self.itself("Organic Tomato Paste", terms=("tomato",)))
        self.assertTrue(self.itself("Organic Tomato Paste", terms=("tomato paste",)))
        self.assertTrue(self.itself("Mushroom Soy Sauce"))
        self.assertTrue(self.itself("Steak Seasoning", terms=("steak", "steak seasoning")))
        self.assertFalse(self.itself("Buffalo Wing Hot Sauce", terms=("buffalo wing",)))
        self.assertFalse(self.itself("Acme Steak Original Seasoning 7 oz", terms=("steak",)))

    def test_a_sauce_joined_to_the_food_does_not_rule_it_out(self):
        self.assertTrue(self.itself("Meatballs In Tomato Sauce", terms=("meatballs",)))
        self.assertTrue(self.itself("Meatballs With Sauce", terms=("meatballs",)))
        self.assertTrue(self.itself("Kimchi With Fish Sauce, Kimchi", terms=("kimchi",)))
        self.assertTrue(self.itself("Tomato Sauce Meatballs", terms=("meatballs",)))
        self.assertTrue(self.itself("Meatballs & Sauce", terms=("meatballs",)))
        self.assertTrue(self.itself("Ravioli, Sauce Included", terms=("ravioli",)))

    def test_a_name_said_twice_does_not_let_a_sauce_through(self):
        self.assertFalse(self.itself("BUFFALO WING SAUCE, BUFFALO WING", terms=("buffalo wing",)))
        self.assertFalse(self.itself("Steak Seasoning, Steak", terms=("steak",)))
        self.assertFalse(self.itself("Sauce, Buffalo Wing", terms=("buffalo wing",)))
        self.assertFalse(self.itself("Buffalo Wing Dipping Sauce", terms=("buffalo wing",)))
        self.assertFalse(self.itself("Steak Rub Seasoning", terms=("steak",)))
        self.assertFalse(self.itself("Hot Sauce, Garlic", terms=("garlic",)))
        self.assertFalse(self.itself("Barbeque Sauce Original 18 oz, Honey", terms=("honey",)))
        self.assertFalse(survey.made_of_it("Pasta Sauces, Marinara", ("marinara sauce", "marinara")))
        self.assertTrue(self.itself("Meatballs w/ Sauce", terms=("meatballs",)))
        self.assertTrue(self.itself("Chicken Wings, Buffalo Sauce", terms=("chicken wings",)))
        self.assertFalse(self.itself("Buffalo Wing Hot Sauce",
                                     terms=("buffalo wing", "hot buffalo wing")))
        self.assertTrue(self.itself("Soy Sauce, Soy Sauce"))
        self.assertTrue(self.itself("Seasoning, Taco", terms=("taco seasoning", "seasoning")))

    def test_a_word_for_another_food_or_a_stand_in_rules_a_label_out(self):
        self.assertFalse(self.itself("Soy Sauce Chips"))
        self.assertFalse(self.itself("Soy Sauce Flavored Almonds"))
        self.assertFalse(self.itself("Vegan Fish Sauce", terms=("fish sauce",)))
        self.assertFalse(self.itself("Gluten Free Soy Sauce"))
        self.assertFalse(self.itself("Za'atar Pistachios", terms=("za'atar",)))

    def test_a_food_made_with_this_one_and_named_after_it_rules_a_label_out(self):
        # "Buttermilk waffles" counted as buttermilk: 42 packs of waffles
        # put wheat, egg, and soy on a survey of buttermilk.
        self.assertFalse(self.itself("BUTTERMILK WAFFLES", terms=("buttermilk",)))
        self.assertFalse(self.itself("BUTTERMILK BISCUITS", terms=("buttermilk",)))
        self.assertFalse(self.itself("SUN-DRIED TOMATO SPREAD", terms=("sun-dried tomato",)))
        self.assertFalse(self.itself("SMOKED SALMON CANDY", terms=("smoked salmon",)))
        self.assertFalse(self.itself("DULCE DE LECHE LOLLIPOPS", terms=("dulce de leche",)))
        self.assertFalse(self.itself("EGG YOLK NOUGAT", terms=("egg yolk",)))
        self.assertFalse(self.itself("EGG REPLACER", terms=("egg",)))
        self.assertFalse(self.itself("CHERRY TOPPING", terms=("cherry",)))
        # A filling sold as a filling and a topping is still the filling.
        self.assertTrue(self.itself("CHERRY PIE FILLING & TOPPING", terms=("cherry pie filling",)))
        self.assertFalse(self.itself("DURUM SEMOLINA LASAGNE", terms=("durum semolina",)))
        self.assertTrue(self.itself("CULTURED BUTTERMILK", terms=("buttermilk",)))
        self.assertTrue(self.itself("HAZELNUT SPREAD", terms=("hazelnut spread",)))
        self.assertTrue(self.itself("WHIPPED TOPPING", terms=("whipped topping",)))
        self.assertFalse(self.itself("CORNED BEEF HASH", terms=("corned beef",)))
        self.assertFalse(self.itself("SEMOLINA, RIGATONI", terms=("semolina",)))
        self.assertFalse(self.itself("100% DURUM SEMOLINA SPAGHETTI", terms=("semolina", "durum semolina")))
        self.assertFalse(self.itself("DURUM WHEAT SEMOLINA, FARFALLINI", terms=("durum wheat semolina",)))
        self.assertFalse(self.itself("SUN-DRIED TOMATO BRUSCHETTA", terms=("sun-dried tomato",)))
        self.assertFalse(self.itself("OLIVE TAPENADE", terms=("olive",)))
        # The word reads only after a term, up to "&": a sauce sold as a
        # sauce and a spread is still the sauce.
        self.assertTrue(self.itself("HORSERADISH SAUCE & SPREAD", terms=("horseradish sauce",)))

    def test_another_food_named_in_the_plural_rules_a_label_out(self):
        # "Tortilla" was on the list and "tortillas" was not, so whole
        # wheat tortillas counted as whole wheat flour.
        self.assertFalse(self.itself("WHOLE WHEAT FLOUR TORTILLAS", terms=("whole wheat flour",)))
        self.assertFalse(self.itself("FLOUR TORTILLAS", terms=("flour",)))
        self.assertFalse(self.itself("ALMOND FLOUR PANCAKES", terms=("almond flour",)))
        self.assertFalse(self.itself("RICE FLOUR SANDWICHES", terms=("rice flour",)))
        self.assertFalse(self.itself("OLIVE HUMMUS DIPS", terms=("olive",)))
        self.assertTrue(self.itself("WHOLE WHEAT FLOUR", terms=("whole wheat flour",)))

    def test_sugar_free_is_the_food_and_egg_free_is_not(self):
        self.assertTrue(self.itself("Sugar Free Ketchup", terms=("ketchup",)))
        self.assertTrue(self.itself("Fat-Free Mayonnaise", terms=("mayonnaise",)))
        self.assertFalse(self.itself("Egg Free Mayonnaise", terms=("mayonnaise",)))

    def test_a_mix_and_another_food_made_with_this_one_are_ruled_out(self):
        self.assertFalse(self.itself("Ranch Dressing Mix", terms=("ranch dressing",)))
        self.assertFalse(self.itself("Spicy Harissa Tahini", terms=("harissa",)))
        self.assertFalse(self.itself("Chipotle Salsa", terms=("chipotle",)))
        self.assertFalse(self.itself("Honey Yogurt", terms=("honey",)))
        self.assertTrue(self.itself("Taco Seasoning Mix", terms=("taco seasoning mix",)))

    def test_a_name_said_twice_counts_once(self):
        # Many descriptions are a long name, a comma, and a short one.
        self.assertTrue(self.itself("Kimchi With Fish Sauce, Kimchi", terms=("kimchi",)))
        self.assertFalse(self.itself("Miso Broth, Miso", terms=("miso",)))
        self.assertFalse(self.itself("Pesto Alfredo Sauce, Pesto", terms=("pesto",)))

    def test_a_brand_word_is_not_counted_and_still_rules_a_label_out(self):
        self.assertTrue(self.itself("Acme White Miso", terms=("miso", "white miso"),
                                    brand=("acme", "soup")))
        self.assertFalse(self.itself("White Miso Soup", terms=("miso", "white miso"),
                                     brand=("acme", "soup")))

    def test_a_longer_term_brings_its_own_words(self):
        self.assertFalse(self.itself("Thai Red Curry Paste Kit", terms=("red curry paste",)))
        self.assertTrue(self.itself("Dark Mushroom Soy Sauce", terms=("soy sauce", "dark soy sauce")))

    def test_a_curly_apostrophe_and_an_accent_read_the_same(self):
        self.assertTrue(self.itself("ZA\u2019ATAR", terms=("za'atar",)))
        self.assertTrue(self.itself("Jalape\u00f1o Hot Sauce", terms=("jalapeno hot sauce",)))


class CountingTests(unittest.TestCase):
    """The ways of counting one label twice, or two makers as one."""

    def surveyed(self, labels):
        with tempfile.TemporaryDirectory() as folder:
            data = write_data(folder, labels)
            return survey.survey(data, {"soy-sauce": ["soy sauce"]})["soy-sauce"][0]

    def test_a_barcode_with_and_without_leading_zeros_is_one_label(self):
        record = self.surveyed([label(1, "Soy Sauce", "Soybeans.", barcode="00123"),
                                label(2, "Soy Sauce", "Soybeans.", barcode="123")])
        self.assertEqual(record["records"], [2])

    def test_of_two_records_with_one_date_the_higher_number_counts(self):
        record = self.surveyed([label(8, "Soy Sauce", "Soybeans, wheat.", barcode="5"),
                                label(7, "Soy Sauce", "Soybeans.", barcode="5")])
        self.assertEqual(record["records"], [8])
        self.assertEqual(sorted(record["classes"]), ["soy", "wheat"])

    def test_labels_with_no_barcode_are_each_their_own(self):
        both = []
        for number in (1, 2):
            food, branded = label(number, "Soy Sauce", "Soybeans.")
            branded["gtin_upc"] = ""
            both.append((food, branded))
        self.assertEqual(self.surveyed(both)["records"], [1, 2])

    def test_a_maker_is_one_maker_however_its_company_is_written(self):
        self.assertEqual(survey.maker("Acme Foods, Inc."), survey.maker("ACME FOODS LLC"))
        record = self.surveyed([label(1, "Soy Sauce", "Soybeans.", maker="Acme"),
                                label(2, "Soy Sauce", "Soybeans.", maker="Acme")])
        self.assertEqual((record["labels"], record["makers"]), (2, 1))

    def test_labels_that_name_no_maker_share_one(self):
        nameless = []
        for number in (1, 2):
            food, branded = label(number, "Soy Sauce", "Soybeans.")
            branded.update(brand_owner="", brand_name="")
            nameless.append((food, branded))
        record = self.surveyed(nameless)
        self.assertEqual((record["labels"], record["makers"]), (2, 1))

    def test_a_brand_stands_in_for_a_missing_owner(self):
        labels = []
        for number, brand in ((1, "Acme"), (2, "Zenith")):
            food, branded = label(number, "Soy Sauce", "Soybeans.")
            branded.update(brand_owner="", brand_name=brand)
            labels.append((food, branded))
        self.assertEqual(self.surveyed(labels)["makers"], 2)


class SurveyTests(unittest.TestCase):
    def labels(self):
        soy = "Water, wheat, soybeans, salt."
        found = [label(100 + n, "Soy Sauce", soy, maker=f"Maker{n % 6}") for n in range(12)]
        found += [
            label(200, "Soy Sauce", "Water, soybeans, salt.", maker="Other"),      # no wheat
            label(201, "Soy Sauce", soy, maker="Old", date="2021-12-31"),          # not current
            label(202, "Soy Sauce", soy, maker="Abroad", country="Canada"),        # not US
            label(203, "Soy Sauce", soy, maker="Gone", discontinued="2025-01-01"),
            label(204, "Soy Sauce", "", maker="Blank"),                           # no ingredients
            label(205, "Soy Sauce", soy, maker="Twice", barcode="777", date="2023-01-01"),
            label(206, "Soy Sauce", soy + " Contains: milk.", maker="Twice", barcode="777",
                  date="2024-01-01"),                                              # the newer one
            label(207, "Soy Sauce", soy + " Peanuts.", maker="Snack", category="Snacks"),
            label(208, "Soy Sauce Chips", soy, maker="Crisp"),
        ]
        return found

    def test_only_current_us_labels_for_the_food_itself_count_once_per_barcode(self):
        with tempfile.TemporaryDirectory() as folder:
            data = write_data(folder, self.labels())
            record, counted = survey.survey(data, {"soy-sauce": ["soy sauce"]})["soy-sauce"]
        self.assertEqual(record["records"], list(range(100, 112)) + [200, 206])
        self.assertEqual(record["labels"], 14)
        self.assertEqual(record["makers"], 8)
        self.assertEqual(record["dataDate"], "2026-10-29")
        self.assertEqual(record["terms"], ["soy sauce"])
        self.assertEqual(record["classes"], {
            "milk": {"labels": 1, "makers": 1}, "wheat": {"labels": 13, "makers": 7},
            "soy": {"labels": 14, "makers": 8}})
        self.assertEqual(survey.summary(record),
                         "soy-sauce: 14 labels from 8 makers, full survey: contains soy; "
                         "may contain milk, wheat")
        self.assertEqual([(key, number) for key, number, _ in survey.exceptions(record, counted)],
                         [])

    def test_the_labels_that_lack_a_class_the_rest_declare_are_listed(self):
        with tempfile.TemporaryDirectory() as folder:
            many = [label(300 + n, "Soy Sauce", "Water, wheat, soybeans.", maker=f"M{n % 7}")
                    for n in range(39)]
            many.append(label(400, "Soy Sauce", "Water, wheat, coconut sap.", maker="Odd"))
            data = write_data(folder, many)
            record, counted = survey.survey(data, {"soy-sauce": ["soy sauce"]})["soy-sauce"]
        self.assertEqual(survey.exceptions(record, counted), [("soy", 400, "Soy Sauce")])

    def test_a_label_left_out_for_its_aisle_that_declares_more_is_named(self):
        left = {}
        with tempfile.TemporaryDirectory() as folder:
            data = write_data(folder, self.labels() + [
                label(210, "Soy Sauce", "Water, wheat, soybeans.", maker="Deli", category="Deli")])
            record, _ = survey.survey(data, {"soy-sauce": ["soy sauce"]}, left=left)["soy-sauce"]
        # 207 declares peanuts, which the survey doesn't show; 210 declares
        # only what the survey warns of, and 208 is another food.
        self.assertEqual(survey.aisle_adds(record, left["soy-sauce"]), [
            "  read: record 207, Soy Sauce, is left out for its aisle and declares peanuts, "
            "which the survey doesn't show"])
        self.assertEqual(survey.aisle_adds(record, []), [])

    def test_a_run_that_stops_counting_labels_says_which_aisle_fell_out(self):
        soy = "Water, wheat, soybeans, salt."
        plain = ([label(300 + n, "Soy Sauce", soy, maker=f"Maker{n % 6}") for n in range(10)]
                 + [label(320 + n, "Soy Sauce", soy, maker=f"Deli{n}", category="Deli")
                    for n in range(3)])
        apart = [label(340 + n, "Dark Aged Soy Sauce", soy, maker=f"Dark{n}",
                       category=f"Aisle {n}") for n in range(8)]
        beside = [label(360 + n, "Dark Aged Soy Sauce", soy, maker=f"Dark{n}") for n in range(8)]
        terms = {"soy-sauce": ["soy sauce", "dark aged soy sauce"]}
        aisle = ("    3 of them are in the aisle \u201cDeli\u201d, which no longer holds 15% of the "
                 "food's labels")
        with tempfile.TemporaryDirectory() as folder:
            data = write_data(folder, plain + apart)
            old, _ = survey.survey(data, {"soy-sauce": ["soy sauce"]})["soy-sauce"]
            left = {}
            new, _ = survey.survey(data, terms, left=left)["soy-sauce"]
        # Deli held 3 of 13 labels. The second term finds eight more, each in
        # an aisle of its own, so Deli holds 3 of 21 and stops counting.
        self.assertEqual((old["labels"], new["labels"]), (13, 10))
        self.assertEqual(survey.fewer(new, old, left["soy-sauce"]), [
            "  fewer: 3 of the 13 labels that the record on file counts are no longer counted; "
            "this run counts 10", aisle])
        more = dict(old, labels=14, records=old["records"] + ["a record no run finds"])
        self.assertEqual(survey.fewer(new, more, left["soy-sauce"])[1:], [
            aisle, "    1 of them no longer counts for another reason, such as a term taken away "
                   "or a newer label of the same package"])
        # a run that counts more labels than before can lose an aisle too
        with tempfile.TemporaryDirectory() as folder:
            data = write_data(folder, plain + beside)
            left = {}
            grown, _ = survey.survey(data, terms, left=left)["soy-sauce"]
        self.assertEqual(grown["labels"], 18)
        self.assertEqual(survey.fewer(grown, old, left["soy-sauce"]), [
            "  fewer: 3 of the 13 labels that the record on file counts are no longer counted; "
            "this run counts 18", aisle])
        # one label takes "is"
        deli = [label["record"] for label in left["soy-sauce"] if label["category"] == "Deli"]
        one = dict(grown, labels=19, records=grown["records"] + deli[:1])
        self.assertEqual(survey.fewer(grown, one, left["soy-sauce"]), [
            "  fewer: 1 of the 19 labels that the record on file counts is no longer counted; "
            "this run counts 18",
            "    1 of them is in the aisle \u201cDeli\u201d, which no longer holds 15% of the "
            "food's labels"])
        # no line when every label on file still counts, when the data
        # differs, or when nothing is on file
        self.assertEqual(survey.fewer(old, old, []), [])
        self.assertEqual(survey.fewer(new, dict(old, dataDate="2020-01-01"), []), [])
        self.assertEqual(survey.fewer(new, None, []), [])

    def test_a_label_counted_across_a_comma_is_named_and_still_counts(self):
        with tempfile.TemporaryDirectory() as folder:
            data = write_data(folder, self.labels() + [
                label(220, "Soy, Sauce", "Water, wheat, soybeans.", maker="Comma"),
                label(221, "Soy Sauce, Dark", "Water, wheat, soybeans.", maker="Plain")])
            record, counted = survey.survey(data, {"soy-sauce": ["soy sauce"]})["soy-sauce"]
        self.assertIn(220, record["records"])
        self.assertEqual(survey.comma_matches(record, counted), [
            "  read: record 220, Soy, Sauce, holds a term only across a comma"])
        self.assertTrue(survey.across_a_comma("Butter Cookie, Butter", ["cookie butter"]))
        self.assertFalse(survey.across_a_comma("Cookie Butter, Crunchy", ["cookie butter"]))
        self.assertFalse(survey.across_a_comma("Butter Cookies", ["cookie butter"]))

    def test_what_a_survey_leaves_out_is_listed(self):
        left = {}
        with tempfile.TemporaryDirectory() as folder:
            data = write_data(folder, self.labels() + [
                label(209, "Soy Sauce Chips", "Potatoes, soy sauce, sesame.", maker="Crunch")])
            survey.survey(data, {"soy-sauce": ["soy sauce"]}, left=left)
        self.assertEqual(sorted(item["record"] for item in left["soy-sauce"]), [207, 208, 209])
        self.assertEqual(survey.left_out(left["soy-sauce"], ["soy sauce"]), [
            "  left out: 3 labels that hold a term, in 2 descriptions; "
            "they declare peanuts 1, wheat 2, soy 3, sesame 1",
            "    of them, 1 are the food in another aisle; they declare peanuts 1, wheat 1, soy 1",
            "    2 soy sauce chips: wheat 1, soy 2, sesame 1",
            "    1 soy sauce (another aisle): peanuts 1, wheat 1, soy 1",
            "    their other words: chips 2"])
        self.assertEqual(survey.left_out([]), ["  left out: no label that holds a term"])

    def test_only_a_description_that_holds_a_term_as_whole_words_is_left_out(self):
        left = {}
        with tempfile.TemporaryDirectory() as folder:
            data = write_data(folder, [
                label(500 + n, "Ham", "Pork, water, salt.", maker=f"M{n}") for n in range(3)] + [
                label(510, "Hamburger Buns", "Wheat flour, water, sesame.", maker="Bun"),
                label(511, "Graham Crackers", "Wheat flour, sugar, milk.", maker="Snack"),
                label(512, "Hams With Cheese Sauce", "Pork, milk, soy.", maker="Deli"),
                label(513, "Ham Salad Sandwich", "Ham, wheat, egg.", maker="Deli"),
                label(520, "Frozen Blackberries Fruit Mix Cups", "Blackberries.", maker="A"),
                label(521, "Artisan Bread Loaves Variety Pack", "Wheat flour.", maker="B"),
                label(522, "Smoked Hot Link Party Tray", "Pork, soy.", maker="C"),
                label(523, "Sun Dried Tomato Pesto Pasta", "Tomato, wheat.", maker="D"),
                label(524, "Loaded Mashed Potatoes Dinner Bowl", "Potatoes, milk.", maker="E")])
            survey.survey(data, {"ham": ["ham"], "blackberry": ["blackberry"],
                                 "bread-loaf": ["bread loaf"], "hot-link": ["hot links"],
                                 "dried-tomato": ["dried tomatoes"],
                                 "mashed-potato": ["mashed potato"]}, left=left)
        self.assertEqual(sorted(item["record"] for item in left["ham"]), [512, 513])
        # The list finds a term in the other number, run from end to end.
        self.assertEqual({key: [item["record"] for item in left[key]] for key in left
                          if key != "ham"},
                         {"blackberry": [520], "bread-loaf": [521], "hot-link": [522],
                          "dried-tomato": [523], "mashed-potato": [524]})
        self.assertTrue(survey.holds_a_term("Smoked Hot Links", ["hot link"]))
        self.assertTrue(survey.holds_a_term("Hot Link", ["hot links"]))
        self.assertTrue(survey.holds_a_term("Blackberries, Frozen", ["blackberry"]))
        self.assertTrue(survey.holds_a_term("Instant Mashed Potatoes", ["mashed potato"]))
        self.assertTrue(survey.holds_a_term("Sun Dried Tomato", ["dried tomatoes"]))
        self.assertTrue(survey.holds_a_term("Stuffed Olives", ["stuffed olive"]))
        self.assertTrue(survey.holds_a_term("Bread Loaves", ["bread loaf"]))
        self.assertFalse(survey.holds_a_term("Speckled Eggs", ["speck"]))
        self.assertFalse(survey.holds_a_term("Hot Dog Links", ["hot link"]))
        self.assertFalse(survey.holds_a_term("Anything", [""]))

    def test_a_result_that_one_or_two_labels_would_change_is_marked(self):
        with tempfile.TemporaryDirectory() as folder:
            data = write_data(folder, self.labels())
            record, counted = survey.survey(data, {"soy-sauce": ["soy sauce"]})["soy-sauce"]
        self.assertEqual(survey.close_calls(record, counted), [
            "  milk: 1 of 14 labels from 1 maker, may contain; close: "
            "with 1 fewer label declaring it, not shown",
            "  wheat: 13 of 14 labels from 7 makers, may contain; close: "
            "with 1 more label declaring it, contains; with 1 fewer label not declaring it, contains",
            "  soy: 14 of 14 labels from 8 makers, contains; close: "
            "with 1 fewer label declaring it, may contain; with 1 more label not declaring it, "
            "may contain"])

    def test_the_words_a_survey_let_through_are_listed_and_a_deciding_one_is_marked(self):
        plain = "Buttermilk."
        waffle = "Flour, buttermilk, eggs. Contains: wheat, milk, egg."
        with tempfile.TemporaryDirectory() as folder:
            found = [label(300 + n, "Buttermilk", plain, maker=f"M{n % 6}") for n in range(16)]
            found += [label(400 + n, "Buttermilk Pancrepes", waffle, maker=f"W{n}")
                      for n in range(3)]
            found += [label(500 + n, "Cultured Buttermilk", plain, maker="M1") for n in range(2)]
            found.append(label(600, "Buttermilk Cultures", plain, maker="M2"))
            found.append(label(601, "Churned Buttermilk", plain, maker="M3"))
            data = write_data(folder, found)
            record, counted = survey.survey(data, {"buttermilk": ["buttermilk"]})["buttermilk"]
        self.assertEqual(record["labels"], 23)
        self.assertEqual(survey.let_through(record, counted), [
            "  let through: 7 of 23 labels hold a word beyond the terms, 4 words in all; "
            "read them for another food",
            '    without the labels of a word marked "decides", the survey shows something '
            "else: 1 such word",
            "    pancrepe 3 (decides), cultured 2, churned 1, culture 1"])

    def test_the_word_style_is_listed_though_it_is_a_plain_descriptor(self):
        plain = "Buttermilk."
        with tempfile.TemporaryDirectory() as folder:
            found = [label(300 + n, "Buttermilk", plain, maker=f"M{n % 6}") for n in range(10)]
            found += [label(400 + n, "Country Style Buttermilk", plain, maker=f"M{n}")
                      for n in range(2)]
            data = write_data(folder, found)
            record, counted = survey.survey(data, {"buttermilk": ["buttermilk"]})["buttermilk"]
        self.assertEqual(record["labels"], 12)
        self.assertEqual(survey.extra_words("Country Style Buttermilk", set(), ["buttermilk"]),
                         ["country", "style"])
        self.assertEqual(survey.extra_words("Country Style Churned Buttermilk", set(), ["buttermilk"]),
                         None)
        self.assertEqual(survey.let_through(record, counted), [
            "  let through: 2 of 12 labels hold a word beyond the terms, 2 words in all; "
            "read them for another food",
            "    country 2, style 2"])

    def test_one_word_let_through_is_counted_as_one_word(self):
        plain = "Buttermilk."
        with tempfile.TemporaryDirectory() as folder:
            found = [label(300 + n, "Buttermilk", plain, maker=f"M{n % 6}") for n in range(10)]
            found.append(label(400, "Churned Buttermilk", plain, maker="M1"))
            data = write_data(folder, found)
            record, counted = survey.survey(data, {"buttermilk": ["buttermilk"]})["buttermilk"]
        self.assertEqual(survey.let_through(record, counted)[0],
                         "  let through: 1 of 11 labels hold a word beyond the terms, "
                         "1 word in all; read them for another food")

    def test_a_survey_of_plain_labels_lets_no_word_through(self):
        with tempfile.TemporaryDirectory() as folder:
            data = write_data(folder, [label(300 + n, "Soy Sauce", "Water, wheat, soybeans.",
                                             maker=f"M{n}") for n in range(4)])
            record, counted = survey.survey(data, {"soy-sauce": ["soy sauce"]})["soy-sauce"]
        self.assertEqual(survey.let_through(record, counted), [
            "  let through: no counted label holds a word beyond the terms"])

    def test_a_result_far_from_a_threshold_is_not_marked_and_one_maker_is_named(self):
        with tempfile.TemporaryDirectory() as folder:
            many = [label(300 + n, "Soy Sauce", "Water, wheat, soybeans.", maker=f"M{n % 7}")
                    for n in range(37)]
            many += [label(400 + n, "Soy Sauce", "Water, wheat, soybeans, sesame.", maker="Odd")
                     for n in range(3)]
            many.append(label(500, "Soy Sauce", "Water, wheat, soybeans, milk.", maker="Other"))
            data = write_data(folder, many)
            record, counted = survey.survey(data, {"soy-sauce": ["soy sauce"]})["soy-sauce"]
        self.assertEqual(survey.close_calls(record, counted), [
            "  milk: 1 of 41 labels from 1 maker, not shown; close: "
            "with 2 more labels declaring it, may contain",
            "  wheat: 41 of 41 labels from 9 makers, contains",
            "  soy: 41 of 41 labels from 9 makers, contains",
            "  sesame: 3 of 41 labels, all from 1 maker, not shown; close: "
            "with 1 more label declaring it, may contain"])

    def test_the_record_passes_the_checker_when_the_entry_says_as_much(self):
        with tempfile.TemporaryDirectory() as folder:
            data = write_data(folder, self.labels())
            root = helpers.copy_fixture(folder)
            done = subprocess.run(
                [sys.executable, os.path.join(helpers.REPOSITORY, "tools", "survey.py"),
                 "--root", root, "--data", data, "--write", "soy-sauce", "soy sauce"],
                capture_output=True, text=True, check=False)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn("full survey: contains soy; may contain milk, wheat", done.stdout)
            report, _ = check.check(root)
            # The entry says nothing of milk, which one label in fourteen
            # declares. A full survey of fewer than twenty labels keeps
            # that, so the entry has to say that it may contain milk.
            # It is listed as holding wheat for certain, and 13 labels in
            # 14 back only "may", so that listing now wants a source.
            self.assertEqual(sorted((rule, entry, about)
                                    for rule, entry, about, _ in report.failures),
                             [("source-missing", "soy-sauce", "allergen:wheat"),
                              ("survey-disagrees", "soy-sauce", "milk")])
            helpers.apply(root, {"file": "catalogue/ingredients/pantry/staples.json",
                                 "at": ["entries", {"id": "soy-sauce"}, "mayContain"],
                                 "set": ["milk"]})
            report, _ = check.check(root)
            self.assertEqual([(rule, entry, about) for rule, entry, about, _ in report.failures],
                             [("source-missing", "soy-sauce", "allergen:wheat")])

    def test_running_a_survey_again_says_what_differs(self):
        with tempfile.TemporaryDirectory() as folder:
            data = write_data(folder, self.labels())
            root = helpers.copy_fixture(folder)
            record, _ = survey.survey(data, {"soy-sauce": ["soy sauce"]})["soy-sauce"]
            catalogue.write_json(os.path.join(root, "evidence", "soy-sauce.json"), record)
            self.assertEqual(survey.again(data, root), (1, []))
            fewer = [one for one in self.labels() if one[0]["fdc_id"] != "200"]
            same_date = write_data(os.path.join(folder, "b"), fewer)
            self.assertEqual(survey.again(same_date, root),
                             (1, ["soy-sauce: the same data gives another record"]))
            newer = write_data(os.path.join(folder, "c"), fewer,
                               "FoodData_Central_branded_food_csv_2027-04-29")
            self.assertEqual(survey.again(newer, root),
                             (1, ["soy-sauce: wheat was may and is now contains"]))

    def test_one_record_says_what_it_declares(self):
        with tempfile.TemporaryDirectory() as folder:
            data = write_data(folder, self.labels())
            self.assertEqual(survey.label(data, 206), {
                "record": "fdc:206", "dataDate": "2026-10-29", "declares": ["milk", "wheat", "soy"]})
            with self.assertRaisesRegex(survey.Refused, "no record 999"):
                survey.label(data, 999)

    def test_a_folder_without_a_date_or_the_files_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            data = write_data(folder, self.labels(), "data")
            with self.assertRaisesRegex(survey.Refused, "--date"):
                survey.survey(data, {"soy-sauce": ["soy sauce"]})
            self.assertEqual(
                survey.survey(data, {"soy-sauce": ["soy sauce"]}, "2026-10-29")["soy-sauce"][0]["labels"],
                14)
            os.remove(os.path.join(data, "food.csv"))
            with self.assertRaisesRegex(survey.Refused, "missing"):
                survey.survey(data, {"soy-sauce": ["soy sauce"]}, "2026-10-29")
            with self.assertRaisesRegex(survey.Refused, "term"):
                survey.survey(data, {"soy-sauce": []}, "2026-10-29")


if __name__ == "__main__":
    unittest.main()
