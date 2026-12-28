"""tools/report.py: the change report lists every loosening, and the
`shrank` check holds until the maintainer approves that very list."""

import json
import os
import subprocess
import sys
import tempfile
import unittest

import helpers
import report

STAPLES = "catalogue/ingredients/pantry/staples.json"
DAIRY = "catalogue/ingredients/dairy/dairy.json"
ALLERGENS = "catalogue/allergens.json"
SWAPS = "catalogue/substitutions.json"
NEW = {"id": "egg-flour", "kind": "ingredient", "name": "egg flour", "parentId": "flour",
       "basis": "whole", "since": 3}


def changed(*edits, before=()):
    """The report for the fixture with these edits made to it. `before`
    holds edits made to both sides first."""
    with tempfile.TemporaryDirectory() as folder:
        base = helpers.copy_fixture(os.path.join(folder, "base"))
        root = helpers.copy_fixture(os.path.join(folder, "head"))
        for edit in before:
            helpers.apply(base, edit)
            helpers.apply(root, edit)
        for edit in edits:
            helpers.apply(root, edit)
        return report.compare(report.Built(base), report.Built(root))


def staple(identifier, key, **edit):
    return {"file": STAPLES, "at": ["entries", {"id": identifier}, key], **edit}


def gone(identifier):
    """The entry is taken out of the catalogue, which the checker refuses."""
    return {"file": STAPLES, "at": ["entries", {"id": identifier}], "delete": True}


def only(found, what):
    """The one loosening of this kind."""
    items = [item for item in found["loosenings"] if item["what"] == what]
    assert len(items) == 1, found["loosenings"]
    return items[0]


