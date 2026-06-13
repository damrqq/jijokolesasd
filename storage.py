import json
import os
from pathlib import Path

SEEN_FILE = Path("seen_listings.json")


def load_seen() -> dict[str, set]:
    if not SEEN_FILE.exists():
        return {}
    with open(SEEN_FILE, "r") as f:
        data = json.load(f)
    return {k: set(v) for k, v in data.items()}


def save_seen(seen: dict[str, set]):
    data = {k: list(v) for k, v in seen.items()}
    with open(SEEN_FILE, "w") as f:
        json.dump(data, f, indent=2)


def get_new_listings(filter_name: str, listings, seen: dict[str, set]) -> list:
    known = seen.get(filter_name, set())
    new = [l for l in listings if l.id not in known]
    seen[filter_name] = known | {l.id for l in listings}
    return new
