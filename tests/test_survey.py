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
    ]

    def test_each_label_is_read_as_it_says(self):
        for ingredients, expected, why in self.CASES:
            with self.subTest(ingredients, why=why):
                self.assertEqual(survey.declared(ingredients), expected)


class TheFoodItselfTests(unittest.TestCase):
    def itself(self, description, terms=("soy sauce",), brand=("acme",)):
        return survey.is_the_food(description, set(brand), list(terms))

    def test_a_plain_label_counts(self):
        self.assertTrue(self.itself("ACME SOY SAUCE 10 FL OZ"))
        self.assertTrue(self.itself("Organic Soy Sauce, Reduced Sodium"))

    def test_one_other_word_is_allowed_and_two_are_not(self):
        self.assertTrue(self.itself("Mushroom Soy Sauce"))
        self.assertFalse(self.itself("Mushroom Garlic Soy Sauce"))

    def test_a_word_for_another_food_or_a_stand_in_rules_a_label_out(self):
        self.assertFalse(self.itself("Soy Sauce Chips"))
        self.assertFalse(self.itself("Soy Sauce Flavored Almonds"))
        self.assertFalse(self.itself("Vegan Fish Sauce", terms=("fish sauce",)))
        self.assertFalse(self.itself("Gluten Free Soy Sauce"))
        self.assertFalse(self.itself("Za'atar Pistachios", terms=("za'atar",)))

    def test_sugar_free_is_the_food_and_egg_free_is_not(self):
        self.assertTrue(self.itself("Sugar Free Ketchup", terms=("ketchup",)))
        self.assertTrue(self.itself("Fat-Free Mayonnaise", terms=("mayonnaise",)))
        self.assertFalse(self.itself("Egg Free Mayonnaise", terms=("mayonnaise",)))

    def test_a_name_said_twice_counts_once(self):
        # Many descriptions are a long name, a comma, and a short one.
        self.assertTrue(self.itself("Kimchi With Fish Sauce, Kimchi", terms=("kimchi",)))
        self.assertFalse(self.itself("Miso Broth, Miso", terms=("miso",)))
        self.assertFalse(self.itself("Pesto Alfredo Sauce, Pesto", terms=("pesto",)))

    def test_a_brand_word_is_not_counted_and_still_rules_a_label_out(self):
        self.assertTrue(self.itself("Tsubi White Miso", terms=("miso", "white miso"),
                                    brand=("tsubi", "soup")))
        self.assertFalse(self.itself("White Miso Soup", terms=("miso", "white miso"),
                                     brand=("tsubi", "soup")))

    def test_a_longer_term_brings_its_own_words(self):
        self.assertFalse(self.itself("Thai Red Curry Paste Kit", terms=("red curry paste",)))
        self.assertTrue(self.itself("Dark Mushroom Soy Sauce", terms=("soy sauce", "dark soy sauce")))

    def test_a_curly_apostrophe_and_an_accent_read_the_same(self):
        self.assertTrue(self.itself("ZA\u2019ATAR", terms=("za'atar",)))
        self.assertTrue(self.itself("Jalape\u00f1o Hot Sauce", terms=("jalapeno hot sauce",)))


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
                         "may contain wheat")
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

    def test_the_record_passes_the_checker_when_the_entry_says_as_much(self):
        with tempfile.TemporaryDirectory() as folder:
            data = write_data(folder, self.labels())
            root = helpers.copy_fixture(folder)
            done = subprocess.run(
                [sys.executable, os.path.join(helpers.REPOSITORY, "tools", "survey.py"),
                 "--root", root, "--data", data, "--write", "soy-sauce", "soy sauce"],
                capture_output=True, text=True, check=False)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn("full survey: contains soy; may contain wheat", done.stdout)
            report, _ = check.check(root)
            # The entry says nothing of milk, which one label in fourteen
            # declares, from one maker: below the threshold, so no fault.
            # It is listed as holding wheat for certain, and 13 labels in
            # 14 back only "may", so that listing now wants a source.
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
