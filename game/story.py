"""What the player has done so far, and what happens when they touch things.

There is no pygame code here, so the whole story can be tested on its own.
"""
import json
import math

from .settings import ROOT


def load_chapters():
    """Merge the five chapter files into one dictionary."""
    story = {}
    for number in range(1, 6):
        path = ROOT / "data" / f"chapter{number}.json"
        chapter = json.loads(path.read_text(encoding="utf-8"))
        for section, content in chapter.items():
            if isinstance(content, dict):
                story.setdefault(section, {}).update(content)
            else:
                story[section] = content
    return story


DATA = load_chapters()

CODE = "1017"  # the library cabinet: the date of the ritual
PORTRAIT_ORDER = ["Wedding", "Christening", "Birthday", "Garden"]
SEALS = ("seal_memory", "seal_truth", "seal_sacrifice")
SWITCHES = ("sw_fuel", "sw_breaker", "sw_starter")
GENERATOR_PARTS = {"fuse", "belt", "crank"}
# Everything needed for the true ending
TRUTH = {"first", "chest", "portraits", "mistake", "research", "ownnotes"}


def lit(source, aim, target, reach=250, half=30):
    """True when target is inside the flashlight cone."""
    dx, dy = target[0] - source[0], target[1] - source[1]
    # How far the target is from where we're pointing, wrapped to -180..180
    off_centre = (math.atan2(dy, dx) - aim + math.pi) % math.tau - math.pi
    return math.hypot(dx, dy) <= reach and abs(off_centre) <= math.radians(half)


