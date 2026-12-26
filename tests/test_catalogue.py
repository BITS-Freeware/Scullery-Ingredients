"""Folding, the file layout, and contents and allergens as the app works
them out (docs/ROADMAP.md, "The data" and "The checks")."""

import os
import tempfile
import unittest

import helpers
import catalogue
from catalogue import Names, Tree, dumps, singular, words


def entry(identifier, parent=None, kind="ingredient", **fields):
    made = {"id": identifier, "kind": kind, "name": identifier.replace("-", " ")}
    if parent:
        made["parentId"] = parent
    made.update(fields)
    return made


def table(**classes):
    return [{"id": name, "nodes": [], "mayNodes": [], "exactMayNodes": [], **lists}
            for name, lists in classes.items()]


class FoldingTests(unittest.TestCase):
    def test_simple_plurals(self):
        cases = {
            "berries": "berry", "tomatoes": "tomato", "leaves": "leaf", "peaches": "peach",
            "radishes": "radish", "glasses": "glass", "boxes": "box", "carrots": "carrot",
            "molasses": "molass", "hummus": "hummus", "peas": "pea", "pea": "pea", "gas": "gas",
            "olives": "olif", "cookies": "cooky", "swiss": "swiss",
        }
        for word, expected in cases.items():
            self.assertEqual(singular(word), expected, word)

    def test_words_fold_case_and_accents(self):
        self.assertEqual(words("Crème Fraîche"), ["creme", "fraiche"])
        self.assertEqual(words("JALAPEÑOS"), ["jalapeno"])

    def test_hyphen_and_straight_apostrophe_stay_in_the_word(self):
        self.assertEqual(words("whole-wheat flour"), ["whole-wheat", "flour"])
        self.assertEqual(words("za'atar"), ["za'atar"])
        self.assertEqual(words("'nduja"), ["nduja"])

    def test_a_hyphen_before_a_coating_word_is_a_space(self):
        for ending in ("covered", "coated", "dipped", "filled", "stuffed", "crusted", "glazed",
                       "topped"):
            self.assertEqual(words(f"almond-{ending} dates"), ["almond", ending, "date"])
        self.assertEqual(words("Blue-Cheese-Stuffed peppers"),
                         ["blue-cheese", "stuffed", "pepper"])
        # Only at the end of a word, and only with a food before it.
        for word in ("dairy-free", "half-and-half", "-stuffed", "stuffed-crust", "un-stuffing"):
            self.assertEqual(words(word), [word])

    def test_an_ampersand_is_the_word_and(self):
        self.assertEqual(words("half & half, chilled"), ["half", "and", "half", "chilled"])
        self.assertEqual(words("half&half"), ["half", "and", "half"])

    def test_any_other_mark_ends_the_word(self):
        self.assertEqual(words("za\u2019atar"), ["za", "atar"])
        self.assertEqual(words("soy - sauce ' now"), ["soy", "sauce", "now"])


class LayoutTests(unittest.TestCase):
    def test_the_same_data_gives_the_same_text(self):
        data = {"entries": [{"id": "a", "aliases": ["b", "c"], "weights": [{"unit": "cup"}]}]}
        self.assertEqual(dumps(data), dumps(data))
        self.assertEqual(
            dumps(data),
            '{\n  "entries": [\n    {\n      "id": "a",\n      "aliases": ["b", "c"],\n'
            '      "weights": [\n        {\n          "unit": "cup"\n        }\n      ]\n'
            '    }\n  ]\n}')

    def test_a_long_list_is_packed_into_lines_of_100_columns(self):
        text = dumps({"aliases": ["ingredient number %d" % n for n in range(12)]})
        self.assertTrue(all(len(line) <= 100 for line in text.split("\n")))
        self.assertGreater(text.count("\n"), 3)

    def test_the_layout_reads_back_as_the_same_data(self):
        data = helpers.catalogue.read_json(
            helpers.FIXTURE + "/catalogue/ingredients/pantry/staples.json")
        self.assertEqual(helpers.catalogue.json.loads(dumps(data)), data)


