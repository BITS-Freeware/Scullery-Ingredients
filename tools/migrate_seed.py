"""Moves the starting data in seed/ into the catalogue's layout, changing
nothing (docs/ROADMAP.md, Phase 0, step 1).

It was run once, at the start of the work, and is kept as the record of
how the catalogue began. It refuses to run over an existing catalogue.

    python3 tools/migrate_seed.py

Each ingredient file is a run of the seed's entries, in the seed's order,
from the entry named below to the entry before the next file's. Reading
the files in the order of catalogue/ingredients/index.json gives the seed's
tree back, entry for entry.

Python 3 standard library only.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import catalogue  # noqa: E402

# (file, the first entry it holds)
FILES = [
    ("produce/vegetables.json", "produce"),
    ("produce/herbs.json", "fresh-herb"),
    ("produce/fruit.json", "citrus"),
    ("meat/meat.json", "meat"),
    ("seafood/seafood.json", "seafood"),
    ("dairy/dairy.json", "dairy"),
    ("eggs/eggs.json", "eggs"),
    ("nuts-seeds/nuts-seeds.json", "nuts-seeds"),
    ("pantry/flours-sweeteners.json", "pantry"),
    ("pantry/grains-pasta.json", "rice"),
    ("pantry/beans.json", "beans-lentils"),
    ("pantry/bread-pastry.json", "bread"),
    ("pantry/fats-vinegars.json", "fat"),
    ("pantry/stocks-cans.json", "stock"),
    ("pantry/condiments.json", "condiment"),
    ("pantry/baking-prepared.json", "baking"),
    ("spice/spices.json", "spice"),
    ("drink/drinks.json", "drink"),
]


def main(root):
    if os.path.exists(os.path.join(root, "catalogue")):
        sys.exit("catalogue/ already exists; the seed was moved once and is not moved again")
    seed = catalogue.read_json(os.path.join(root, catalogue.BASELINE))
    nodes = seed["nodes"]
    position = {node["id"]: index for index, node in enumerate(nodes)}
    starts = [position[first] for _, first in FILES]
    if starts != sorted(starts) or starts[0] != 0:
        sys.exit("the files are not in the seed's order")
    written = []
    for index, (name, _) in enumerate(FILES):
        end = starts[index + 1] if index + 1 < len(FILES) else len(nodes)
        entries = nodes[starts[index]:end]
        group = name.split("/")[0]
        top = entries[0]
        while top.get("parentId"):
            top = nodes[position[top["parentId"]]]
        if top["id"] != group:
            sys.exit(f"{name} starts under {top['id']}, not {group}")
        catalogue.write_json(os.path.join(root, catalogue.INGREDIENTS, name), {"entries": entries})
        written += entries
    if written != nodes:
        sys.exit("the files do not add up to the seed")
    catalogue.write_json(
        os.path.join(root, catalogue.INDEX), {"files": [name for name, _ in FILES]})
    catalogue.write_json(
        os.path.join(root, catalogue.ALLERGENS),
        catalogue.read_json(os.path.join(root, "seed/allergen-table.json")))
    catalogue.write_json(
        os.path.join(root, catalogue.SUBSTITUTIONS),
        catalogue.read_json(os.path.join(root, "seed/substitutions.json")))
    catalogue.write_json(os.path.join(root, catalogue.TRADE_NAMES), {"tradeNames": []})
    catalogue.write_json(os.path.join(root, catalogue.VERSION), {"version": seed["version"]})
    print(f"{len(written)} entries in {len(FILES)} files")


if __name__ == "__main__":
    main(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
