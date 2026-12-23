"""Story state and triggers. No pygame, so it is easy to test."""
import json
import math
from .settings import ROOT

DATA = json.loads((ROOT / "data" / "chapter1.json").read_text(encoding="utf-8"))
for name in ("chapter2", "chapter3", "chapter4", "chapter5"):
    for part, values in json.loads((ROOT / "data" / f"{name}.json").read_text(encoding="utf-8")).items():
        DATA.setdefault(part, type(values)())
        if part == "voices":
            DATA[part] = values
        else:
            DATA[part].update(values)
TRUTH = {"first", "chest", "portraits", "mistake", "research", "ownnotes"}
SEALS = ("seal_memory", "seal_truth", "seal_sacrifice")
CODE = "1017"

def lit(source, aim, target, reach=250, half=30):
    """True when target is inside the flashlight cone."""
    dx, dy = target[0] - source[0], target[1] - source[1]
    off = (math.atan2(dy, dx) - aim + math.pi) % math.tau - math.pi
    return math.hypot(dx, dy) <= reach and abs(off) <= math.radians(half)

class Story:
    def __init__(self, flags=(), docs=()):
        self.flags, self.docs = set(flags), list(docs)
        self.step, self.noise, self.held = 0, False, None
        self.rite, self.warned, self.ending = 0, False, None
        self.order = ["Garden", "Wedding", "Birthday", "Christening"]
        if "portraits" in self.flags:
            self.order = ["Wedding", "Christening", "Birthday", "Garden"]

    @property
    def objective(self):
        f = self.flags
        key = ("done" if "complete" in f else "library" if "key" in f else
               "key" if "diary" in f or "card" in f else "explore" if "note" in f else
               "light" if "front" in f else "escape")
        if "complete" in f:
            key = ("done2" if "cellar" in f else "stairs" if "seen" in f else
                   "woman" if "cabinet" in f else "code" if "diary2" in f else "ch2")
        if "cellar" in f:
            parts = {"fuse", "belt", "crank"} <= f
            key = ("done3" if "attic" in f else "attic" if "evnote" in f else "note" if "escaped" in f
                   else "flee" if "power" in f else "switch" if parts else "parts")
        if "attic" in f:
            key = ("done4" if "ch4done" in f else "passage" if "portraits" in f
                   else "arrange" if {"first", "chest"} <= f else "search4")
        if "ch4done" in f:
            key = "end" if self.ending else "rite"
        return DATA["objectives"][key]

    @property
    def dark(self):
        return "cabinet" in self.flags and "seen" not in self.flags

    def solve(self, code):
        if code != CODE:
            return False
        self.flags.add("cabinet")
        self.docs += [d for d in ("ritual", "eleanor") if d not in self.docs]
        return True

    def interact(self, ident):
        f, text = self.flags, DATA["text"]
        if ident == "inner":
            if "note" not in f:
                return text["inner"] if "flashlight" not in f else "Wait. That note on the floor..."
            f.add("open")
            return ""
        if ident == "library":
            if "key" not in f:
                return text["locked"]
            if not {"photo", "diary"} <= f:
                return text["notyet"]
            f.add("complete")
            return text["enter"]
        if ident in SEALS:
            if ident != SEALS[self.rite]:
                self.rite = 0
                return text["wrong"]
            self.rite += 1
            if self.rite < 3:
                return text[f"seal{self.rite}"]
            self.ending = "truth" if TRUTH <= f else "sacrifice"
            return text["sealed"]
        if ident == "exit":
            if self.warned:
                self.ending = "escape"
                return ""
            self.warned = True
            return text["warn"]
        if ident == "manuscript" and not TRUTH <= f:
            return text["manuscript"] + " " + text["manuscript_more"]
        if ident.startswith("pt"):
            if "portraits" in f:
                return text["portraits"]
            slot = int(ident[2])
            if self.held is None:
                self.held = slot
                return text["lift"]
            o = self.order
            o[slot], o[self.held], self.held = o[self.held], o[slot], None
            if o != ["Wedding", "Christening", "Birthday", "Garden"]:
                return text["hung"]
            f.add("portraits")
            return text["portraits"]
        if ident == "chest" and "horse" not in f:
            return text["locked_chest"]
        if ident == "passage":
            if "portraits" not in f:
                return text["shut"]
            if not {"first", "chest"} <= f:
                return text["unready"]
            f.add("ch4done")
            return text["passage"]
        if ident == "generator":
            if "power" in f:
                return text["running"]
            if not {"fuse", "belt", "crank"} <= f:
                return text["generator"]
            f.add("installed")
            return text["installed"]
        if ident.startswith("sw_"):
            if "power" in f or "installed" not in f:
                return text["running" if "power" in f else "dead"]
            if ident != ("sw_fuel", "sw_breaker", "sw_starter")[self.step]:
                self.step, self.noise = 0, True
                return text["bang"]
            self.step += 1
            if self.step < 3:
                return text["click"]
            f.add("power")
            return text["power"]
        if ident == "cabinet":
            return text["cabinet_empty"] if "cabinet" in f else ""
        if ident == "cellar":
            if "cabinet" not in f:
                return text["cellar_locked"]
            if self.dark:
                return text["cellar_wait"]
            if not {"newspaper", "arthur"} <= f:
                return text["cellar_read"]
            f.add("cellar")
            return text["descend"]
        if ident == "note" and "flashlight" not in f:
            return "Too dark to read it."
        if ident == "drawer_window":
            if "key" in f:
                return text["drawer_done"]
            f.add("key")
        f.add(ident)
        if ident in DATA["documents"] and ident not in self.docs:
            self.docs.append(ident)
        return text[ident]

    def enter(self, room):
        """One-time supernatural event for a room, or an empty string."""
        event = {"corridor": "shadow", "kitchen": "slam"}.get(room)
        if not event or event in self.flags:
            return ""
        self.flags.add(event)
        if event == "slam":
            self.flags.discard("open")
        return DATA["text"][event]