class AllergenTests(unittest.TestCase):
    def setUp(self):
        self.entries = [
            entry("dairy", kind="category"),
            entry("milk", "dairy"),
            entry("cheese", "milk"),
            entry("nut", kind="category"),
            entry("almond", "nut"),
            entry("oil"),
            entry("peanut"),
            entry("peanut-oil", "oil", contains=["peanut"]),
            entry("olive-oil", "oil"),
            entry("pesto", contains=["cheese", "almond"]),
            entry("pasta-salad", contains=["pesto"]),
            entry("sausage", mayContain=["milk"]),
            entry("chicken-sausage", "sausage"),
            entry("flour"),
            entry("rice-flour", "flour"),
            entry("stew", mayContain=["pesto"]),
        ]
        self.tree = Tree(self.entries)
        self.classes = table(
            milk={"nodes": ["dairy"]}, nuts={"nodes": ["nut"]},
            peanuts={"nodes": ["peanut", "peanut-oil"], "mayNodes": ["stew"]},
            wheat={"exactMayNodes": ["flour"]})

    def found(self, *identifiers):
        return self.tree.allergens(self.classes, list(identifiers))

    def test_an_entry_under_a_class_holds_it(self):
        self.assertEqual(self.found("cheese"), {"milk": "contains"})

    def test_what_an_entry_contains_counts_through_what_that_contains(self):
        self.assertEqual(self.found("pasta-salad"), {"milk": "contains", "nuts": "contains"})

    def test_children_inherit_contains_and_not_may_contain(self):
        self.assertEqual(self.found("sausage"), {"milk": "may"})
        self.assertEqual(self.found("chicken-sausage"), {})

    def test_a_plain_parent_may_hold_a_class_listed_under_it(self):
        self.assertEqual(self.found("oil"), {"peanuts": "may"})
        self.assertEqual(self.found("olive-oil"), {})
        self.assertEqual(self.found("peanut-oil"), {"peanuts": "contains"})

    def test_a_child_that_only_contains_does_not_reach_its_plain_parent(self):
        """The app looks for the class's own entries under the parent. A
        child that holds the class only through `contains` isn't one, so
        the parent needs its own `mayContain`."""
        entries = [entry("egg"), entry("bread"), entry("brioche", "bread", contains=["egg"])]
        classes = table(egg={"nodes": ["egg"]})
        tree = Tree(entries)
        self.assertEqual(tree.allergens(classes, ["brioche"]), {"egg": "contains"})
        self.assertEqual(tree.allergens(classes, ["bread"]), {})

    def test_what_an_entry_may_contain_brings_its_contents_as_may(self):
        self.assertEqual(self.found("stew"), {"milk": "may", "nuts": "may", "peanuts": "may"})

    def test_exact_may_only_when_the_line_names_the_entry_itself(self):
        self.assertEqual(self.found("flour"), {"wheat": "may"})
        self.assertEqual(self.found("rice-flour"), {})

    def test_a_line_with_two_entries_holds_what_either_holds(self):
        self.assertEqual(self.found("cheese", "olive-oil"), {"milk": "contains"})

    def test_a_loop_in_contains_ends(self):
        tree = Tree([entry("a", contains=["b"]), entry("b", contains=["a"])])
        self.assertEqual(tree.contents("a")[0], {"a", "b"})


