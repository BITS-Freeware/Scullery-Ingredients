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
        # The word before a name makes a line of its own, with its own labels.
        self.assertEqual(sorted(found), [
            "bacon bits", "beef sticks", "breaded chicken tenders", "chicken strips",
            "chicken tenders", "imitation bacon bits", "pork skins"])
        self.assertEqual(found["imitation bacon bits"]["entries"], ["bacon"])
        self.assertEqual(found["imitation bacon bits"]["left"], "imitation")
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

    def test_the_counts_and_the_labels_behind_a_line_are_written_by_the_tool(self):
        found, _ = self.scan(
            packs(100, "Fried Pork Skins", "Pork skins, salt, whey.")
            + packs(110, "Hot & Spicy Chicharrones Fried Pork Skins", "Pork skins, milk.", 2)
            + packs(113, "Fried Pork Skins", "Pork skins, salt, peanuts.", 1)
            + packs(150, "Chicken Strips", "Chicken, wheat flour, egg."))
        strips, skins = found["chicken strips"], found["pork skins"]
        self.assertEqual(strips["declare"], {"egg": 3, "wheat": 3})
        self.assertEqual(scan.counts(strips), "Of 3 labels, 3 declare egg and 3 wheat.")
        self.assertEqual(strips["behind"]["egg"], [
            [150, "Chicken Strips", False], [151, "Chicken Strips", False],
            [152, "Chicken Strips", False]])
        # one label in six declares peanuts: too few to list the line for,
        # and still counted and named, so that a reason can't leave it out
        self.assertEqual(skins["lacks"], {"milk": (5, 5)})
        self.assertEqual(skins["declare"], {"milk": 5, "peanuts": 1})
        self.assertEqual(scan.counts(skins), "Of 6 labels, 5 declare milk and 1 peanuts.")
        self.assertEqual(skins["behind"]["peanuts"], [[113, "Fried Pork Skins", False]])
        self.assertEqual([record for record, _, _ in skins["behind"]["milk"]],
                         [100, 101, 102, 110, 111])
        self.assertEqual(scan.labels_behind(skins, most=2), [
            "Of 6 labels, 5 declare milk and 1 peanuts.",
            "milk, on 5 of the phrase's labels: 100 Fried Pork Skins; 101 Fried Pork Skins; "
            "and 3 more",
            "peanuts, on 1 of the phrase's labels: 113 Fried Pork Skins"])
        self.assertEqual(
            scan.counts({"labels": 9, "declare": {"milk": 4, "tree-nuts": 2, "soy": 1}}),
            "Of 9 labels, 4 declare milk, 2 tree nuts, and 1 soy.")
        self.assertEqual(scan.counts({"labels": 9, "declare": {"milk": 1, "soy": 3}}),
                         "Of 9 labels, 1 declares milk and 3 soy.")
        self.assertEqual(
            scan.counts({"labels": 4, "declare": {}}),
            "Of 4 labels, none declares a class the line doesn't warn of.")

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
        # One word stands before "breaded chicken tenders", so that line
        # isn't crowded.
        self.assertEqual(sorted(found), ["breaded chicken tenders", "chicken tenders (apart)"])
        self.assertEqual(found["chicken tenders (apart)"]["labels"], 3)
        # Forty plain packs would hide the three by sheer number, were
        # the two kinds counted together.
        found, _ = self.scan(crowd + packs(250, "Chicken Tenders", "Chicken, salt.", 60))
        self.assertEqual(sorted(found), ["breaded chicken tenders", "chicken tenders (apart)"])
        self.assertEqual(found["chicken tenders (apart)"]["lacks"], {"wheat": (3, 3)})
        # A class the plain packs show is listed once, with their counts,
        # and the crowded packs add only what is new.
        found, _ = self.scan(crowd + packs(320, "Crispy Chicken Tenders", "Chicken, wheat.")
                             + packs(330, "Hot Honey Crunch Chicken Tenders", "Chicken, soy."))
        self.assertEqual(sorted(found), [
            "breaded chicken tenders", "chicken tenders", "chicken tenders (apart)",
            "crispy chicken tenders", "crunch chicken tenders"])
        self.assertEqual(found["chicken tenders"]["lacks"], {"wheat": (3, 3)})
        self.assertEqual(found["chicken tenders (apart)"]["lacks"], {"soy": (3, 3)})
        self.assertEqual(found["crunch chicken tenders"]["lacks"], {"soy": (3, 3)})
        # The labels behind a line are those of every set, each marked, so
        # that a reason for the crowded packs' soy can't leave out the wheat
        # on the crowded packs too.
        apart = found["chicken tenders (apart)"]
        self.assertEqual(apart["declare"], {"wheat": 3, "soy": 3})
        self.assertEqual([(record, crowded) for record, _, crowded in apart["behind"]["wheat"]],
                         [(230, True), (231, True), (232, True), (320, False), (321, False),
                          (322, False)])
        self.assertEqual(apart["behind"], found["chicken tenders"]["behind"])
        # The sentence says which labels it counts, and a second one counts
        # the whole phrase, so that neither is taken for the other.
        self.assertEqual((apart["labels"], apart["of"]), (6, 9))
        self.assertEqual(scan.labels_behind(apart)[:2], [
            "Of the 6 labels with more words before the name, 3 declare wheat and 3 soy.",
            "Of all 9 labels of the phrase, 6 declare wheat and 3 soy."])
        self.assertEqual(scan.labels_behind(found["chicken tenders"])[:2], [
            "Of the 3 labels without more words before the name, 3 declare wheat.",
            "Of all 9 labels of the phrase, 6 declare wheat and 3 soy."])
        self.assertEqual(scan.labels_behind(apart)[3],
                         "soy, on 3 of the phrase's labels: "
                         "330 Hot Honey Crunch Chicken Tenders (more words before the name); "
                         "331 Hot Honey Crunch Chicken Tenders (more words before the name); "
                         "332 Hot Honey Crunch Chicken Tenders (more words before the name)")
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
        self.assertEqual(sorted(found), ["boneless chicken breast", "chicken breast",
                                         "chicken breast strips"])
        self.assertEqual(looked, 3)
        self.assertEqual(found["chicken breast strips"]["entries"], ["chicken-breast"])
        # Bacon is a name too, and these labels aren't sold as it.
        found, _ = self.scan(packs(380, "Uncured Turkey Bacon", "Turkey, soy protein.")
                             + packs(390, "Turkey Bacon Bits", "Turkey, wheat flour."))
        self.assertEqual(sorted(found), ["turkey bacon", "turkey bacon bits",
                                         "uncured turkey bacon"])
        self.assertEqual(found["turkey bacon bits"]["entries"], ["turkey-bacon"])
        self.assertEqual(found["uncured turkey bacon"]["entries"], ["turkey-bacon"])
        # That holds when only bacon is asked for: the labels are still
        # turkey bacon's, so they bring up no line at all.
        found, _ = self.scan(packs(380, "Uncured Turkey Bacon", "Turkey, soy protein.")
                             + packs(390, "Turkey Bacon Bits", "Turkey, wheat flour."),
                             wanted={"bacon"})
        self.assertEqual(sorted(found), [])

    def test_a_one_word_name_counts_whatever_comes_before_it(self):
        labels = packs(400, "Pork Bacon", "Pork, soy protein.")
        found, _ = self.scan(labels)
        self.assertEqual(sorted(found), ["bacon", "pork bacon"])
        # The line is pork's, with a word after it, and bacon's, with a
        # word before it, so a run for either one reads it.
        self.assertEqual(found["pork bacon"]["entries"], ["bacon", "pork"])
        found, _ = self.scan(labels, wanted={"bacon"})
        self.assertEqual(sorted(found), ["bacon", "pork bacon"])
        self.assertEqual(found["pork bacon"]["entries"], ["bacon"])
        self.assertEqual(found["pork bacon"]["labels"], 3)
        self.assertEqual(sorted(self.scan(labels, wanted={"pork"})[0]), ["pork bacon"])

    def test_a_run_for_one_entry_counts_a_phrase_as_a_run_for_all_does(self):
        """ "Turkey Bacon Pork" ends in pork, with bacon before it, and
        "bacon pork" is bacon's phrase only through the label that says no
        more. A run for bacon still counts all five."""
        labels = (packs(800, "Bacon Pork", "Pork, soy protein.")
                  + packs(810, "Turkey Bacon Pork", "Turkey, pork, soy protein.", 2))
        whole, _ = self.scan(labels)
        self.assertEqual(whole["bacon pork"]["labels"], 5)
        self.assertEqual(whole["bacon pork"]["entries"], ["bacon", "pork"])
        for wanted, entries in (("bacon", ["bacon"]), ("pork", ["pork"])):
            found, _ = self.scan(labels, wanted={wanted})
            self.assertEqual(found["bacon pork"]["labels"], 5)
            self.assertEqual(found["bacon pork"]["lacks"], whole["bacon pork"]["lacks"])
            self.assertEqual(found["bacon pork"]["entries"], entries)
        # Turkey bacon's own phrases stay out of a run for bacon.
        found, _ = self.scan(labels, wanted={"bacon"})
        self.assertNotIn("turkey bacon pork", found)

    def test_the_word_before_a_name_makes_a_line_of_its_own(self):
        """Among all the labels that end in a name, those of another food
        sold under it are too few to show."""
        labels = (packs(500, "Bacon", "Pork, salt.", 120)
                  + packs(700, "Coconut Bacon", "Coconut, soy sauce.")
                  + packs(710, "Smoky Maple Coconut Bacon", "Coconut, soy sauce, wheat.", 2))
        found, _ = self.scan(labels, wanted={"bacon"})
        # Five labels in 125 are too few for "bacon" to be listed.
        self.assertEqual(sorted(found), ["coconut bacon", "coconut bacon (together)"])
        self.assertEqual(found["coconut bacon"]["reads"], ["bacon"])
        self.assertEqual(found["coconut bacon"]["left"], "coconut")
        self.assertEqual(found["coconut bacon"]["entries"], ["bacon"])
        self.assertEqual(found["coconut bacon"]["lacks"], {"soy": (3, 3)})
        self.assertEqual(found["coconut bacon (together)"]["labels"], 5)
        self.assertEqual(found["coconut bacon (together)"]["lacks"], {"wheat": (2, 2)})
        names = scan.names_of(ENTRIES)

        def held(description):
            return [(written, crowd)
                    for _, written, crowd in scan.phrases_in(description, names, names)]
        # A size, a number, a plain word, or a joining word before a name
        # makes no line, and neither does a word that makes a longer name.
        self.assertEqual(held("Organic Pepperoni"), [("pepperoni", False)])
        self.assertEqual(held("Zesty 12 Pepperoni"), [("pepperoni", False)])
        self.assertEqual(held("The Pepperoni"), [("pepperoni", False)])
        self.assertEqual(held("Hickory & Turkey Bacon"), [("bacon", True)])
        self.assertEqual(held("Hickory & Turkey Bacon Bits"), [("bacon bits", True)])
        # More than one word before the two is a crowd, as before a name.
        self.assertEqual(held("Thin Crust Pizza Pepperoni"),
                         [("pepperoni", True), ("pizza pepperoni", True)])
        self.assertEqual(held("Supreme Deluxe Pepperoni"),
                         [("pepperoni", True), ("deluxe pepperoni", False)])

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
        self.assertEqual(held("UNCURED PEPPERONI, SLICED"),
                         [("pepperoni", False), ("uncured pepperoni", False)])
        self.assertEqual(held("Original Sliced Pepperoni"),
                         [("pepperoni", False), ("sliced pepperoni", False)])
        self.assertEqual(held("Supreme Deluxe Pepperoni")[0], ("pepperoni", True))
        self.assertEqual(held("Zesty 12 Pepperoni"), [("pepperoni", False)])
        self.assertEqual(held("Zesty or Original Pepperoni"), [("pepperoni", False)])
        self.assertEqual(held("Hot & Spicy Fried Pork Skins"), [("pork skins", False)])
        self.assertEqual(held("Pork Skins"), [("pork skins", False)])
        self.assertEqual(held("Pork & Skins"), [])
        self.assertEqual(held("Boneless Chicken Breast"),
                         [("chicken breast", False), ("boneless chicken breast", False)])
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
