"""Loads the JSON data files in /data. Treat the returned objects as read-only."""
import json
import os
from functools import lru_cache

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@lru_cache(maxsize=None)
def _load(name):
    with open(os.path.join(ROOT, "data", name + ".json"), encoding="utf-8") as f:
        return json.load(f)


def balance():
    return _load("balance")


def bosses():
    return _load("bosses")


def items():
    return _load("items")
