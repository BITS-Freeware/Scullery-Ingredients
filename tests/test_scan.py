"""tools/scan.py: the search of the label data for lines that are read in
full and warn of less than their labels show."""

import os
import sys
import tempfile
import unittest

import helpers  # noqa: F401  (puts tools/ on the path)
import scan
from test_survey import label, write_data

ENTRIES = [
    {"id": "pork", "kind": "ingredient", "name": "pork"},
    {"id": "bacon", "kind": "ingredient", "name": "bacon", "aliases": ["bacon bit"]},
    {"id": "beef", "kind": "ingredient", "name": "beef"},
    {"id": "chicken", "kind": "ingredient", "name": "chicken"},
    {"id": "chicken-breast", "kind": "ingredient", "name": "chicken breast",
     "aliases": ["chicken tender"]},
    {"id": "pepperoni", "kind": "ingredient", "name": "pepperoni"},
    {"id": "old", "kind": "ingredient", "name": "mutton", "status": "retired"},
    {"id": "meat", "kind": "category", "name": "Meat"},
]
# The words the app skips, as its reader showed for each: a line that ends
# in one reads in full as the food before it.
SKIPPED = {"skin", "strip", "stick", "bit", "tender", "slice"}
WARNED = {"pepperoni": {"soy": "may"}}


def read(lines):
    """Reads as the app does for these lines: the longest name at each
    word, a skipped word passed over, and any other word left over."""
    names = scan.names_of(ENTRIES)
    answers = []
    for line in lines:
        words, identifiers, left, held = list(scan.fold(line)), [], [], {}
        while words:
            for length in range(len(words), 0, -1):
                if tuple(words[:length]) in names:
                    identifiers += names[tuple(words[:length])]
                    words = words[length:]
                    break
            else:
                if words[0] not in SKIPPED:
                    left.append(words[0])
                words = words[1:]
        for identifier in identifiers:
            held.update(WARNED.get(identifier, {}))
        answers.append((identifiers, " ".join(left), held))
    return answers


def packs(first, description, ingredients, count=3, **more):
    return [label(first + n, description, ingredients, maker=f"M{first + n}", **more)
            for n in range(count)]


