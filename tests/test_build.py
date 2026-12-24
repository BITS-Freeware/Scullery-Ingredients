"""tools/build.py: the starting data comes back entry for entry, the same
source gives the same bytes, and the build's own rules hold."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

import helpers
import build
import migrate_seed


class BuildTests(unittest.TestCase):
    def test_the_moved_seed_builds_back_to_the_seed(self):
        """Phase 0's gate: moving seed/ into the layout and building it
        gives the app's own tree, byte for byte."""
        with tempfile.TemporaryDirectory() as root:
            shutil.copytree(os.path.join(helpers.REPOSITORY, "seed"), os.path.join(root, "seed"))
            migrate_seed.main(root)
            files, unknown = build.build(root)
            for built, seed in (("ingredient-taxonomy.json", "ingredient-taxonomy.json"),
                                ("substitutions.json", "substitutions.json")):
                with open(os.path.join(root, "seed", seed), encoding="utf-8") as handle:
                    self.assertEqual(files[built], handle.read(), built)
            table = os.path.join(root, "seed", "allergen-table.json")
            with open(table, encoding="utf-8") as handle:
                self.assertEqual(json.loads(files["allergen-table.json"]), json.load(handle))
            self.assertEqual(unknown, set())

    def test_the_seed_is_not_moved_twice(self):
        with tempfile.TemporaryDirectory() as root:
            shutil.copytree(os.path.join(helpers.REPOSITORY, "seed"), os.path.join(root, "seed"))
            migrate_seed.main(root)
            with self.assertRaises(SystemExit):
                migrate_seed.main(root)

    def test_the_same_source_gives_the_same_bytes(self):
        self.assertEqual(build.build(helpers.FIXTURE), build.build(helpers.FIXTURE))

    def test_an_unknown_entry_is_built_with_its_mark_and_its_warnings(self):
        with tempfile.TemporaryDirectory() as folder:
            root = helpers.copy_fixture(folder)
            helpers.apply(root, {"file": "catalogue/allergens.json",
                                 "at": ["classes", {"id": "soy"}, "mayNodes"],
                                 "set": ["mystery-paste"]})
            helpers.apply(root, {"file": "catalogue/substitutions.json",
                                 "at": ["substitutions"],
                                 "append": {"need": "butter", "use": "mystery-paste",
                                            "note": "Use the same amount."}})
            files, unknown = build.build(root)
        self.assertEqual(unknown, {"mystery-paste"})
        nodes = {node["id"]: node
                 for node in json.loads(files["ingredient-taxonomy.json"])["nodes"]}
        self.assertEqual(nodes["mystery-paste"]["basis"], "unknown")
        self.assertEqual(nodes["mystery-paste"]["name"], "mystery paste")
        soy = [c for c in json.loads(files["allergen-table.json"])["classes"] if c["id"] == "soy"]
        self.assertEqual(soy[0]["mayNodes"], ["mystery-paste"])
        # No swap offers a food whose contents aren't established.
        self.assertNotIn("mystery-paste", files["substitutions.json"])

    def test_no_release_holds_an_unknown_entry_until_the_app_reads_the_mark(self):
        self.assertIsNone(build.release_refused({"mystery-paste"}, False, False))
        self.assertIsNone(build.release_refused(set(), True, False))
        self.assertIsNone(build.release_refused({"mystery-paste"}, True, True))
        self.assertIn("mystery-paste", build.release_refused({"mystery-paste"}, True, False))
        with tempfile.TemporaryDirectory() as out:
            command = [sys.executable, "-I", build.__file__, "--root", helpers.FIXTURE,
                       "--out", out, "--release"]
            refused = subprocess.run(command, capture_output=True, text=True, check=False)
            self.assertEqual(refused.returncode, 1)
            self.assertIn("no release ships one", refused.stderr)
            self.assertEqual(os.listdir(out), [])
            allowed = subprocess.run(command + ["--app-reads-unknown"], capture_output=True,
                                     text=True, check=False)
            self.assertEqual(allowed.returncode, 0)

    def test_the_build_refuses_a_reference_to_an_entry_the_catalogue_lacks(self):
        with tempfile.TemporaryDirectory() as folder:
            root = helpers.copy_fixture(folder)
            helpers.apply(root, {"file": "catalogue/ingredients/pantry/staples.json",
                                 "at": ["entries", {"id": "mayonnaise"}, "mayContain"],
                                 "set": ["no-such-entry"]})
            with self.assertRaises(ValueError):
                build.build(root)

    def test_every_entry_comes_after_its_parents(self):
        nodes = json.loads(build.build(helpers.FIXTURE)[0]["ingredient-taxonomy.json"])["nodes"]
        seen = set()
        for node in nodes:
            for parent in [node.get("parentId")] + node.get("alsoUnder", []):
                self.assertTrue(parent is None or parent in seen, node["id"])
            seen.add(node["id"])

    def test_a_trade_name_becomes_an_alias_of_its_entry(self):
        document = json.loads(build.build(helpers.FIXTURE)[0]["ingredient-taxonomy.json"])
        nodes = {node["id"]: node for node in document["nodes"]}
        self.assertEqual(document["version"], 3)
        self.assertEqual(nodes["almond-butter"]["aliases"], ["acme spread"])
        self.assertNotIn("aliasesSince", nodes["almond-butter"])

    def test_a_trade_name_added_later_says_when(self):
        with tempfile.TemporaryDirectory() as folder:
            root = helpers.copy_fixture(folder)
            helpers.apply(root, {"file": "catalogue/trade-names.json", "at": ["tradeNames"],
                                 "append": {"name": "moo juice", "entry": "milk",
                                            "record": "fdc:42", "since": 3}})
            document = json.loads(build.build(root)[0]["ingredient-taxonomy.json"])
        milk = {node["id"]: node for node in document["nodes"]}["milk"]
        self.assertEqual(milk["aliases"], ["moo juice"])
        self.assertEqual(milk["aliasesSince"], {"moo juice": 3})
        self.assertEqual(list(milk), ["id", "kind", "name", "parentId", "aliases", "basis",
                                      "aliasesSince"])

    def test_the_command_writes_each_file_with_its_checksum(self):
        with tempfile.TemporaryDirectory() as out:
            import subprocess
            import sys
            subprocess.run(
                [sys.executable, os.path.join(helpers.REPOSITORY, "tools", "build.py"),
                 "--root", helpers.FIXTURE, "--out", out], check=True, capture_output=True)
            import hashlib
            for name in ("ingredient-taxonomy.json", "allergen-table.json", "substitutions.json"):
                with open(os.path.join(out, name), "rb") as handle:
                    digest = hashlib.sha256(handle.read()).hexdigest()
                with open(os.path.join(out, name + ".sha256"), encoding="utf-8") as handle:
                    self.assertEqual(handle.read(), f"{digest}  {name}\n")


if __name__ == "__main__":
    unittest.main()