class NamesTests(unittest.TestCase):
    def test_the_longest_name_wins_and_marks_end_a_name(self):
        entries = [
            entry("chicken"), entry("stock"),
            entry("chicken-stock", aliases=["chicken broth"]),
            entry("olive-oil", aliases=["olive oils"]),
        ]
        names = Names(entries, Tree(entries))
        self.assertEqual(names.find("2 cups Chicken Broths, warm"), ["chicken-stock"])
        self.assertEqual(names.find("chicken, stock"), ["chicken", "stock"])
        self.assertEqual(names.find("a little olive oil and chicken"), ["olive-oil", "chicken"])

    # How the app's reader read two words of one name with each mark
    # between them, on 2026-12-24. Version 2 of the program reads "&" as the
    # word "and" (2026-12-26).
    ENDS = ",;/()[]+"
    READ_AS_A_SPACE = ".:\u2013\u2014\u2019\"%*!#\u2022\u00ae\u2122_?=|~@$^{}<>\\`\u201c\u201d\u00b7\u2026\u00b0"

    def marks(self):
        entries = [entry("soy"), entry("sauce"), entry("soy-sauce")]
        return Names(entries, Tree(entries))

    def test_a_name_ends_only_at_the_marks_where_the_app_ends_one(self):
        names = self.marks()
        for mark in self.ENDS:
            for line in (f"soy{mark}sauce", f"soy {mark} sauce", f"soy{mark} sauce"):
                with self.subTest(line):
                    self.assertEqual(names.find(line), ["soy", "sauce"])

    def test_a_name_that_holds_and_is_found_with_an_ampersand(self):
        entries = [entry("half-and-half", aliases=["half and half"]), entry("salt"),
                   entry("pepper")]
        names = Names(entries, Tree(entries))
        for line in ("half & half", "half&half", "half and half"):
            self.assertEqual(names.find(line), ["half-and-half"], line)
        self.assertEqual(names.find("salt & pepper"), ["salt", "pepper"])

    def test_any_other_mark_is_read_as_a_space(self):
        names = self.marks()
        self.assertEqual(len(self.READ_AS_A_SPACE), 32)
        for mark in self.READ_AS_A_SPACE:
            for line in (f"soy{mark}sauce", f"soy {mark} sauce", f"soy{mark} sauce"):
                with self.subTest(line):
                    self.assertEqual(names.find(line), ["soy-sauce"])

    def test_a_hyphen_alone_ends_a_name_and_an_apostrophe_alone_is_nothing(self):
        names = self.marks()
        self.assertEqual(names.find("soy - sauce"), ["soy", "sauce"])
        self.assertEqual(names.find("soy ' sauce"), ["soy-sauce"])
        self.assertEqual(names.find("soy-sauce"), [])

    def test_a_name_with_a_percent_sign_is_found_in_a_line(self):
        entries = [entry("milk"), entry("skim-milk", aliases=["2% milk"])]
        names = Names(entries, Tree(entries))
        self.assertEqual(names.find("2% milk, warmed"), ["skim-milk"])

    def test_groups_are_never_found(self):
        entries = [entry("dairy", kind="category"), entry("milk", "dairy")]
        self.assertEqual(Names(entries, Tree(entries)).find("dairy milk"), ["milk"])


class LinkTests(unittest.TestCase):
    """One copy of the catalogue can't be pointed at another's files."""

    def test_a_path_that_leaves_the_folder_is_outside(self):
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "catalogue"))
            self.assertFalse(catalogue.outside(root, "catalogue/allergens.json"))
            self.assertTrue(catalogue.outside(root, "catalogue/../../allergens.json"))
            self.assertTrue(catalogue.outside(root, "/etc/hostname"))

    def test_a_link_anywhere_on_the_way_is_outside(self):
        with tempfile.TemporaryDirectory() as folder:
            root, other = os.path.join(folder, "one"), os.path.join(folder, "two")
            os.makedirs(os.path.join(other, "ingredients"))
            os.makedirs(root)
            os.symlink(other, os.path.join(root, "catalogue"))
            self.assertTrue(catalogue.outside(root, "catalogue/ingredients/index.json"))
            self.assertTrue(catalogue.outside(root, "catalogue"))

    def test_folded_words_are_read_as_words(self):
        entries = [entry("corn", aliases=["farmer's corn"])]
        names = Names(entries, Tree(entries))
        folded = words("farmer's corn")
        self.assertEqual(folded, ["farmer'", "corn"])
        self.assertNotEqual(words(" ".join(folded)), folded)  # a second fold changes it
        self.assertEqual([i for _, _, i in names.read_words(folded)], ["corn"])
        self.assertEqual([length for _, length, _ in names.read_words(folded)], [2])

    def test_spans_say_where_each_name_is(self):
        tree = catalogue.Tree(catalogue.Catalogue(helpers.FIXTURE).entries)
        names = catalogue.Names(catalogue.Catalogue(helpers.FIXTURE).entries, tree)
        self.assertEqual(names.find("2 cups plain flour, with soy sauce"), ["flour", "soy-sauce"])
        self.assertEqual([(length, entry) for _, length, entry
                          in names.spans("2 cups plain flour, with soy sauce")],
                         [(2, "flour"), (2, "soy-sauce")])


if __name__ == "__main__":
    unittest.main()