class Story:
    def __init__(self, flags=(), docs=()):
        self.flags = set(flags)     # things that have happened
        self.docs = list(docs)      # journal pages, in the order found
        self.ending = None

        # Half-finished puzzles. These are deliberately not saved.
        self.switches_done = 0
        self.seals_done = 0
        self.held_portrait = None
        self.noise = False          # set when a wrong switch bangs
        self.warned = False         # asked "are you sure?" at the exit

        if "portraits" in self.flags:
            self.order = list(PORTRAIT_ORDER)
        else:
            self.order = ["Garden", "Wedding", "Birthday", "Christening"]

    @property
    def objective(self):
        return DATA["objectives"][self._objective_key()]

    def _objective_key(self):
        # Checked from the last chapter backwards
        flags = self.flags
        if "ch4done" in flags:
            return "end" if self.ending else "rite"
        if "attic" in flags:
            if "portraits" in flags:
                return "passage"
            return "arrange" if {"first", "chest"} <= flags else "search4"
        if "cellar" in flags:
            if "evnote" in flags:
                return "attic"
            if "escaped" in flags:
                return "note"
            if "power" in flags:
                return "flee"
            return "switch" if GENERATOR_PARTS <= flags else "parts"
        if "complete" in flags:
            if "seen" in flags:
                return "stairs"
            if "cabinet" in flags:
                return "woman"
            return "code" if "diary2" in flags else "ch2"
        if "key" in flags:
            return "library"
        if "diary" in flags or "card" in flags:
            return "key"
        if "note" in flags:
            return "explore"
        return "light" if "front" in flags else "escape"

    @property
    def dark(self):
        """The blackout in the library, until she has been seen."""
        return "cabinet" in self.flags and "seen" not in self.flags

    def solve(self, code):
        """Try a code on the cabinet."""
        if code != CODE:
            return False
        self.flags.add("cabinet")
        for document in ("ritual", "eleanor"):
            if document not in self.docs:
                self.docs.append(document)
        return True

    def interact(self, ident):
        """Use an object and return the text to show (may be empty)."""
        if ident.startswith("pt"):
            return self._portrait(int(ident[2]))
        if ident in SWITCHES:
            return self._switch(ident)
        if ident in SEALS:
            return self._seal(ident)

        special = {
            "inner": self._corridor_door,
            "library": self._library_door,
            "cabinet": self._cabinet,
            "cellar": self._basement_door,
            "generator": self._generator,
            "chest": self._chest,
            "passage": self._passage,
            "exit": self._exit,
            "manuscript": self._manuscript,
            "note": self._warning_note,
            "drawer_window": self._key_drawer,
        }
        if ident in special:
            return special[ident]()
        return self._examine(ident)

    def _examine(self, ident):
        """An ordinary object: remember it, and file it if it's a document."""
        self.flags.add(ident)
        if ident in DATA["documents"] and ident not in self.docs:
            self.docs.append(ident)
        return DATA["text"][ident]

    # Chapter One

    def _corridor_door(self):
        if "note" not in self.flags:
            if "flashlight" not in self.flags:
                return DATA["text"]["inner"]
            return "Wait. That note on the floor..."
        self.flags.add("open")
        return ""

    def _warning_note(self):
        if "flashlight" not in self.flags:
            return "Too dark to read it."
        return self._examine("note")

    def _key_drawer(self):
        if "key" in self.flags:
            return DATA["text"]["drawer_done"]
        self.flags.add("key")
        return self._examine("drawer_window")

    def _library_door(self):
        if "key" not in self.flags:
            return DATA["text"]["locked"]
        if not {"photo", "diary"} <= self.flags:
            return DATA["text"]["notyet"]
        self.flags.add("complete")
        return DATA["text"]["enter"]

    # Chapter Two

    def _cabinet(self):
        # An empty string means "show the keypad"
        return DATA["text"]["cabinet_empty"] if "cabinet" in self.flags else ""

    def _basement_door(self):
        if "cabinet" not in self.flags:
            return DATA["text"]["cellar_locked"]
        if self.dark:
            return DATA["text"]["cellar_wait"]
        if not {"newspaper", "arthur"} <= self.flags:
            return DATA["text"]["cellar_read"]
        self.flags.add("cellar")
        return DATA["text"]["descend"]

    # Chapter Three

    def _generator(self):
        if "power" in self.flags:
            return DATA["text"]["running"]
        if not GENERATOR_PARTS <= self.flags:
            return DATA["text"]["generator"]
        self.flags.add("installed")
        return DATA["text"]["installed"]

    def _switch(self, ident):
        if "power" in self.flags:
            return DATA["text"]["running"]
        if "installed" not in self.flags:
            return DATA["text"]["dead"]
        if ident != SWITCHES[self.switches_done]:
            self.switches_done = 0
            self.noise = True
            return DATA["text"]["bang"]
        self.switches_done += 1
        if self.switches_done < len(SWITCHES):
            return DATA["text"]["click"]
        self.flags.add("power")
        return DATA["text"]["power"]

    # Chapter Four

    def _chest(self):
        if "horse" not in self.flags:
            return DATA["text"]["locked_chest"]
        return self._examine("chest")

    def _portrait(self, slot):
        """The first press lifts a portrait, the second swaps two."""
        if "portraits" in self.flags:
            return DATA["text"]["portraits"]
        if self.held_portrait is None:
            self.held_portrait = slot
            return DATA["text"]["lift"]

        held = self.held_portrait
        self.order[slot], self.order[held] = self.order[held], self.order[slot]
        self.held_portrait = None
        if self.order != PORTRAIT_ORDER:
            return DATA["text"]["hung"]
        self.flags.add("portraits")
        return DATA["text"]["portraits"]

    def _passage(self):
        if "portraits" not in self.flags:
            return DATA["text"]["shut"]
        if not {"first", "chest"} <= self.flags:
            return DATA["text"]["unready"]
        self.flags.add("ch4done")
        return DATA["text"]["passage"]

    # Chapter Five

    def _manuscript(self):
        if TRUTH <= self.flags:
            return self._examine("manuscript")
        return DATA["text"]["manuscript"] + " " + DATA["text"]["manuscript_more"]

    def _seal(self, ident):
        if ident != SEALS[self.seals_done]:
            self.seals_done = 0
            return DATA["text"]["wrong"]
        self.seals_done += 1
        if self.seals_done < len(SEALS):
            return DATA["text"][f"seal{self.seals_done}"]
        self.ending = "truth" if TRUTH <= self.flags else "sacrifice"
        return DATA["text"]["sealed"]

    def _exit(self):
        if not self.warned:
            self.warned = True
            return DATA["text"]["warn"]
        self.ending = "escape"
        return ""

    def enter(self, room):
        """One-time supernatural event for a room, or an empty string."""
        event = {"corridor": "shadow", "kitchen": "slam"}.get(room)
        if not event or event in self.flags:
            return ""
        self.flags.add(event)
        if event == "slam":
            self.flags.discard("open")
        return DATA["text"][event]