class ReportTests(unittest.TestCase):
    def test_no_change_is_no_loosening(self):
        found = changed()
        self.assertEqual({key for key, items in found.items() if items}, set())
        self.assertIsNone(report.fingerprint(found["loosenings"]))
        self.assertIn("No loosening", report.markdown(found))

    def test_this_repository_against_itself(self):
        built = report.Built(helpers.REPOSITORY)
        self.assertEqual(report.compare(built, built)["loosenings"], [])

    def test_a_dropped_content_is_a_loosening(self):
        found = changed(staple("mayonnaise", "contains", delete=True))
        self.assertEqual(found["loosenings"], [{
            "what": "entry", "entry": "mayonnaise",
            "allergens": {"egg": ["contains", None]},
            "contents": {"egg": ["contains", None], "eggs": ["contains", None]},
            "shown": ["eggs"]}])

    def test_contains_made_into_may_is_a_loosening(self):
        found = changed(staple("mayonnaise", "contains", delete=True),
                        staple("mayonnaise", "mayContain", set=["soy-sauce", "egg"]))
        self.assertEqual(only(found, "entry")["allergens"], {"egg": ["contains", "may"]})

    def test_an_entry_marked_unknown_stays_and_is_listed(self):
        """It keeps its names and warnings, so nothing is lost; the app
        stops checking its lines, so the reviewer is told."""
        found = changed(staple("mayonnaise", "basis", set="unknown"))
        self.assertEqual(found["nowUnknown"], ["mayonnaise"])
        self.assertEqual(found["loosenings"] + found["leftOut"] + found["noLongerRead"], [])
        self.assertIn("now `unknown`", report.markdown(found))
        less = changed(staple("mayonnaise", "basis", set="unknown"),
                       staple("mayonnaise", "mayContain", delete=True))
        self.assertEqual(only(less, "entry")["allergens"], {"soy": ["may", None],
                                                            "wheat": ["may", None]})

    def test_a_swap_that_names_an_unknown_entry_is_listed_as_removed(self):
        """The build ships no swap for a food whose contents aren't
        established, so the report shows the swap going."""
        found = changed(staple("almond-butter", "basis", set="unknown"))
        self.assertEqual(found["swapsRemoved"], [{"need": "butter", "use": "almond-butter"}])

    def test_an_entry_left_out_is_one_loosening_with_what_it_held(self):
        found = changed(gone("mayonnaise"))
        self.assertEqual(found["leftOut"], ["mayonnaise"])
        self.assertEqual(found["noLongerRead"], [{"name": "mayonnaise", "was": ["mayonnaise"]}])
        self.assertEqual(len(found["loosenings"]), 1)
        item = only(found, "left out")
        self.assertEqual(item["allergens"], {"egg": ["contains", None], "soy": ["may", None],
                                             "wheat": ["may", None]})
        self.assertEqual(item["contents"]["soy-sauce"], ["may", None])

    def test_an_entry_left_out_is_not_counted_against_its_parent(self):
        """Plain flour may no longer be the wheat flour that left, and
        nothing can filter on an entry that isn't there."""
        found = changed(gone("wheat-flour"))
        self.assertEqual({item["what"] for item in found["loosenings"]}, {"left out", "name"})

    def test_an_unknown_entry_that_gets_a_basis_is_compared_with_what_it_said(self):
        egg = [staple("mystery-paste", "contains", set=["egg"])]
        found = changed(staple("mystery-paste", "basis", set="whole"),
                        staple("mystery-paste", "contains", delete=True), before=egg)
        self.assertEqual(found["added"] + found["nowUnknown"], [])
        self.assertEqual(only(found, "entry")["allergens"], {"egg": ["contains", None]})
        self.assertEqual(found["nowEstablished"],
                         [{"entry": "mystery-paste", "basis": "whole", "allergens": {}}])
        self.assertIn("`mystery-paste`: now `whole`, and it **warns of nothing**",
                      report.markdown(found))
        same = changed(staple("mystery-paste", "basis", set="defined"), before=egg)
        self.assertEqual(same["loosenings"], [])
        self.assertEqual(same["nowEstablished"], [{"entry": "mystery-paste", "basis": "defined",
                                                   "allergens": {"egg": "contains"}}])
        self.assertIn("holds egg (contains)", report.markdown(same))

    def test_a_new_name_is_read_as_the_last_build_read_it(self):
        """"egg flour" read as egg and flour. The new entry holds no egg, and
        it isn't plain flour, which may be wheat."""
        found = changed({"file": STAPLES, "at": ["entries"], "append": NEW})
        self.assertEqual(found["added"], ["egg-flour"])
        self.assertEqual(found["readsDifferently"],
                         [{"name": "egg flour", "was": ["egg", "flour"], "now": ["egg-flour"]}])
        self.assertEqual(only(found, "name")["allergens"],
                         {"egg": ["contains", None], "wheat": ["may", None]})

    def test_a_new_name_that_read_as_nothing_is_no_loosening(self):
        new = dict(NEW, id="rye", name="rye", parentId="pantry")
        found = changed({"file": STAPLES, "at": ["entries"], "append": new})
        self.assertEqual(found["added"], ["rye"])
        self.assertEqual(found["loosenings"], [])
        self.assertEqual(found["readsDifferently"], [])

    def test_a_new_alias_is_read_the_same_way(self):
        found = changed(staple("oat", "aliases", set=["milk oat"]))
        self.assertEqual(found["aliasesAdded"], [{"entry": "oat", "names": ["milk oat"]}])
        self.assertEqual(only(found, "name")["allergens"], {"milk": ["contains", None]})

    def test_a_new_name_that_takes_words_from_a_longer_line_is_a_loosening(self):
        """With "sweet soy" a name for oat, "sweet soy sauce" stops reading
        as soy sauce."""
        found = changed(staple("oat", "aliases", set=["sweet soy"]))
        item = only(found, "line")
        self.assertEqual((item["name"], item["was"], item["now"]),
                         ("sweet soy sauce", ["soy-sauce"], ["oat"]))
        self.assertEqual(item["allergens"],
                         {"soy": ["contains", None], "wheat": ["contains", None]})

    def test_lines_are_joined_with_names_on_either_side(self):
        names = {("a", "b"), ("b", "c"), ("c", "d"), ("b",), ("x", "b", "c"), ("b", "c", "y", "z")}
        self.assertEqual(report.joined_lines({("b", "c")}, names),
                         {("a", "b", "c"), ("b", "c", "d"), ("b", "c", "y", "z"),
                          ("x", "b", "c")} - names | {("a", "b", "c"), ("b", "c", "d")})
        self.assertEqual(report.joined_lines({("b",)}, names), set())
        two = report.joined_lines({("p", "b", "c")}, names)  # an overlap of two words
        self.assertIn(("p", "b", "c", "y", "z"), two)
        self.assertIn(("p", "b", "c", "d"), two)

    def test_a_removed_alias_changes_the_lines_beside_it(self):
        """"plain flour" reads as flour with or without the alias. But with
        it gone, "plain flour cake" is cut after "plain", and reads as the
        entry named "flour cake"."""
        before = [staple("oat", "aliases", set=["flour cake"])]
        found = changed(staple("flour", "aliases", delete=True), before=before)
        self.assertEqual(found["noLongerRead"], [])
        line = only(found, "line")
        self.assertEqual((line["name"], line["was"], line["now"]),
                         ("plain flour cake", ["flour"], ["oat"]))
        self.assertEqual(line["allergens"], {"wheat": ["may", None]})
        self.assertEqual(len(found["loosenings"]), 1)

    def test_an_overlap_is_followed_from_name_to_name(self):
        """"extra sweet" alone changes nothing that matters, and neither
        does "extra sweet soy". The loss is two names on."""
        before = [staple("oat", "aliases", set=["sweet soy"])]
        found = changed(staple("almond", "aliases", set=["extra sweet"]), before=before)
        lines = {item["name"]: item for item in found["loosenings"] if item["what"] == "line"}
        self.assertIn("extra sweet soy sauce", lines)
        self.assertEqual(lines["extra sweet soy sauce"]["now"], ["almond", "soy-sauce"])
        self.assertEqual(lines["extra sweet soy sauce"]["was"], ["oat"])

    def test_a_name_with_a_possessive_is_followed_too(self):
        """Folded, "farmer's" is "farmer'", and folded again it is "farmer".
        A line built from folded words is read as words, or the new name
        would never be found in it."""
        found = changed(staple("oat", "aliases", set=["farmer's soy"]))
        item = only(found, "line")
        self.assertEqual((item["was"], item["now"]), (["soy-sauce"], ["oat"]))
        self.assertEqual(item["allergens"],
                         {"soy": ["contains", None], "wheat": ["contains", None]})

    def test_every_new_name_is_tried(self):
        found = changed(staple("oat", "aliases", set=["rolled oat", "sweet soy"]),
                        staple("almond", "aliases", set=["raw wheat"]))
        self.assertEqual({item["name"] for item in found["loosenings"] if item["what"] == "line"},
                         {"sweet soy sauce", "raw wheat flour"})

    def test_lines_made_up_from_two_names_are_listed_apart(self):
        """They count as any other loosening does, under the same label,
        and a reader sees which lines nobody wrote."""
        edits = (staple("oat", "aliases", set=["rolled oat", "sweet soy"]),
                 staple("almond", "aliases", set=["raw wheat"]))
        found = changed(*edits)
        self.assertEqual(found["madeUp"], ["raw wheat flour", "sweet soy sauce"])
        text = report.markdown(found)
        mark = report.fingerprint(found["loosenings"])
        self.assertIn("**3 loosenings need the maintainer's approval.**", text)
        self.assertIn(f"    {report.APPROVAL}{mark}\n", text)
        self.assertIn("Of them, 2 are on lines that this report made up", text)
        self.assertIn("## Allergen warnings lost on lines made up from two names (2)", text)
        self.assertNotIn("## Allergen warnings lost (", text)
        self.assertIn("## Other contents lost, or a reading narrowed (1)", text)
        # A line a cook wrote is no made-up line, though two names meet in
        # it. The list, its count, and its label are the same either way.
        wrote = {"file": "tests/lines/cooks/a.tsv",
                 "text": "line\tholds\tmay hold\talso\treads\tnot\n"
                         "sweet soy sauce\tsoy, wheat\t\t\tsoy-sauce\t\n"}
        tested = changed(*edits, before=[wrote])
        self.assertEqual(tested["madeUp"], ["raw wheat flour"])
        self.assertEqual(tested["loosenings"], found["loosenings"])
        text = report.markdown(tested)
        self.assertIn(f"    {report.APPROVAL}{mark}\n", text)
        self.assertIn("Of them, 1 is on a line that this report made up", text)
        self.assertIn("## Allergen warnings lost (1)", text)
        self.assertIn("## Allergen warnings lost on lines made up from two names (1)", text)
        # A made-up line that now reads as nothing is listed apart too.
        names = staple("almond", "aliases", set=["zig zag", "zag zog"])
        gone = changed(staple("almond", "aliases", set=[]), before=[names])
        self.assertIn("zig zag zog", gone["madeUp"])
        item = [i for i in gone["loosenings"] if i.get("name") == "zig zag zog"][0]
        self.assertEqual(item["what"], "name gone")
        text = report.markdown(gone)
        count = sum(i.get("name") in gone["madeUp"] for i in gone["loosenings"])
        self.assertIn(f"Of them, {count} ", text)
        apart = text.split("on lines made up from two names")[1].split("##")[0]
        self.assertIn("“zig zag zog”", apart)
        # With no such line, the report says nothing about them.
        plain = report.markdown(changed(staple("oat", "aliases", set=["rolled oat"])))
        self.assertNotIn("made up", plain)

    def test_a_name_with_a_mark_is_read_without_it_too(self):
        """A comma stops the new name from matching as written, and a cook
        writes it without."""
        found = changed(staple("oat", "aliases", set=["soy, sauce cake"]))
        self.assertTrue(any(item["name"] == "soy sauce cake" and item["now"] == ["oat"]
                            for item in found["loosenings"]))

    def test_a_removed_alias_that_reads_as_less_is_a_loosening(self):
        """Without the alias, "wholemeal flour" reads as plain flour, which
        only may hold wheat."""
        found = changed(staple("wheat-flour", "aliases",
                               set=["all-purpose flour", "all purpose flour"]),
                        staple("wheat-flour", "aliasesSince", delete=True))
        self.assertEqual(found["aliasesRemoved"],
                         [{"entry": "wheat-flour", "names": ["wholemeal flour"]}])
        item = only(found, "name")
        self.assertEqual((item["name"], item["was"], item["now"]),
                         ("wholemeal flour", ["wheat-flour"], ["flour"]))
        self.assertEqual(item["allergens"], {"wheat": ["contains", "may"]})

    def test_a_name_that_now_reads_as_nothing_is_a_loosening(self):
        """A line such as "egg and butter" would read as butter alone."""
        found = changed({"file": DAIRY, "at": ["entries", {"id": "egg"}, "name"], "set": "ovum"})
        self.assertEqual(found["noLongerRead"], [{"name": "egg", "was": ["egg"]}])
        self.assertEqual(only(found, "name gone")["allergens"], {"egg": ["contains", None]})

    def test_a_moved_entry_loosens_itself_and_its_old_parent(self):
        found = changed(staple("wheat-flour", "parentId", set="pantry"))
        self.assertEqual(found["moved"],
                         [{"entry": "wheat-flour", "from": ["flour"], "to": ["pantry"]}])
        by_entry = {item["entry"]: item for item in found["loosenings"]}
        self.assertEqual(by_entry["wheat-flour"]["contents"], {"flour": ["contains", None]})
        self.assertEqual(by_entry["flour"]["contents"], {"wheat-flour": ["may", None]})

    def test_a_class_that_loses_an_entry_is_a_loosening(self):
        found = changed({"file": ALLERGENS, "at": ["classes", {"id": "egg"}, "nodes"], "set": []})
        self.assertEqual({item["entry"] for item in found["loosenings"]}, {"egg", "mayonnaise"})

    def test_a_class_shown_under_another_name_is_a_loosening(self):
        found = changed({"file": ALLERGENS, "at": ["classes", {"id": "egg"}, "name"],
                         "set": "Milk"})
        self.assertEqual(found["loosenings"],
                         [{"what": "class", "class": "egg", "from": "Egg", "to": "Milk"}])
        self.assertIn("“Egg” and is now “Milk”", report.markdown(found))

    def test_growth_is_listed_and_is_no_loosening(self):
        found = changed(staple("oat", "contains", set=["milk"]))
        self.assertEqual(found["loosenings"], [])
        self.assertEqual(found["grew"],
                         [{"entry": "oat", "allergens": {"milk": ["contains", None]}}])

    def test_a_retired_entry_is_compared_with_what_replaces_it(self):
        found = changed(staple("soy-sauce", "status", set="retired"),
                        staple("soy-sauce", "replacedBy", set="oat"))
        self.assertEqual(found["retired"], ["soy-sauce"])
        item = only(found, "retired")
        self.assertEqual(item["now"], ["oat"])
        self.assertEqual(item["allergens"],
                         {"soy": ["contains", None], "wheat": ["contains", None]})
        like = changed(staple("wheat-flour", "status", set="retired"),
                       staple("wheat-flour", "replacedBy", set="soy-sauce"))
        self.assertNotIn("allergens", only(like, "retired"))

    def test_a_retired_entry_given_another_replacement_is_compared_again(self):
        retired = [staple("soy-sauce", "status", set="retired"),
                   staple("soy-sauce", "replacedBy", set="wheat-flour")]
        found = changed(staple("soy-sauce", "replacedBy", set="oat"), before=retired)
        self.assertEqual(found["retired"], [])
        self.assertEqual(only(found, "retired")["allergens"], {"wheat": ["contains", None]})

    def test_an_entry_brought_back_from_retirement_is_compared(self):
        retired = [staple("oat", "status", set="retired"),
                   staple("oat", "replacedBy", set="soy-sauce")]
        found = changed(staple("oat", "status", delete=True),
                        staple("oat", "replacedBy", delete=True), before=retired)
        self.assertEqual(only(found, "back in use")["allergens"],
                         {"soy": ["contains", None], "wheat": ["contains", None]})
        self.assertIn("is no longer retired", report.markdown(found))

    def test_an_unknown_entry_that_loses_a_warning_is_a_loosening(self):
        egg = [staple("mystery-paste", "contains", set=["egg"])]
        found = changed(staple("mystery-paste", "contains", delete=True), before=egg)
        item = only(found, "entry")
        self.assertEqual(item["allergens"], {"egg": ["contains", None]})
        self.assertIn("`mystery-paste` no longer holds", report.markdown(found))

    def test_a_swap_listed_twice_is_not_compared(self):
        twice = {"file": SWAPS, "at": ["substitutions"], "append": {
            "need": "butter", "use": "almond-butter", "note": "Use the same amount."}}
        with tempfile.TemporaryDirectory() as folder:
            root = helpers.copy_fixture(folder)
            helpers.apply(root, twice)
            with self.assertRaisesRegex(ValueError, "listed twice"):
                report.Built(root)

    def test_a_swap_that_changes_what_goes_with_it_is_compared(self):
        found = changed({"file": SWAPS, "at": ["substitutions", {"need": "butter"}, "with"],
                         "set": ["oat"]})
        self.assertEqual(only(found, "swap")["allergens"], {"milk": ["contains", "may"]})
        gone = changed({"file": SWAPS, "at": ["substitutions", {"need": "butter"}],
                        "delete": True})
        self.assertEqual(gone["swapsRemoved"], [{"need": "butter", "use": "almond-butter"}])

    def test_a_class_that_goes_away_is_a_loosening(self):
        found = changed({"file": ALLERGENS, "at": ["classes", {"id": "fish"}], "delete": True})
        self.assertEqual(found["loosenings"],
                         [{"what": "class", "class": "fish", "from": "Fish", "to": None}])
        self.assertIn("## Allergen warnings lost (1)", report.markdown(found))

    def test_a_name_cannot_hide_the_rest_of_the_report(self):
        found = changed(staple("oat", "aliases", set=["<!-- milk `oat` [x](y)"]),
                        staple("mayonnaise", "contains", delete=True))
        text = report.markdown(found)
        self.assertNotIn("<!--", text)
        self.assertNotIn("](", text)
        self.assertIn("&lt;!-- milk 'oat' &#91;x&#93;(y)", text)

    def test_a_swap_that_lists_less_to_use_is_a_loosening(self):
        found = changed({"file": SWAPS, "at": ["substitutions", {"need": "butter"}, "with"],
                         "delete": True})
        self.assertEqual(found["swaps"],
                         [{"need": "butter", "use": "almond-butter", "with": []}])
        self.assertEqual(only(found, "swap")["allergens"], {"milk": ["contains", "may"]})

    def test_a_weight_that_moves_by_more_than_a_tenth_is_listed(self):
        flour = ["entries", {"id": "flour"}, "weights", {"unit": "cup", "grams": "125"}, "grams"]
        found = changed({"file": STAPLES, "at": flour, "set": "140"})
        self.assertEqual(found["weights"], [{"entry": "flour", "unit": "cup", "form": None,
                                             "from": "125", "to": "140"}])
        self.assertEqual(changed({"file": STAPLES, "at": flour, "set": "130"})["weights"], [])
        zero = [{"file": STAPLES, "at": flour, "set": "0"}]
        self.assertEqual(changed(staple("oat", "aisle", set="Baking"), before=zero)["weights"], [])

    def test_a_catalogue_that_cannot_be_built_is_not_compared(self):
        with tempfile.TemporaryDirectory() as folder:
            root = helpers.copy_fixture(folder)
            helpers.apply(root, staple("mayonnaise", "mayContain", set=["no-such-entry"]))
            with self.assertRaises(ValueError):
                report.Built(root)

    def test_a_link_to_another_copy_is_not_compared(self):
        """A pull request can't point its files at main's."""
        with tempfile.TemporaryDirectory() as folder:
            root = helpers.copy_fixture(folder)
            path = os.path.join(root, ALLERGENS)
            os.remove(path)
            os.symlink(os.path.join(helpers.FIXTURE, ALLERGENS), path)
            with self.assertRaises(ValueError):
                report.Built(root)
            os.remove(path)
            with self.assertRaises(ValueError):  # and a missing table isn't an empty one
                report.Built(root)

    def test_the_fingerprint_covers_what_the_words_leave_out(self):
        """Two losses that print alike up to a shared parent are two lists."""
        gone = staple("almond-butter", "contains", delete=True)
        one = changed(gone, staple("almond-butter", "mayContain", set=["almond"]))
        two = changed(gone, staple("almond-butter", "mayContain", set=["almond-meal"]))
        self.assertNotEqual(report.fingerprint(one["loosenings"]),
                            report.fingerprint(two["loosenings"]))
        self.assertEqual(only(one, "entry")["shown"], ["nut"])
        self.assertEqual(only(two, "entry")["shown"], ["almond", "nut"])

    def test_only_a_loss_a_group_already_tells_is_left_unprinted(self):
        tree = report.Built(helpers.FIXTURE).tree
        gone, weaker = ["contains", None], ["contains", "may"]
        self.assertEqual(report.worth_showing({"egg": gone, "eggs": gone}, tree), ["eggs"])
        self.assertEqual(report.worth_showing({"egg": gone, "eggs": ["may", None]}, tree),
                         ["egg", "eggs"])
        self.assertEqual(report.worth_showing({"egg": gone, "eggs": weaker}, tree),
                         ["egg", "eggs"])
        one = [{"what": "entry", "entry": "x", "contents": {"egg": gone, "eggs": gone},
                "shown": ["eggs"]}]
        two = [{"what": "entry", "entry": "x", "contents": {"milk": gone, "eggs": gone},
                "shown": ["eggs"]}]
        self.assertNotEqual(report.fingerprint(one), report.fingerprint(two))

    def test_the_approval_names_the_list(self):
        one = changed(staple("mayonnaise", "contains", delete=True))["loosenings"]
        two = changed(staple("mayonnaise", "mayContain", delete=True))["loosenings"]
        mark = report.fingerprint(one)
        self.assertRegex(mark, r"^[0-9a-f]{30}$")
        self.assertNotEqual(mark, report.fingerprint(two))
        label = "loosening approved " + mark
        self.assertLessEqual(len(label), 50)  # GitHub's limit for a label
        self.assertTrue(report.approved(json.dumps(["bug", label]), mark))
        self.assertTrue(report.approved(json.dumps([" Loosening  Approved " + mark]), mark))
        self.assertFalse(report.approved(json.dumps([label]), report.fingerprint(two)))
        self.assertFalse(report.approved(json.dumps(["loosening approved"]), mark))
        self.assertFalse(report.approved(json.dumps(["not " + label]), mark))
        self.assertFalse(report.approved(json.dumps([label[:-1]]), mark))
        self.assertFalse(report.approved(json.dumps(label), mark))
        self.assertFalse(report.approved(json.dumps({label: True}), mark))
        self.assertFalse(report.approved(json.dumps([7, None]), mark))
        self.assertFalse(report.approved(label, mark))
        self.assertFalse(report.approved("", mark))
        self.assertFalse(report.approved(None, mark))

    def test_the_check_holds_until_the_label_is_there(self):
        """The command the `shrank` workflow runs."""
        with tempfile.TemporaryDirectory() as folder:
            root = helpers.copy_fixture(folder)
            helpers.apply(root, staple("mayonnaise", "contains", delete=True))
            mark = report.fingerprint(
                report.compare(report.Built(helpers.FIXTURE), report.Built(root))["loosenings"])

            def run(labels, copy=root):
                command = [sys.executable, "-I", report.__file__, "--base", helpers.FIXTURE,
                           "--root", copy, "--approval"]
                return subprocess.run(command, capture_output=True, text=True, check=False,
                                      env={"PULL_REQUEST_LABELS": json.dumps(labels)})

            self.assertEqual(run([]).returncode, 1)
            self.assertIn("shrank: 1 loosenings wait", run([]).stderr)
            self.assertEqual(run(["loosening approved " + "0" * 30]).returncode, 1)
            self.assertEqual(run(["loosening approved " + mark]).returncode, 0)
            self.assertEqual(run([], helpers.FIXTURE).returncode, 0)
            helpers.apply(root, staple("mayonnaise", "mayContain", delete=True))
            self.assertEqual(run(["loosening approved " + mark]).returncode, 1)