class ScanTests(unittest.TestCase):
    def scan(self, labels, wanted=None, least=scan.LEAST):
        with tempfile.TemporaryDirectory() as folder:
            listed, looked = scan.scan(write_data(folder, labels), ENTRIES, wanted, read, least)
        return {item["line"]: item for item in listed}, looked

    def test_the_five_names_that_hid_an_allergen_are_listed(self):
        found, _ = self.scan(
            packs(100, "Fried Pork Skins", "Pork skins, salt, whey.")
            + packs(110, "Hot & Spicy Chicharrones Fried Pork Skins", "Pork skins, milk.", 2)
            + packs(120, "Imitation Bacon Bits", "Soy flour, oil, salt.")
            + packs(130, "Original Beef Sticks, Original", "Beef, soy protein.")
            + packs(140, "Breaded Chicken Tenders", "Chicken, wheat flour.")
            + packs(150, "Chicken Strips", "Chicken, wheat flour, egg."))
        self.assertEqual(sorted(found), ["bacon bits", "beef sticks", "chicken strips",
                                         "chicken tenders", "pork skins"])
        self.assertEqual(found["pork skins"]["reads"], ["pork"])
        self.assertEqual(found["pork skins"]["labels"], 5)
        self.assertEqual(found["pork skins"]["lacks"], {"milk": (5, 5)})
        self.assertEqual(found["pork skins"]["entries"], ["pork"])
        self.assertEqual(found["bacon bits"]["reads"], ["bacon"])
        self.assertEqual(found["chicken tenders"]["reads"], ["chicken-breast"])
        self.assertEqual(found["chicken strips"]["lacks"], {"egg": (3, 3), "wheat": (3, 3)})
        self.assertEqual(
            scan.sentence(found["beef sticks"]),
            "beef sticks: read as beef; 3 labels from 3 makers; "
            "no warning of soy on 3 from 3 makers")

    def test_a_joined_food_is_not_the_food(self):
        found, looked = self.scan(
            packs(200, "Cheese Food With Bacon Bits", "Milk, bacon.")
            + packs(210, "Chicken & Rice", "Chicken, rice, wheat.")
            + packs(220, "Cheddar and Pepperoni", "Milk, pork.")
            + packs(240, "Seasoning for Chicken Strips", "Wheat flour, spices."))
        self.assertEqual((found, looked), ({}, 0))

    def test_labels_with_more_words_before_a_name_are_kept_apart(self):
        """They often name another food, and sometimes they are the only
        labels that show what the line lacks."""
        crowd = packs(230, "Uncooked Breaded Chicken Tenders", "Chicken, wheat flour.")
        found, _ = self.scan(crowd)
        self.assertEqual(found["chicken tenders"]["crowded"], True)
        self.assertEqual(found["chicken tenders"]["labels"], 3)
        plain_packs = packs(250, "Chicken Tenders", "Chicken, salt.", 4)
        found, _ = self.scan(crowd + plain_packs)
        self.assertEqual(found["chicken tenders"]["crowded"], True)
        self.assertEqual(found["chicken tenders"]["labels"], 7)
        found, _ = self.scan(crowd + packs(260, "Crispy Chicken Tenders", "Chicken, wheat."))
        self.assertEqual(found["chicken tenders"]["crowded"], False)
        self.assertEqual(found["chicken tenders"]["labels"], 3)
        found, _ = self.scan(packs(270, "Hot & Spicy Fried Pork Skins", "Pork, whey."))
        self.assertEqual(found["pork skins"]["crowded"], False)

    def test_what_may_stand_before_a_name(self):
        names = scan.names_of(ENTRIES)

        def held(description):
            return [(written, crowd)
                    for _, written, crowd in scan.phrases_in(description, names, names)]
        self.assertEqual(held("UNCURED PEPPERONI, SLICED"), [("pepperoni", False)])
        self.assertEqual(held("Original Sliced Pepperoni"), [("pepperoni", False)])
        self.assertEqual(held("Supreme Deluxe Pepperoni"), [("pepperoni", True)])
        self.assertEqual(held("Hot & Spicy Fried Pork Skins"), [("pork skins", False)])
        self.assertEqual(held("Pork Skins"), [("pork skins", False)])
        self.assertEqual(held("Pork & Skins"), [])
        self.assertEqual(held("Boneless Chicken Breast"), [("chicken breast", False)])
        self.assertEqual(held("Mutton Chops"), [])
        self.assertEqual(held(""), [])

    def test_a_size_a_number_or_a_plain_word_at_the_end_is_passed_over(self):
        names = scan.names_of(ENTRIES)

        def held(description):
            return [written for _, written, _ in scan.phrases_in(description, names, names)]
        self.assertEqual(held("Beef 12"), ["beef"])
        self.assertEqual(held("Bacon Original"), ["bacon"])
        self.assertEqual(held("Chicken Strips Original 12 oz"), ["chicken strips"])
        self.assertEqual(held("Original 12"), [])
        self.assertEqual(held("Fried Pork Skins Barbecue"), [])
        self.assertEqual(held("Beef Stick Snack Pack"), [])

    def test_only_the_entries_asked_for_are_looked_at(self):
        labels = (packs(300, "Chicken Strips", "Chicken, wheat flour.")
                  + packs(310, "Beef Sticks", "Beef, soy protein."))
        self.assertEqual(sorted(self.scan(labels, ["beef"])[0]), ["beef sticks"])
        self.assertEqual(sorted(self.scan(labels, ["chicken-breast"])[0]), [])
        self.assertEqual(sorted(self.scan(labels)[0]), ["beef sticks", "chicken strips"])

    def test_a_line_is_listed_only_when_enough_labels_show_what_it_lacks(self):
        few = packs(400, "Beef Sticks", "Beef, soy protein.", 2)
        self.assertEqual(self.scan(few), ({}, 0))
        self.assertEqual(sorted(self.scan(few, least=2)[0]), ["beef sticks"])
        one_maker = [label(410 + n, "Beef Sticks", "Beef, soy protein.", maker="Same")
                     for n in range(3)]
        self.assertEqual(self.scan(one_maker), ({}, 1))
        rare = (packs(420, "Beef Sticks", "Beef, salt.", 40)
                + packs(470, "Beef Sticks", "Beef, soy protein.", 2))
        self.assertEqual(self.scan(rare), ({}, 1))
        common = rare + packs(480, "Beef Sticks", "Beef, soy sauce.", 1)
        self.assertEqual(self.scan(common)[0]["beef sticks"]["lacks"], {"soy": (3, 3)})

    def test_a_line_that_warns_or_leaves_a_word_over_is_not_listed(self):
        found, looked = self.scan(
            packs(500, "Pepperoni Slices", "Pork, soy protein.")
            + packs(510, "Chicken Nuggets", "Chicken, wheat flour."))
        self.assertEqual((found, looked), ({}, 2))

    def test_only_a_current_us_label_counts_and_once_per_barcode(self):
        labels = (packs(600, "Beef Sticks", "Beef, soy protein.", 2)
                  + packs(610, "Beef Sticks", "Beef, soy protein.", 1, country="Canada")
                  + packs(620, "Beef Sticks", "Beef, soy protein.", 1, discontinued="2025-01-01")
                  + packs(630, "Beef Sticks", "Beef, soy protein.", 1, date="2019-01-01")
                  + packs(640, "Beef Sticks", "Beef, soy protein.", 1, barcode="600")
                  + packs(650, "Beef Sticks", " ", 1))
        self.assertEqual(self.scan(labels), ({}, 0))

    def test_the_newest_label_of_a_barcode_is_the_one_read(self):
        old = packs(700, "Beef Sticks", "Beef, soy protein.", date="2023-01-01")
        new = [label(710 + n, "Beef Sticks", "Beef, salt.", maker=f"M{700 + n}",
                     barcode=f"000{700 + n}", date="2024-06-01") for n in range(3)]
        self.assertEqual(self.scan(old + new), ({}, 1))
        self.assertEqual(sorted(self.scan(old)[0]), ["beef sticks"])

    def test_a_reason_is_read_and_a_bad_list_is_refused(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(scan.reasons(root), {})
            path = os.path.join(root, scan.REASONS)
            os.makedirs(os.path.dirname(path))
            good = {"lines": [{"line": "Chicken Parmesan", "reason": "A dish, not an ingredient."}]}
            scan.catalogue.write_json(path, good)
            self.assertEqual(scan.reasons(root),
                             {("chicken", "parmesan"): "A dish, not an ingredient."})
            for bad in ({"lines": [{"line": "chicken parmesan", "reason": " "}]},
                        {"lines": [{"line": "", "reason": "None."}]},
                        {"lines": [{"line": "beef chili"}]},
                        {"lines": good["lines"] * 2},
                        {"lines": [dict(good["lines"][0], more=1)]},
                        {"terms": []}, []):
                scan.catalogue.write_json(path, bad)
                with self.assertRaises(scan.Refused):
                    scan.reasons(root)


if __name__ == "__main__":
    sys.exit(unittest.main())
