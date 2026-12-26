import json, math
import sys
from .settings import SAVE_FILE
from .story import DATA

SAVE_KEY = "the-forgotten-house-save"

def _browser_storage():
    if sys.platform != "emscripten":
        return None
    from importlib import import_module
    return import_module("js").window.localStorage

def save(player, story, path=SAVE_FILE):
    data = {"x": player.pos.x, "y": player.pos.y, "stamina": player.stamina,
            "flags": sorted(story.flags), "docs": story.docs}
    try:
        storage = _browser_storage()
        if storage is not None and path == SAVE_FILE:
            storage.setItem(SAVE_KEY, json.dumps(data))
            return True
        path.write_text(json.dumps(data))
        return True
    except Exception:
        return False

def load(path=SAVE_FILE):
    """Return a valid save dict, or None if missing or corrupt."""
    try:
        storage = _browser_storage()
        if storage is not None and path == SAVE_FILE:
            saved = storage.getItem(SAVE_KEY)
            if saved is None:
                return None
            data = json.loads(str(saved))
        else:
            data = json.loads(path.read_text())
        values = [float(data[k]) for k in ("x", "y", "stamina")]
        lists = [data["flags"], data["docs"]]
    except Exception:
        return None
    if not all(map(math.isfinite, values)) or not all(
            isinstance(v, list) and all(isinstance(i, str) for i in v) for v in lists):
        return None
    return dict(zip(("x", "y", "stamina"), values), flags=lists[0],
                docs=[d for d in lists[1] if d in DATA["documents"]])