TABLE_HEAD = ("entry\tparent now\tnew parent\tsecond parents\twhat it stops holding\t"
              "each warning the old parent loses\tthe new contains\t"
              "allergen classes that list it\tthe test lines that name it\twhy it fails\n")


def table(*rows):
    """An edit that writes the Phase 1 table. A row is (entry, parent now,
    new parent, warnings lost, contains, classes)."""
    text = TABLE_HEAD + "".join(
        f"{entry}\t{was}\t{now}\t\tnothing\t{warnings}\t{contains}\t{classes}\tnone\twhy\n"
        for entry, was, now, warnings, contains, classes in rows)
    return {"file": "docs/phase-1/moves.tsv", "text": text}


class TableTests(unittest.TestCase):
    """What the approved Phase 1 table's moves alone lose goes to the
    reviewer's list and needs no label (docs/ROADMAP.md, "Phase 1")."""
    ROW = ("wheat-flour", "flour", "pantry", "none", "none", "none")
    MOVE = staple("wheat-flour", "parentId", set="pantry")

    def test_a_move_needs_the_label_while_main_has_no_table(self):
        found = changed(self.MOVE)
        self.assertTrue(found["loosenings"])
        self.assertEqual(found["byTable"], [])

    def test_a_move_the_table_holds_goes_to_the_reviewer(self):
        found = changed(self.MOVE, before=[table(self.ROW)])
        self.assertEqual(found["loosenings"], [])
        whats = {(item["what"], item.get("entry") or item.get("name"))
                 for item in found["byTable"]}
        self.assertIn(("entry", "wheat-flour"), whats)
        self.assertIn(("entry", "flour"), whats)
        text = report.markdown(found)
        self.assertIn("No loosening needs the maintainer's approval", text)
        self.assertIn("follow the approved Phase 1 table", text)
        self.assertFalse(report.fingerprint(found["loosenings"]))

    def test_a_pull_request_cannot_bring_its_own_table(self):
        found = changed(self.MOVE, table(self.ROW))
        self.assertTrue(found["loosenings"])
        self.assertEqual(found["byTable"], [])

    def test_the_table_itself_needs_the_approval(self):
        """Adding it, changing it, and removing it each wait for the
        maintainer, and the label covers the table's every byte."""
        other = ("soy-sauce", "sauce", "pantry", "none", "none", "none")
        new = changed(table(self.ROW))
        self.assertEqual([item["what"] for item in new["loosenings"]], ["table"])
        self.assertEqual(new["loosenings"][0]["rows"], 1)
        self.assertIn("Approving this pull request approves the table", report.markdown(new))
        more = changed(table(self.ROW, other), before=[table(self.ROW)])
        self.assertEqual([item["what"] for item in more["loosenings"]], ["table"])
        self.assertNotEqual(report.fingerprint(new["loosenings"]),
                            report.fingerprint(more["loosenings"]))
        gone = changed({"file": "docs/phase-1/moves.tsv", "remove": True},
                       before=[table(self.ROW)])
        self.assertEqual(gone["loosenings"], [{"what": "table", "sha256": None, "rows": 0}])
        self.assertEqual(changed(before=[table(self.ROW)])["loosenings"], [])
        # A changed table still excuses nothing by itself: main's rows count.
        both = changed(self.MOVE, table(other), before=[table(self.ROW)])
        self.assertEqual([item["what"] for item in both["loosenings"]], ["table"])

    def test_a_row_cannot_contain_an_entry_main_lacks(self):
        row = ("wheat-flour", "flour", "pantry", "none", "new-thing", "none")
        with self.assertRaises(ValueError):
            changed(self.MOVE, before=[table(row)])

    def test_a_move_to_another_parent_is_not_the_tables(self):
        found = changed(staple("wheat-flour", "parentId", set="sauce"), before=[table(self.ROW)])
        self.assertTrue(found["loosenings"])
        self.assertEqual(found["byTable"], [])

    def test_a_row_for_another_starting_place_is_not_this_move(self):
        row = ("wheat-flour", "sauce", "pantry", "none", "none", "none")
        found = changed(self.MOVE, before=[table(row)])
        self.assertTrue(found["loosenings"])
        self.assertEqual(found["byTable"], [])

    def test_a_reading_as_other_entries_is_never_the_tables(self):
        """A move changes no name, so a reading that changed has another
        cause, even where all it lost is what the move loses."""
        with tempfile.TemporaryDirectory() as folder:
            base = helpers.copy_fixture(os.path.join(folder, "base"))
            root = helpers.copy_fixture(os.path.join(folder, "head"))
            helpers.apply(base, table(self.ROW))
            helpers.apply(root, self.MOVE)
            old, new = report.Built(base), report.Built(root)
            rows = report.moves.carried_out(report.moves.read(base), old, new)
            expect = report.Expected(rows, old, new)
            lost = {"contents": {"flour": ["contains", None]}}
            same = {"what": "name", "name": "wholemeal flour", "was": ["wheat-flour"],
                    "now": ["wheat-flour"], **lost}
            other = {**same, "now": ["oat"]}
            self.assertTrue(report.follows_table(same, old, new, expect))
            self.assertFalse(report.follows_table(other, old, new, expect))
            self.assertFalse(report.follows_table({"what": "retired", "entry": "wheat-flour",
                                                   "now": [], **lost}, old, new, expect))

    def test_a_move_without_the_contains_the_row_gives_is_not_the_tables(self):
        row = ("wheat-flour", "flour", "pantry", "none", "flour", "none")
        found = changed(self.MOVE, before=[table(row)])
        self.assertTrue(found["loosenings"])
        self.assertEqual(found["byTable"], [])
        kept = changed(self.MOVE, staple("wheat-flour", "contains", set=["flour"]),
                       before=[table(row)])
        self.assertEqual(kept["loosenings"], [])

    def test_another_loss_in_the_same_change_still_needs_the_label(self):
        found = changed(self.MOVE, staple("mayonnaise", "contains", delete=True),
                        before=[table(self.ROW)])
        self.assertEqual([item.get("entry") for item in found["loosenings"]], ["mayonnaise"])
        self.assertTrue(found["byTable"])

    def test_a_further_loss_by_the_moved_entry_still_needs_the_label(self):
        """The move is the table's. Dropping the entry from the wheat class
        is not."""
        found = changed(self.MOVE, {"file": "catalogue/allergens.json",
                                    "at": ["classes", {"id": "wheat"}, "nodes"],
                                    "set": ["soy-sauce"]}, before=[table(self.ROW)])
        lost = [item for item in found["loosenings"] if item.get("entry") == "wheat-flour"]
        self.assertEqual(len(lost), 1)
        self.assertIn("wheat", lost[0]["allergens"])

    def test_another_entry_that_stops_naming_the_moved_one_still_needs_the_label(self):
        """Mayonnaise may contain wheat flour on both sides' base. Taking
        that away is no consequence of the move."""
        before = [table(self.ROW), staple("mayonnaise", "mayContain",
                                          set=["soy-sauce", "wheat-flour"])]
        found = changed(self.MOVE, staple("mayonnaise", "mayContain", set=["soy-sauce"]),
                        before=before)
        self.assertEqual([item.get("entry") for item in found["loosenings"]], ["mayonnaise"])

    NUTTY = [staple("almond-butter", "parentId", set="flour"),
             {"file": "catalogue/allergens.json", "at": ["classes", {"id": "tree-nuts"}, "nodes"],
              "append": "almond-butter"}]
    BACK = staple("almond-butter", "parentId", set="pantry")

    def test_a_warning_the_old_parent_loses_counts_only_when_the_row_states_it(self):
        stated = ("almond-butter", "flour", "pantry",
                  "flour: tree-nuts (may) becomes no warning", "almond", "none")
        found = changed(self.BACK, before=[table(stated)] + self.NUTTY)
        self.assertEqual(found["loosenings"], [])
        self.assertTrue(any("allergens" in item for item in found["byTable"]))
        self.assertIn("## Allergen warnings lost as the approved Phase 1 table states",
                      report.markdown(found))
        for cell in ("none", "flour: tree-nuts (contains) becomes may",
                     "flour: soy (may) becomes no warning",
                     "oat: tree-nuts (may) becomes no warning"):
            silent = ("almond-butter", "flour", "pantry", cell, "almond", "none")
            found = changed(self.BACK, before=[table(silent)] + self.NUTTY)
            self.assertTrue(found["loosenings"], cell)
            self.assertTrue(all("allergens" in item for item in found["loosenings"]), cell)

    def test_a_loss_from_a_higher_level_than_the_move_loses_is_not_the_tables(self):
        """The app's recorded reading can hold `contains` where the tools
        work out `may`. The move loses the `may`, and no more."""
        stated = ("almond-butter", "flour", "pantry",
                  "flour: tree-nuts (may) becomes no warning", "almond", "none")
        with tempfile.TemporaryDirectory() as folder:
            base = helpers.copy_fixture(os.path.join(folder, "base"))
            root = helpers.copy_fixture(os.path.join(folder, "head"))
            for edit in [table(stated)] + self.NUTTY:
                helpers.apply(base, edit)
            for edit in self.NUTTY + [self.BACK]:
                helpers.apply(root, edit)
            old, new = report.Built(base), report.Built(root)
            rows = report.moves.carried_out(report.moves.read(base), old, new)
            expect = report.Expected(rows, old, new)
            line = {"what": "app line", "name": "mystery flour", "was": ["flour"],
                    "now": ["flour"]}
            self.assertTrue(report.follows_table(
                {**line, "allergens": {"tree-nuts": ["may", None]}}, old, new, expect))
            self.assertFalse(report.follows_table(
                {**line, "allergens": {"tree-nuts": ["contains", None]}}, old, new, expect))
            self.assertTrue(report.follows_table(
                {**line, "contents": {"almond-butter": ["may", None]}}, old, new, expect))
            self.assertFalse(report.follows_table(
                {**line, "contents": {"almond-butter": ["contains", None]}}, old, new, expect))

    LINES = ("line\tholds\tmay hold\talso\treads\tnot\n")

    def lines(self, row):
        return {"file": "tests/lines/cooks/a.tsv", "text": self.LINES + row}

    def test_a_test_line_may_expect_less_of_what_the_move_makes_untrue(self):
        before = [table(self.ROW), self.lines("wholemeal flour\twheat\t\tflour\twheat-flour\t\n")]
        less = self.lines("wholemeal flour\twheat\t\t\twheat-flour\t\n")
        found = changed(self.MOVE, less, before=before)
        self.assertEqual(found["loosenings"], [])
        self.assertIn("test line", {item["what"] for item in found["byTable"]})
        # Without the move, the line still holds flour, so expecting less is a loosening.
        self.assertTrue(changed(less, before=before)["loosenings"])
        # A line that is taken out is never the table's doing.
        gone = changed(self.MOVE, self.lines(""), before=before)
        self.assertEqual({item["what"] for item in gone["loosenings"]}, {"test line"})
        # Nor may it stop expecting the allergen, or the entry it reads as.
        for row in ("wholemeal flour\t\t\t\twheat-flour\t\n",
                    "wholemeal flour\twheat\t\t\t\t\n"):
            found = changed(self.MOVE, self.lines(row), before=before)
            self.assertEqual({item["what"] for item in found["loosenings"]}, {"test line"}, row)

    def test_a_table_that_cannot_be_read_stops_the_report(self):
        bad = {"file": "docs/phase-1/moves.tsv", "text": "entry\tparent now\nwheat-flour\tflour\n"}
        with self.assertRaises(ValueError):
            changed(self.MOVE, before=[bad])
        twice = table(self.ROW, self.ROW)
        with self.assertRaises(ValueError):
            changed(self.MOVE, before=[twice])
        odd = table(("wheat-flour", "flour", "pantry", "flour loses something", "none", "none"))
        with self.assertRaises(ValueError):
            changed(self.MOVE, before=[odd])


