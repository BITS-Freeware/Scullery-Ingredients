"""Shared by the tests: copies the fixture and breaks it as a file in
tests/broken/ describes."""

import json
import os
import shutil
import sys

TESTS = os.path.dirname(os.path.abspath(__file__))
REPOSITORY = os.path.dirname(TESTS)
FIXTURE = os.path.join(TESTS, "fixture")
BROKEN = os.path.join(TESTS, "broken")
ALLOWED = os.path.join(TESTS, "allowed")
sys.path.insert(0, os.path.join(REPOSITORY, "tools"))

import build  # noqa: E402
import catalogue  # noqa: E402


def copy_fixture(folder):
    root = os.path.join(folder, "copy")
    shutil.copytree(FIXTURE, root)
    return root


def find(value, step):
    """One step into the data: a key, an index, or a dict of fields that
    picks the item of a list."""
    if isinstance(step, dict):
        for index, item in enumerate(value):
            if all(item.get(key) == wanted for key, wanted in step.items()):
                return index
        raise KeyError(step)
    return step


def apply(root, edit):
    path = os.path.join(root, edit["file"])
    if edit.get("remove"):
        os.remove(path)
        return
    if "link" in edit:  # put a symbolic link in the file's or folder's place
        if os.path.isdir(path):
            shutil.rmtree(path)
        elif os.path.exists(path):
            os.remove(path)
        os.symlink(edit["link"], path)
        return
    if "after" in edit:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(edit["after"])
        return
    if "text" in edit:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(edit["text"])
        return
    if "write" in edit:
        catalogue.write_json(path, edit["write"])
        return
    data = catalogue.read_json(path)
    if edit.get("reformat"):
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=4)
        return
    steps = edit["at"]
    target = data
    for step in steps[:-1]:
        target = target[find(target, step)]
    last = steps[-1]
    if "set" in edit:
        if isinstance(last, dict):
            target[find(target, last)] = edit["set"]
        else:
            target[last] = edit["set"]
            if all(key in build.ENTRY_KEYS for key in target):  # keep an entry's keys in order
                ordered = {key: target[key] for key in build.ENTRY_KEYS if key in target}
                target.clear()
                target.update(ordered)
    elif edit.get("delete"):
        del target[find(target, last)]
    else:
        items = target[find(target, last)]
        if "append" in edit:
            items.append(edit["append"])
        elif "extend" in edit:
            items.extend(edit["extend"])
        else:
            source, destination = edit["move"]
            items.insert(destination, items.pop(source))
    catalogue.write_json(path, data)


def examples(folder=BROKEN):
    for name in sorted(os.listdir(folder)):
        if name.endswith(".json"):
            yield name[:-5], catalogue.read_json(os.path.join(folder, name))
