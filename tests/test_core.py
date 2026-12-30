import sys, unittest
from pathlib import Path
import pygame
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from game.story import Story, lit
from game.ghost import Ghost, distances, BURN_TIME
from game import scares
from game import layout
from game.world import GroundFloor

class StoryTests(unittest.TestCase):
    def test_chapter_can_be_completed(self):
        s = Story()
        for i in ("front", "inner", "flashlight", "note", "inner", "photo",
                  "card", "drawer_window", "library"):
            s.interact(i)
        self.assertNotIn("complete", s.flags)   # diary still missing
        s.interact("diary")
        s.interact("library")
        self.assertIn("complete", s.flags)

    def test_events_fire_once(self):
        s = Story(["open"])
        self.assertTrue(s.enter("kitchen"))
        self.assertNotIn("open", s.flags)
        self.assertEqual(s.enter("kitchen"), "")

    def test_chapter_two(self):
        s = Story(["complete"])
        self.assertFalse(s.solve("7101"))
        self.assertTrue(s.solve("1017"))
        self.assertTrue(s.dark)
        s.interact("cellar")
        self.assertNotIn("cellar", s.flags)
        s.flags.add("seen")
        for i in ("newspaper", "arthur", "cellar"):
            s.interact(i)
        self.assertIn("cellar", s.flags)

    def test_flashlight_cone(self):
        self.assertTrue(lit((0, 0), 0, (200, 0)))
        self.assertFalse(lit((0, 0), 0, (0, 200)))
        self.assertFalse(lit((0, 0), 0, (300, 0)))

    def test_chapter_scares_have_distinct_renderable_styles(self):
        self.assertEqual(set(scares.TRIGGERS), set(scares.STYLES) - {"caught"})
        self.assertEqual(len(set(scares.STYLES.values())), len(scares.STYLES))
        screen = pygame.Surface((1280, 720))
        for style in scares.STYLES.values():
            scares.draw_face(screen, scares.DURATION / 2, style)

    def test_basement_reachable(self):
        walls = layout.blocked()
        found = distances(layout.ARRIVAL, walls, (0, 0, 40, 23))
        for ident, _, (x, y, w, h), _ in layout.THINGS:
            around = [(i, j) for i in range(x-1, x+w+1) for j in range(y-1, y+h+1)]
            self.assertTrue(any(c in found for c in around), ident)

    def test_world_geometry_cache_refreshes_on_story_changes(self):
        world = GroundFloor()
        flags = set()
        visible = world.visible(flags)
        solids = world.solids(flags)
        self.assertIs(world.visible(flags), visible)
        self.assertIs(world.solids(flags), solids)
        self.assertIn("flashlight", [thing.id for thing in visible])
        flags.add("flashlight")
        self.assertNotIn("flashlight", [thing.id for thing in world.visible(flags)])
        self.assertIsNot(world.solids(flags), solids)

    def chase(self, seconds, **kwargs):
        ghost = Ghost()
        ghost.pos, ghost.active = [1.0, 1.0], True
        results = [ghost.update(0.1, (10, 1), set(), (0, 0, 20, 20), **kwargs)
                   for _ in range(round(seconds * 10))]
        return ghost, results

    def test_ghost_follows_and_hurts(self):
        ghost, results = self.chase(5)
        self.assertIn("hit", results)

    def test_torch_kills_after_burn_time(self):
        _, results = self.chase(BURN_TIME - 0.1, lit=True)
        self.assertNotIn("killed", results)
        ghost, results = self.chase(BURN_TIME, lit=True)
        self.assertEqual(results[-1], "killed")
        self.assertFalse(ghost.active)

    def test_generator_order(self):
        s = Story(["cellar", "fuse", "belt", "crank"])
        s.interact("generator")
        s.interact("sw_starter")
        self.assertTrue(s.noise)
        for i in ("sw_fuel", "sw_breaker", "sw_starter"):
            s.interact(i)
        self.assertIn("power", s.flags)

    def test_chapter_four(self):
        s = Story(["attic"])
        s.interact("chest")
        self.assertNotIn("chest", s.flags)
        for i in ("horse", "chest", "first", "passage"):
            s.interact(i)
        self.assertNotIn("ch4done", s.flags)
        for i in ("pt0", "pt1", "pt1", "pt3", "pt3", "pt2"):
            s.interact(i)
        # work from whatever remains until the order is right
        want = ["Wedding", "Christening", "Birthday", "Garden"]
        for slot, name in enumerate(want):
            if s.order[slot] != name:
                s.interact(f"pt{s.order.index(name)}")
                s.interact(f"pt{slot}")
        s.interact("passage")
        self.assertIn("ch4done", s.flags)

    def test_attic_reachable(self):
        walls = set()
        for x, y, w, h in layout.ATTIC_WALLS + [t[2] for t in layout.ATTIC_THINGS if t[3]]:
            walls |= {(x+i, y+j) for i in range(w) for j in range(h)}
        for ident, _, (x, y, w, h), _ in layout.ATTIC_THINGS:
            around = [(i, j) for i in range(x-1, x+w+1) for j in range(y-1, y+h+1)
                      if 0 < i < 39 and 0 < j < 22 and (i, j) not in walls]
            found = distances(layout.ATTIC_ARRIVAL, walls, (0, 0, 40, 23))
            self.assertTrue(any(c in found for c in around), ident)

    def test_full_story_reaches_each_ending(self):
        route = ("front flashlight note photo diary drawer_window library newspaper arthur").split()
        later = ("cellar fuse belt crank generator sw_fuel sw_breaker sw_starter evnote attic "
                 "horse chest first").split()
        for full, ending in ((False, "sacrifice"), (True, "truth")):
            s = Story()
            for i in route:
                s.interact(i)
            s.solve("1017")
            s.flags.add("seen")
            for i in later + (["research", "mistake", "ownnotes"] if full else []):
                s.interact(i)
            for slot, name in enumerate(["Wedding", "Christening", "Birthday", "Garden"]):
                if s.order[slot] != name:
                    s.interact(f"pt{s.order.index(name)}")
                    s.interact(f"pt{slot}")
            s.interact("passage")
            self.assertIn("ch4done", s.flags)
            for i in ("seal_truth", "seal_memory", "seal_truth", "seal_sacrifice"):
                s.interact(i)
            self.assertEqual(s.ending, ending)
        s = Story(["ch4done"])
        s.interact("exit")
        self.assertIsNone(s.ending)
        s.interact("exit")
        self.assertEqual(s.ending, "escape")

if __name__ == "__main__":
    unittest.main()
