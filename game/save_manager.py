import json, math
from .settings import SAVE_FILE
from .story import DATA

def save(player, story, path=SAVE_FILE):
    data = {"x": player.pos.x, "y": player.pos.y, "stamina": player.stamina,
            "flags": sorted(story.flags), "docs": story.docs}
    try:
        path.write_text(json.dumps(data))
        return True
    except OSError:
        return False

def load(path=SAVE_FILE):
    """Return a valid save dict, or None if missing or corrupt."""
    try:
        data = json.loads(path.read_text())
        values = [float(data[k]) for k in ("x", "y", "stamina")]
        lists = [data["flags"], data["docs"]]
    except (OSError, ValueError, TypeError, KeyError):
        return None
    if not all(map(math.isfinite, values)) or not all(
            isinstance(v, list) and all(isinstance(i, str) for i in v) for v in lists):
        return None
    return dict(zip(("x", "y", "stamina"), values), flags=lists[0],
                docs=[d for d in lists[1] if d in DATA["documents"]])