class NarrowedTests(unittest.TestCase):
    """A reading that only became more exact goes to the reviewer's list
    and needs no label (docs/ROADMAP.md, rule 3)."""
    CHILD = {"file": STAPLES, "at": ["entries"], "append": dict(
        NEW, id="steel-cut-oat", name="steel-cut oat", parentId="oat")}
    JUMBO = {"file": STAPLES, "at": ["entries"], "append": dict(
        NEW, id="jumbo-oat", name="jumbo oat", parentId="oat")}

    def test_a_more_exact_name_under_the_same_parent_needs_no_label(self):
        """"jumbo oat" read as oat, which might have been steel-cut oat."""
        found = changed(self.JUMBO, before=[self.CHILD])
        self.assertEqual(found["loosenings"], [])
        self.assertIsNone(report.fingerprint(found["loosenings"]))
        self.assertEqual(found["narrowed"], [{
            "what": "name", "name": "jumbo oat", "was": ["oat"], "now": ["jumbo-oat"],
            "contents": {"steel-cut-oat": ["may", None]}, "shown": ["steel-cut-oat"]}])
        text = report.markdown(found)
        self.assertIn("No loosening needs the maintainer's approval. **1 reading became more "
                      "exact**, and it is listed below for the reviewer to read.", text)
        self.assertNotIn("no name holds less", text)
        self.assertIn("## Readings narrowed inside one parent, for the reviewer (1)", text)
        self.assertIn("- “jumbo oat” read as oat and now reads as jumbo-oat, which doesn't hold "
                      "contents: maybe steel-cut-oat.", text)

    def test_a_more_exact_name_that_loses_a_warning_needs_the_label(self):
        """Plain flour may be wheat flour, and rye flour gives no warning."""
        rye = {"file": STAPLES, "at": ["entries"], "append": dict(
            NEW, id="rye-flour", name="rye flour")}
        found = changed(rye)
        self.assertEqual(only(found, "name")["allergens"], {"wheat": ["may", None]})
        self.assertEqual(found["narrowed"], [])

    def test_a_name_that_loses_what_it_certainly_held_needs_the_label(self):
        """"egg flour" read as egg and flour, and the new entry isn't egg."""
        found = changed({"file": STAPLES, "at": ["entries"], "append": NEW})
        self.assertEqual(len(found["loosenings"]), 1)
        self.assertEqual(found["narrowed"], [])

    def test_a_lost_may_contain_needs_the_label(self):
        """Oat may contain porridge flakes, which don't sit under it, and
        the new entry doesn't say so again."""
        may = staple("oat", "mayContain", set=["porridge-flakes"])
        found = changed(self.JUMBO, before=[self.CHILD, may])
        item = only(found, "name")
        self.assertEqual(item["contents"], {"porridge-flakes": ["may", None],
                                            "steel-cut-oat": ["may", None]})
        self.assertEqual(found["narrowed"], [])

    def test_a_may_contain_that_sits_under_the_parent_needs_the_label_too(self):
        """Oat says outright that it may contain steel-cut oat. The new
        entry doesn't, so that is a warning lost and no mere narrowing."""
        may = staple("oat", "mayContain", set=["steel-cut-oat"])
        found = changed(self.JUMBO, before=[self.CHILD, may])
        self.assertEqual(only(found, "name")["contents"], {"steel-cut-oat": ["may", None]})
        self.assertEqual(found["narrowed"], [])

    def test_the_reviewers_list_prints_every_lost_item(self):
        """A loosening's long list is cut for reading, since the fingerprint
        covers it. Nothing covers the reviewer's list but the reading."""
        more = [{"file": STAPLES, "at": ["entries"], "append": dict(
            NEW, id=f"oat-{n}", name=f"{word} oat", parentId="oat")}
                for n, word in enumerate("red blue green black white grey pink gold tan".split())]
        found = changed(self.JUMBO, before=[self.CHILD, *more])
        self.assertEqual(len(found["narrowed"][0]["contents"]), 10)
        text = report.markdown(found)
        self.assertIn("maybe oat-8; maybe steel-cut-oat.", text)
        self.assertNotIn("more.", text)
        self.assertEqual(found["loosenings"], [])

    def test_several_narrowed_readings_are_counted(self):
        other = {"file": STAPLES, "at": ["entries"], "append": dict(
            NEW, id="giant-oat", name="giant oat", parentId="oat")}
        text = report.markdown(changed(self.JUMBO, other, before=[self.CHILD]))
        self.assertIn("**2 readings became more exact**, and they are listed below", text)

    def test_a_broader_reading_needs_the_label(self):
        """With "fine steel-cut oat" a name for oat, the line stops being
        steel-cut oat for certain."""
        found = changed(staple("oat", "aliases", set=["fine steel-cut oat"]),
                        before=[self.CHILD])
        item = only(found, "name")
        self.assertEqual((item["was"], item["now"]), (["steel-cut-oat"], ["oat"]))
        self.assertEqual(item["contents"]["steel-cut-oat"], ["contains", "may"])
        self.assertEqual(found["narrowed"], [])

    def test_only_a_reading_inside_what_it_was_is_narrowed(self):
        with tempfile.TemporaryDirectory() as folder:
            base = helpers.copy_fixture(os.path.join(folder, "base"))
            head = helpers.copy_fixture(os.path.join(folder, "head"))
            for edit in (self.CHILD, self.JUMBO):
                helpers.apply(base, edit)
                helpers.apply(head, edit)
            old, new = report.Built(base), report.Built(head)
        less = {"contents": {"steel-cut-oat": ["may", None]}, "shown": ["steel-cut-oat"]}
        self.assertTrue(report.narrowed(less, ["oat"], ["jumbo-oat"], old, new))
        self.assertFalse(report.narrowed(less, ["oat"], ["almond"], old, new))
        self.assertFalse(report.narrowed(less, ["oat"], ["jumbo-oat", "almond"], old, new))
        self.assertFalse(report.narrowed(less, ["oat"], [], old, new))
        self.assertFalse(report.narrowed(less, ["almond"], ["jumbo-oat"], old, new))
        self.assertFalse(report.narrowed(
            dict(less, allergens={"wheat": ["may", None]}), ["oat"], ["jumbo-oat"], old, new))
        for levels in (["contains", None], ["contains", "may"]):
            self.assertFalse(report.narrowed(
                {"contents": {"steel-cut-oat": levels}}, ["oat"], ["jumbo-oat"], old, new))


