"""seed/ is the starting data, kept to compare against, and is never
edited. The checks measure every ID against it, so it is pinned here."""

import hashlib
import os
import unittest

import helpers

PINNED = {
    "allergen-table.json": "a16f9f48a1a8c5a9b638c30bdff4653fdf9bba28899f2c9c0e9bf6a1bd5203b3",
    "densities.json": "c254f495de3d260ac53f3a7e7427586d68f6b1c3be99c806e7078b388d975f16",
    "ingredient-taxonomy.json": "7143e321094d83b3219c2ce0c32e2e59f7bd089120b32f887b83dde9ddea043b",
    "substitutions.json": "26ace6f56bb1d859ca548a21d282fec3fbb0126660407e31890bab7a269d697e",
}


class SeedTests(unittest.TestCase):
    def test_the_seed_is_untouched(self):
        folder = os.path.join(helpers.REPOSITORY, "seed")
        self.assertEqual(sorted(os.listdir(folder)), sorted(PINNED))
        for name, expected in PINNED.items():
            with open(os.path.join(folder, name), "rb") as handle:
                self.assertEqual(hashlib.sha256(handle.read()).hexdigest(), expected, name)


if __name__ == "__main__":
    unittest.main()
