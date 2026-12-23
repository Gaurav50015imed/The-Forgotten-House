"""Ground floor: hall, corridor, kitchen and storage in one connected map."""
import random
from dataclasses import dataclass
import pygame
from .settings import TILE, GOLD, BONE, BLOOD
from . import layout

def tiles(x, y, w, h):
    return pygame.Rect(x * TILE, y * TILE, w * TILE, h * TILE)

@dataclass
class Thing:
    id: str
    name: str
    rect: pygame.Rect
    color: tuple
    solid: bool = True

class GroundFloor:
    width, height = 86 * TILE, (layout.TOP + layout.ROWS) * TILE
    basement = layout.TOP * TILE
    cellar_arrival = (layout.ARRIVAL[0] * TILE, (layout.TOP + layout.ARRIVAL[1]) * TILE)
    library = 46 * TILE
    arrival = (65 * TILE, 19 * TILE)
    woman = (81 * TILE, 6 * TILE)
    spawn = (23 * TILE, 40 * TILE)

    def __init__(self):
        self.walls = [tiles(*w) for w in (
            (0, 0, 46, 3), (0, 47, 46, 1), (0, 0, 1, 48), (45, 0, 1, 48),
            (0, 20, 21, 2), (25, 20, 21, 2),
            (15, 3, 1, 7), (15, 13, 1, 7), (30, 3, 1, 7), (30, 13, 1, 7),
            (46, 0, 40, 3), (46, 22, 40, 1), (46, 0, 1, 23), (85, 0, 1, 23))]
        wood, iron, paper = (84, 50, 30), (92, 92, 100), (214, 204, 184)
        spec = [
            ("front", "Front Door", (21, 46, 4, 1), wood),
            ("inner", "Corridor Door", (21, 20, 4, 2), wood),
            ("library", "Library Door", (21, 1, 4, 2), (110, 30, 26)),
            ("clock", "Grandfather Clock", (16, 22, 2, 3), wood),
            ("portrait", "Family Portrait", (28, 22, 3, 1), GOLD),
            ("card", "Chore Card", (28, 45, 1, 1), paper, False),
            ("flashlight", "Flashlight", (20, 39, 1, 1), GOLD, False),
            ("note", "Handwritten Note", (25, 37, 1, 1), paper, False),
            ("photo", "Photograph", (18, 33, 1, 1), (170, 140, 100), False),
            ("drawer_stove", "Drawer by the Stove", (2, 3, 2, 2), iron),
            ("drawer_window", "Drawer under the Window", (7, 3, 2, 2), wood),
            ("drawer_sink", "Drawer by the Sink", (12, 3, 2, 2), iron),
            ("table", "Kitchen Table", (5, 10, 5, 3), wood),
            ("crates", "Crates", (40, 4, 4, 4), wood),
            ("diary", "Diary", (37, 14, 2, 1), (130, 30, 40)),
            ("newspaper", "Newspaper", (50, 16, 3, 2), paper),
            ("arthur", "Arthur's Desk", (56, 6, 4, 2), wood),
            ("cabinet", "Locked Cabinet", (48, 3, 3, 3), wood),
            ("diary2", "Diary", (74, 16, 2, 2), (130, 30, 40)),
            ("book_red", "Red Book", (52, 11, 1, 1), (150, 34, 34)),
            ("book_green", "Green Book", (62, 14, 1, 1), (44, 104, 66)),
            ("book_grey", "Grey Book", (69, 8, 1, 1), (120, 120, 124)),
            ("book_black", "Black Book", (77, 18, 1, 1), (8, 8, 10)),
            ("shelf", "Bookshelves", (55, 3, 8, 2), (56, 32, 20)),
            ("shelf", "Bookshelves", (58, 11, 8, 1), (56, 32, 20)),
            ("shelf", "Bookshelves", (72, 11, 8, 1), (56, 32, 20)),
            ("family", "Family Photographs", (67, 2, 3, 1), GOLD),
            ("clock2", "Grandfather Clock", (73, 3, 2, 3), wood),
            ("cellar", "Basement Door", (80, 1, 3, 2), iron),
        ]
        spec.append(("fuse", "Fuse", (60, 18, 1, 1), BONE, False))
        self.things = [Thing(s[0], s[1], tiles(*s[2]), *s[3:]) for s in spec]
        self.add_attic()
        self.add_chamber()
        top = layout.TOP
        self.walls += [tiles(x, y + top, a, b) for x, y, a, b in layout.WALLS]
        colors = {"wardrobe": (70, 40, 26), "generator": (80, 90, 80), "attic": wood, "up": wood,
                  "seal": (70, 60, 66), "belt": (30, 30, 30), "crank": iron}
        for ident, name, (x, y, a, b), solid in layout.THINGS:
            color = colors.get(ident, BLOOD if ident.startswith("sw_") else paper)
            self.things.append(Thing(ident, name, tiles(x, y + top, a, b), color, solid))

    attic_top = layout.ATTIC_TOP * TILE
    attic_arrival = (library + layout.ATTIC_ARRIVAL[0] * TILE, (layout.ATTIC_TOP + layout.ATTIC_ARRIVAL[1]) * TILE)

    def add_attic(self):
        left, top = 46, layout.ATTIC_TOP
        self.walls += [tiles(x + left, y + top, a, b) for x, y, a, b in layout.ATTIC_WALLS]
        for ident, name, (x, y, a, b), solid in layout.ATTIC_THINGS:
            color = GOLD if ident.startswith("pt") else (90, 58, 36) if solid else (214, 204, 184)
            self.things.append(Thing(ident, name, tiles(x + left, y + top, a, b), color, solid))

    chamber_arrival = (library + layout.CHAMBER_ARRIVAL[0] * TILE, basement + layout.CHAMBER_ARRIVAL[1] * TILE)

    def in_basement(self, x, y):
        return y >= self.basement and x < self.library

    def add_chamber(self):
        walls = ((0,0,40,1), (0,22,40,1), (0,0,1,23), (39,0,1,23))
        self.walls += [tiles(x + 46, y + layout.TOP, a, b) for x, y, a, b in walls]
        colors = {"doorway": (4, 2, 8), "mirror": (120, 140, 160), "altar": (110, 100, 100)}
        for ident, name, (x, y, a, b), solid in layout.CHAMBER_THINGS:
            color = colors.get(ident, BLOOD if ident.startswith("seal") else (90, 70, 50))
            self.things.append(Thing(ident, name, tiles(x + 46, y + layout.TOP, a, b), color, solid))

    def visible(self, flags):
        return [t for t in self.things
                if not (t.id in ("flashlight", "fuse", "belt", "crank") and t.id in flags)
                and not (t.id == "evnote" and "escaped" not in flags)
                and not (t.id == "attic" and "evnote" not in flags)
                and not (t.id == "inner" and "open" in flags)]

    def solids(self, flags=()):
        return self.walls + [t.rect for t in self.visible(flags) if t.solid]

    def nearby(self, rect, flags, reach=20):
        area, here = rect.inflate(reach * 2, reach * 2), pygame.Vector2(rect.center)
        hits = [t for t in self.visible(flags) if area.colliderect(t.rect)]
        return min(hits, key=lambda t: here.distance_to(t.rect.center), default=None)

    def room_at(self, x, y):
        if y >= self.basement:
            return "basement"
        if x >= self.library:
            return "library"
        if y >= 20 * TILE:
            return "hall"
        return "kitchen" if x < 15 * TILE else "storage" if x > 31 * TILE else "corridor"

    def render(self):
        rng, box = random.Random(1972), pygame.draw.rect
        surf = pygame.Surface((self.width, self.height))
        for y in range(0, self.height, 16):
            for x in range(-(y % 96), self.width, 96):
                s = rng.randint(-7, 7)
                box(surf, (58 + s, 39 + s, 29 + s), (x, y, 95, 15))
        for x in range(1, 15):
            for y in range(3, 20):
                box(surf, (66, 66, 62) if (x + y) % 2 else (38, 38, 40), tiles(x, y, 1, 1))
        for x in range(layout.COLS):
            for y in range(layout.TOP, layout.TOP + layout.ROWS):
                c = 40 + rng.randint(-5, 5)
                box(surf, (c, c, c + 6), tiles(x, y, 1, 1).inflate(-2, -2))
        for carpet in (tiles(19, 3, 8, 17), tiles(19, 22, 8, 24)):
            box(surf, (76, 20, 28), carpet)
            box(surf, GOLD, carpet.inflate(-16, -16), 2)
        for wall in self.walls:
            box(surf, (38, 33, 46), wall)
            for x in range(wall.x + 8, wall.right - 4, 24):
                box(surf, (52, 44, 62), (x, wall.y, 4, wall.h))
            box(surf, (22, 16, 18), (wall.x, wall.bottom - 8, wall.w, 8))
        window = tiles(7, 1, 2, 1)
        box(surf, (60, 80, 110), window)
        pygame.draw.line(surf, BONE, window.midtop, window.midbottom, 3)
        return surf

    def draw_things(self, screen, offset, flags):
        box = pygame.draw.rect
        for t in self.visible(flags):
            r = t.rect.move(-offset[0], -offset[1])
            if not t.solid:
                r = r.inflate(-8, -14)
            box(screen, (16, 10, 10), r.move(4, 6))
            box(screen, t.color, r, border_radius=3)
            box(screen, (24, 16, 14), r.inflate(-8, -8), 2)
            if t.id.startswith("drawer"):
                box(screen, GOLD, (r.centerx - 8, r.centery - 2, 16, 4))
            elif t.id == "clock":
                pygame.draw.circle(screen, BONE, (r.centerx, r.y + 22), 16)
                pygame.draw.line(screen, (0, 0, 0), (r.centerx, r.y + 22), (r.centerx - 4, r.y + 10), 3)
            elif t.id == "portrait":
                for i in range(4):
                    pygame.draw.circle(screen, (90, 70, 66), (r.x + 18 + i * 20, r.centery), 6)