class FollowedTests(unittest.TestCase):
    """A test line's `reads` may follow a food to a newer entry that
    certainly contains it, and nothing else about the line may weaken."""

    HEAD = "line\tholds\tmay hold\talso\treads\tnot\n"
    JAR = {"id": "golden-strands", "kind": "ingredient", "name": "golden strands",
           "parentId": "pantry", "basis": "surveyed", "contains": ["egg"], "since": 3}

    def lines(self, row):
        return {"file": "tests/lines/cooks/a.tsv", "text": self.HEAD + row}

    def entry(self, **changes):
        return {"file": STAPLES, "at": ["entries"], "append": {**self.JAR, **changes}}

    def setUp(self):
        self.before = [self.lines("golden strands\tegg\t\t\tegg\t\n")]
        self.after = self.lines("golden strands\tegg\t\t\tgolden-strands\t\n")

    def test_reads_may_follow_a_food_to_a_newer_entry_that_contains_it(self):
        found = changed(self.entry(), self.after, before=self.before)
        self.assertEqual(found["loosenings"], [])
        self.assertEqual(found["followed"], [
            {"what": "test line", "name": "golden strands", "expects": {"reads": ["egg"]}}])
        text = report.markdown(found)
        self.assertIn("**1 test line follows a food to a newer entry**", text)
        self.assertIn("follows a food to a newer entry that contains it, for the reviewer (1)",
                      text)

    def test_the_new_entry_must_contain_the_old_one_for_certain(self):
        for changes in ({"contains": []}, {"contains": [], "mayContain": ["egg"]},
                        {"contains": ["milk"]}):
            jar = {key: value for key, value in {**self.JAR, **changes}.items() if value != []}
            found = changed({"file": STAPLES, "at": ["entries"], "append": jar}, self.after,
                            before=self.before)
            self.assertEqual({item["what"] for item in found["loosenings"]}, {"test line"},
                             changes)
            self.assertEqual(found["followed"], [])

    def old(self):
        """An entry of the seed, which carries no `since`, that contains egg."""
        seed = {key: value for key, value in self.JAR.items() if key != "since"}
        return {"file": STAPLES, "at": ["entries"],
                "append": {**seed, "id": "egg-wash", "name": "egg wash"}}

    def test_an_entry_of_the_seed_is_no_newer_entry(self):
        after = self.lines("golden strands\tegg\t\t\tegg-wash\t\n")
        found = changed(after, before=self.before + [self.old()])
        self.assertEqual({item["what"] for item in found["loosenings"]}, {"test line"})
        self.assertEqual(found["followed"], [])

    def test_the_new_entry_must_be_established_and_in_use(self):
        for changes in ({"basis": "unknown"}, {"status": "retired"}):
            found = changed(self.entry(**changes), self.after, before=self.before)
            self.assertEqual({item["what"] for item in found["loosenings"]}, {"test line"},
                             changes)
            self.assertEqual(found["followed"], [])

    def test_nothing_else_about_the_line_may_expect_less(self):
        before = [self.lines("golden strands\tegg\tmilk\tpantry\tegg\twheat\n")]
        for row in ("golden strands\t\tmilk\tpantry\tgolden-strands\twheat\n",
                    "golden strands\tegg\t\tpantry\tgolden-strands\twheat\n",
                    "golden strands\tegg\tmilk\t\tgolden-strands\twheat\n",
                    "golden strands\tegg\tmilk\tpantry\tgolden-strands\t\n",
                    ""):
            found = changed(self.entry(), self.lines(row), before=before)
            self.assertEqual({item["what"] for item in found["loosenings"]}, {"test line"}, row)
            self.assertEqual(found["followed"], [])
        kept = self.lines("golden strands\tegg\tmilk\tpantry\tgolden-strands\twheat\n")
        found = changed(self.entry(), kept, before=before)
        self.assertEqual(found["loosenings"], [])
        self.assertEqual(len(found["followed"]), 1)

    def test_every_line_with_that_text_must_follow(self):
        other = {"file": "tests/lines/cooks/b.tsv",
                 "text": self.HEAD + "golden strands\tegg\t\t\tegg\t\n"}
        stays = {"file": "tests/lines/cooks/b.tsv",
                 "text": self.HEAD + "golden strands\tegg\t\t\tegg-wash\t\n"}
        found = changed(self.entry(), self.after, stays,
                        before=self.before + [other, self.old()])
        self.assertTrue(found["loosenings"])
        self.assertEqual(found["followed"], [])


class WordsTests(unittest.TestCase):
    def test_the_report_in_words(self):
        found = changed(staple("mayonnaise", "contains", delete=True),
                        staple("wheat-flour", "parentId", set="pantry"))
        text = report.markdown(found)
        self.assertIn("loosening approved " + report.fingerprint(found["loosenings"]), text)
        self.assertIn("- `mayonnaise` no longer holds allergens: egg; contents: eggs.", text)
        self.assertIn("- `flour` no longer holds contents: maybe wheat-flour.", text)
        self.assertLess(text.index("## Allergen warnings lost (1)"),
                        text.index("## Other contents lost, or a reading narrowed (2)"))
        weaker = changed(staple("mayonnaise", "contains", delete=True),
                         staple("mayonnaise", "mayContain", set=["soy-sauce", "egg"]))
        self.assertIn("allergens: egg for certain (it still may)", report.markdown(weaker))


if __name__ == "__main__":
    unittest.main()
