import json
import os

DATA_FILE = "nexus_data.json"


def save_state(state_dict):
    """
    Persists raw application state to disk in JSON format.
    Strictly storage only—zero graph, search, or feed queries happen here.
    """
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(state_dict, f, indent=2)


def load_state():
    """Loads raw saved state on startup so the DSA engine rebuilds in-memory structures."""
    if not os.path.exists(DATA_FILE):
        return None
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)