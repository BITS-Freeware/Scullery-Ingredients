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
    {"id": "turkey-bacon", "kind": "ingredient", "name": "turkey bacon"},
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
        return {item["line"] + (f" ({item['crowded']})" if item["crowded"] else ""): item
                for item in listed}, looked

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
        self.assertEqual(sorted(found), ["chicken tenders (apart)"])
        self.assertEqual(found["chicken tenders (apart)"]["labels"], 3)
        # Forty plain packs would hide the three by sheer number, were
        # the two kinds counted together.
        found, _ = self.scan(crowd + packs(250, "Chicken Tenders", "Chicken, salt.", 60))
        self.assertEqual(sorted(found), ["chicken tenders (apart)"])
        self.assertEqual(found["chicken tenders (apart)"]["lacks"], {"wheat": (3, 3)})
        # A class the plain packs show is listed once, with their counts,
        # and the crowded packs add only what is new.
        found, _ = self.scan(crowd + packs(320, "Crispy Chicken Tenders", "Chicken, wheat.")
                             + packs(330, "Hot Honey Crunch Chicken Tenders", "Chicken, soy."))
        self.assertEqual(sorted(found), ["chicken tenders", "chicken tenders (apart)"])
        self.assertEqual(found["chicken tenders"]["lacks"], {"wheat": (3, 3)})
        self.assertEqual(found["chicken tenders (apart)"]["lacks"], {"soy": (3, 3)})
        # Too few of each kind, and enough together.
        found, _ = self.scan(packs(340, "Chicken Tenders", "Chicken, wheat.", 2)
                             + packs(350, "Uncooked Breaded Chicken Tenders", "Chicken, wheat.", 2))
        self.assertEqual(sorted(found), ["chicken tenders (together)"])
        self.assertEqual(found["chicken tenders (together)"]["labels"], 4)
        found, _ = self.scan(packs(270, "Hot & Spicy Fried Pork Skins", "Pork, whey."))
        self.assertEqual(sorted(found), ["pork skins"])

    def test_a_label_counts_under_the_longest_name_it_ends_with(self):
        found, looked = self.scan(
            packs(360, "Boneless Chicken Breast", "Chicken, soy protein.")
            + packs(370, "Chicken Breast Strips", "Chicken, wheat flour."))
        self.assertEqual(sorted(found), ["chicken breast", "chicken breast strips"])
        self.assertEqual(looked, 2)
        self.assertEqual(found["chicken breast strips"]["entries"], ["chicken-breast"])
        # Bacon is a name too, and these labels aren't sold as it.
        found, _ = self.scan(packs(380, "Uncured Turkey Bacon", "Turkey, soy protein.")
                             + packs(390, "Turkey Bacon Bits", "Turkey, wheat flour."))
        self.assertEqual(sorted(found), ["turkey bacon", "turkey bacon bits"])
        self.assertEqual(found["turkey bacon bits"]["entries"], ["turkey-bacon"])
        # That holds when only bacon is asked for: the labels are still
        # turkey bacon's, so they bring up no line at all.
        found, _ = self.scan(packs(380, "Uncured Turkey Bacon", "Turkey, soy protein.")
                             + packs(390, "Turkey Bacon Bits", "Turkey, wheat flour."),
                             wanted={"bacon"})
        self.assertEqual(sorted(found), [])

    def test_a_one_word_name_counts_whatever_comes_before_it(self):
        labels = packs(400, "Pork Bacon", "Pork, soy protein.")
        self.assertEqual(sorted(self.scan(labels)[0]), ["bacon", "pork bacon"])
        self.assertEqual(sorted(self.scan(labels, wanted={"bacon"})[0]), ["bacon"])

    def test_a_joined_name_gives_way_to_a_shorter_one_that_is_not(self):
        names = scan.names_of(ENTRIES)
        found = scan.phrases_in("Hickory & Turkey Bacon", names, names)
        self.assertEqual([" ".join(phrase) for phrase, _, _ in found], ["bacon"])
        found = scan.phrases_in("Hickory & Turkey Bacon Bits", names, names)
        self.assertEqual([" ".join(phrase) for phrase, _, _ in found], ["bacon bit"])
        self.assertEqual(scan.phrases_in("Turkey Bacon & Cheese", names, names), [])

    def test_what_may_stand_before_a_name(self):
        names = scan.names_of(ENTRIES)

        def held(description):
            return [(written, crowd)
                    for _, written, crowd in scan.phrases_in(description, names, names)]
        self.assertEqual(held("UNCURED PEPPERONI, SLICED"), [("pepperoni", False)])
        self.assertEqual(held("Original Sliced Pepperoni"), [("pepperoni", False)])
        self.assertEqual(held("Supreme Deluxe Pepperoni"), [("pepperoni", True)])
        self.assertEqual(held("Zesty 12 Pepperoni"), [("pepperoni", False)])
        self.assertEqual(held("Zesty or Original Pepperoni"), [("pepperoni", False)])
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
        self.assertEqual(held("Bacon Classics"), ["bacon"])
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
        one_in_twenty = (packs(900, "Beef Sticks", "Beef, salt.", 38)
                         + packs(940, "Beef Sticks", "Beef, soy protein.", 2))
        self.assertEqual(self.scan(one_in_twenty)[0]["beef sticks"]["lacks"], {"soy": (2, 2)})

    def test_a_line_that_warns_is_not_listed(self):
        found, looked = self.scan(packs(500, "Pepperoni Slices", "Pork, soy protein."))
        self.assertEqual((found, looked), ({}, 1))

    def test_a_line_that_leaves_a_word_over_is_listed_with_the_word(self):
        found, looked = self.scan(
            packs(510, "Chicken Nuggets", "Chicken, wheat flour.")
            + packs(520, "Beef Sticks", "Beef, soy protein."))
        self.assertEqual(looked, 2)
        self.assertEqual(found["chicken nuggets"]["left"], "nugget")
        self.assertEqual(found["chicken nuggets"]["reads"], ["chicken"])
        self.assertEqual(found["chicken nuggets"]["lacks"], {"wheat": (3, 3)})
        self.assertEqual(found["beef sticks"]["left"], "")

    def test_sauce_seasoning_and_paste_are_kept_as_the_word_after_a_name(self):
        names = scan.names_of(ENTRIES)

        def held(description):
            return [written for _, written, _ in scan.phrases_in(description, names, names)]
        self.assertEqual(held("Beef Seasoning"), ["beef seasoning"])
        self.assertEqual(held("Chicken Sauce 12 oz"), ["chicken sauce"])
        self.assertEqual(held("Original Pork Pastes"), ["pork pastes"])
        self.assertEqual(held("Beef Spice Blend"), ["beef"])
        self.assertEqual(held("Beef Spice Seasoning"), ["beef seasoning"])
        self.assertEqual(held("Chicken With Sauce"), ["chicken"])
        self.assertEqual(held("Chicken In Sauce 12 oz"), ["chicken"])
        self.assertEqual(held("Beef Alfredo Sauce"), ["beef alfredo"])
        self.assertEqual(held("Garlic Alfredo Sauce"), [])
        # A run for one entry counts a label as a run for all of them does.
        every = dict(names)
        every[("beef", "sauce")] = ["beef-sauce"]
        beef = {("beef",): names[("beef",)]}
        self.assertEqual(scan.phrases_in("Beef Sauce", beef, every), [])
        self.assertEqual([written for _, written, _ in scan.phrases_in("Beef Sauce", every, every)],
                         ["beef sauce"])
        self.assertEqual([written for _, written, _ in scan.phrases_in("Beef With Sauce", beef, every)],
                         ["beef"])
        found, _ = self.scan(packs(540, "Beef Seasoning", "Salt, soy protein."))
        self.assertEqual(found["beef seasoning"]["left"], "seasoning")
        self.assertEqual(found["beef seasoning"]["lacks"], {"soy": (3, 3)})
        self.assertNotIn("beef", found)

    def test_only_a_current_us_label_counts_and_once_per_barcode(self):
        labels = (packs(600, "Beef Sticks", "Beef, soy protein.", 2)
                  + packs(610, "Beef Sticks", "Beef, soy protein.", 1, country="Canada")
                  + packs(620, "Beef Sticks", "Beef, soy protein.", 1, discontinued="2025-01-01")
                  + packs(630, "Beef Sticks", "Beef, soy protein.", 1, date="2019-01-01")
                  + packs(640, "Beef Sticks", "Beef, soy protein.", 1, barcode="600")
                  + packs(650, "Beef Sticks", " ", 1))
        self.assertEqual(self.scan(labels), ({}, 0))

    def test_a_label_is_current_by_either_date(self):
        labels = packs(800, "Beef Sticks", "Beef, soy protein.")
        for _, branded in labels:
            branded["available_date"] = "2019-01-01"
        self.assertEqual(sorted(self.scan(labels)[0]), ["beef sticks"])
        for _, branded in labels:
            branded["modified_date"], branded["available_date"] = "2019-01-01", "2024-05-01"
        self.assertEqual(sorted(self.scan(labels)[0]), ["beef sticks"])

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
