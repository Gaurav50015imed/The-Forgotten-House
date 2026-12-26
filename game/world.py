"""Ground floor: hall, corridor, kitchen and storage in one connected map."""
from __future__ import annotations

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
            box(screen, (12, 8, 10), r.move(3, 5), border_radius=3)

            if t.id in ("front", "inner", "library", "cellar", "seal", "back", "doorway", "passage"):
                wood = (91, 48, 30) if t.id not in ("library", "seal", "doorway") else (117, 34, 30)
                box(screen, (34, 22, 21), r.inflate(4, 4), border_radius=3)
                box(screen, wood, r, border_radius=2)
                box(screen, (151, 94, 52), r.inflate(-6, -6), 2, border_radius=2)
                for i in range(1, 4):
                    x = r.x + r.w * i // 4
                    pygame.draw.line(screen, (52, 31, 25), (x, r.y + 4), (x, r.bottom - 4), 2)
                    pygame.draw.line(screen, (125, 73, 43), (x + 2, r.y + 5), (x + 2, r.bottom - 5), 1)
                pygame.draw.circle(screen, GOLD, (r.right - 10, r.centery), max(2, min(5, r.w // 20)))

            elif t.id.startswith("clock"):
                box(screen, (48, 28, 22), r, border_radius=5)
                box(screen, (125, 77, 43), r.inflate(-7, -6), border_radius=4)
                face = pygame.Rect(r.centerx - 15, r.y + 9, 30, 30)
                pygame.draw.ellipse(screen, GOLD, face.inflate(4, 4))
                pygame.draw.ellipse(screen, (225, 209, 157), face)
                pygame.draw.circle(screen, (66, 42, 28), face.center, 2)
                pygame.draw.line(screen, (66, 42, 28), face.center, (face.centerx, face.y + 7), 2)
                pygame.draw.line(screen, (66, 42, 28), face.center, (face.centerx + 8, face.centery + 3), 2)
                pendulum = pygame.Rect(r.centerx - 8, r.y + 48, 16, max(10, r.h - 58))
                box(screen, (42, 27, 21), pendulum, border_radius=5)
                pygame.draw.circle(screen, GOLD, pendulum.center, max(4, min(7, pendulum.w // 2)))

            elif t.id in ("portrait", "family") or t.id.startswith("pt"):
                count = 4 if t.id == "portrait" else 3
                box(screen, (79, 45, 30), r, border_radius=2)
                box(screen, GOLD, r.inflate(-4, -4), 2)
                gap = max(2, (r.w - 8) // count)
                for i in range(count):
                    cx = r.x + 5 + gap * i + gap // 2
                    pygame.draw.ellipse(screen, (57, 39, 34), (cx - 5, r.y + 7, 10, max(9, r.h // 3)))
                    pygame.draw.circle(screen, (177, 144, 116), (cx, r.y + 10), 3)
                    box(screen, (99, 69, 57), (cx - 4, r.y + 17, 8, max(5, r.h - 22)))

            elif t.id.startswith("drawer"):
                box(screen, (56, 38, 31), r)
                box(screen, (132, 82, 49), r.inflate(-4, -4))
                rows = 2 if r.h < 70 else 3
                row_h = max(12, (r.h - 10) // rows)
                for i in range(rows):
                    drawer = pygame.Rect(r.x + 5, r.y + 5 + i * row_h, r.w - 10, row_h - 3)
                    box(screen, (104, 61, 39), drawer)
                    pygame.draw.line(screen, (164, 111, 66), drawer.topleft, drawer.topright, 2)
                    pygame.draw.circle(screen, GOLD, drawer.center, 3)

            elif t.id == "table":
                for lx, ly in ((r.x + 8, r.y + 8), (r.right - 16, r.y + 8),
                               (r.x + 8, r.bottom - 14), (r.right - 16, r.bottom - 14)):
                    box(screen, (53, 32, 24), (lx, ly, 9, 12))
                box(screen, (72, 43, 29), r.inflate(-4, -6), border_radius=3)
                box(screen, (139, 86, 47), r.inflate(-8, -10), border_radius=2)
                for y in range(r.y + 12, r.bottom - 8, 15):
                    pygame.draw.line(screen, (103, 58, 34), (r.x + 7, y), (r.right - 7, y), 1)

            elif t.id == "crates":
                cw, ch = r.w // 2, r.h // 2
                for row in range(2):
                    for col in range(2):
                        crate = pygame.Rect(r.x + col * cw + 2, r.y + row * ch + 2, cw - 4, ch - 4)
                        box(screen, (113, 70, 39), crate)
                        box(screen, (156, 103, 56), crate.inflate(-7, -7), 2)
                        pygame.draw.line(screen, (67, 43, 29), crate.topleft, crate.bottomright, 5)
                        pygame.draw.line(screen, (67, 43, 29), crate.topright, crate.bottomleft, 5)

            elif t.id == "cabinet":
                box(screen, (57, 35, 29), r)
                box(screen, (121, 71, 42), r.inflate(-5, -5))
                pygame.draw.line(screen, (58, 33, 25), (r.centerx, r.y + 4), (r.centerx, r.bottom - 4), 3)
                for side in (r.x + r.w // 4, r.x + 3 * r.w // 4):
                    door = pygame.Rect(side - 11, r.y + 7, 22, r.h - 14)
                    box(screen, (141, 87, 49), door)
                    box(screen, (82, 48, 31), door, 2)
                    pygame.draw.circle(screen, GOLD, (side, r.centery), 3)

            elif t.id == "shelf":
                box(screen, (54, 34, 25), r)
                box(screen, (104, 63, 36), r.inflate(-4, -4))
                pygame.draw.line(screen, (183, 120, 65), (r.x + 3, r.y + r.h // 2),
                                 (r.right - 3, r.y + r.h // 2), 5)
                colors = [(142, 41, 38), (39, 90, 61), (181, 142, 74),
                          (45, 52, 76), (119, 72, 49), (83, 87, 79)]
                book_w = max(5, (r.w - 10) // 15)
                for shelf_y in (r.y + 3, r.y + r.h // 2 + 3):
                    x = r.x + 5
                    i = 0
                    while x + book_w < r.right - 4:
                        bh = max(8, r.h // 2 - 7 - (i % 3) * 2)
                        box(screen, colors[(i + x // 3) % len(colors)],
                            (x, shelf_y + (r.h // 2 - bh), book_w - 2, bh))
                        x += book_w
                        i += 1

            elif t.id.startswith("book_"):
                box(screen, (28, 20, 19), r.inflate(2, 2), border_radius=2)
                box(screen, t.color, r, border_radius=2)
                box(screen, (203, 169, 104), r.inflate(-8, -7), 1)
                pygame.draw.line(screen, (37, 29, 22), (r.x + 6, r.y + 3), (r.x + 6, r.bottom - 3), 2)

            elif t.id in ("diary", "diary2", "order", "manuscript"):
                box(screen, (61, 28, 27), r, border_radius=3)
                box(screen, (139, 46, 42), r.inflate(-5, -5), border_radius=2)
                box(screen, (216, 186, 128), (r.x + 8, r.y + 7, 4, max(4, r.h - 14)))
                pygame.draw.circle(screen, GOLD, r.center, max(3, min(7, r.h // 5)))

            elif t.id == "newspaper" or t.id in ("note", "card", "maint", "research", "evnote", "drawing", "mistake", "ownnotes"):
                box(screen, (188, 177, 151), r, border_radius=2)
                pygame.draw.line(screen, (82, 75, 66), (r.x + 4, r.y + 7), (r.right - 4, r.y + 7), 2)
                for y in range(r.y + 12, r.bottom - 2, 5):
                    pygame.draw.line(screen, (116, 106, 91), (r.x + 4, y), (r.right - 4, y), 1)
                if t.id == "newspaper":
                    pygame.draw.line(screen, BLOOD, (r.x + 4, r.y + 17), (r.right - 4, r.y + 17), 2)

            elif t.id == "photo" or t.id == "first":
                box(screen, (70, 46, 32), r, border_radius=2)
                box(screen, (196, 177, 137), r.inflate(-5, -5))
                box(screen, (91, 91, 81), (r.x + 8, r.y + 5, max(4, r.w - 16), max(6, r.h - 10)))
                pygame.draw.circle(screen, (186, 157, 125), (r.centerx, r.y + 11), 4)

            elif t.id == "flashlight":
                body = pygame.Rect(r.x + 2, r.centery - 5, r.w - 5, 10)
                box(screen, (41, 48, 50), body, border_radius=4)
                box(screen, (108, 116, 113), (body.x + 4, body.y + 2, max(2, body.w - 10), 6), border_radius=2)
                pygame.draw.circle(screen, (232, 213, 158), (body.right, body.centery), 4)

            elif t.id == "wardrobe":
                box(screen, (55, 33, 25), r)
                box(screen, (110, 67, 39), r.inflate(-5, -5))
                pygame.draw.line(screen, (54, 34, 26), (r.centerx, r.y + 4), (r.centerx, r.bottom - 4), 3)
                for x in (r.centerx - 6, r.centerx + 6):
                    pygame.draw.circle(screen, GOLD, (x, r.centery), 3)
                pygame.draw.line(screen, (157, 103, 57), (r.x + 7, r.y + 8), (r.x + 7, r.bottom - 8), 1)

            elif t.id == "generator":
                box(screen, (44, 49, 45), r)
                box(screen, (101, 111, 91), r.inflate(-5, -5))
                box(screen, (34, 39, 38), (r.x + 7, r.y + 8, r.w // 2, r.h - 16))
                pygame.draw.circle(screen, GOLD, (r.x + r.w * 3 // 4, r.centery), max(5, min(10, r.h // 5)), 2)
                pygame.draw.line(screen, (194, 48, 36), (r.x + 11, r.bottom - 10), (r.right - 8, r.bottom - 10), 2)
                pygame.draw.line(screen, (156, 163, 140), (r.x + 5, r.y + 2), (r.x + 5, r.y - 7), 3)

            elif t.id.startswith("sw_"):
                box(screen, (42, 42, 40), r)
                box(screen, (123, 123, 112), r.inflate(-4, -4), 2)
                on = t.id in flags or "power" in flags
                pygame.draw.circle(screen, (72, 184, 96) if on else (163, 45, 38), r.center, max(3, min(7, r.w // 4)))
                pygame.draw.line(screen, BONE, (r.centerx, r.y + 4),
                                 (r.centerx + (4 if on else -4), r.centery), 2)

            elif t.id in ("seal_truth", "seal_sacrifice", "seal_memory") or t.id == "seal":
                color = GOLD if t.id.endswith("truth") else BLOOD if t.id.endswith("sacrifice") else (116, 128, 164)
                pygame.draw.ellipse(screen, (45, 36, 36), r)
                pygame.draw.ellipse(screen, color, r.inflate(-6, -6), 3)
                pygame.draw.polygon(screen, color, [(r.centerx, r.y + 7), (r.right - 8, r.centery),
                                                    (r.centerx, r.bottom - 7), (r.x + 8, r.centery)], 2)
                pygame.draw.circle(screen, color, r.center, max(3, min(7, r.w // 8)))

            elif t.id in ("horse", "cradle"):
                box(screen, (94, 60, 37), r.inflate(-4, -8), border_radius=4)
                box(screen, (145, 98, 56), r.inflate(-10, -14), border_radius=4)
                if t.id == "horse":
                    pygame.draw.circle(screen, (91, 55, 37), (r.centerx, r.centery), max(5, r.h // 5))
                    pygame.draw.line(screen, (57, 41, 33), (r.x + 4, r.bottom - 6), (r.right - 4, r.bottom - 6), 3)
                    pygame.draw.circle(screen, GOLD, (r.right - 8, r.y + 8), 2)
                else:
                    for x in range(r.x + 5, r.right - 2, 8):
                        pygame.draw.line(screen, BONE, (x, r.y + 4), (x, r.bottom - 4), 2)

            elif t.id == "chest":
                box(screen, (71, 42, 27), r)
                box(screen, (132, 79, 42), r.inflate(-5, -5))
                pygame.draw.line(screen, (54, 33, 26), (r.x + 3, r.centery), (r.right - 3, r.centery), 4)
                for x in (r.x + 8, r.right - 10):
                    box(screen, GOLD, (x, r.y + 5, 4, r.h - 10))
                pygame.draw.rect(screen, GOLD, (r.centerx - 4, r.centery - 4, 8, 9))

            elif t.id in ("mirror",):
                box(screen, (79, 51, 35), r, border_radius=3)
                box(screen, (103, 135, 143), r.inflate(-8, -8))
                pygame.draw.line(screen, BONE, (r.x + 10, r.y + 10), (r.centerx, r.centery), 2)
                pygame.draw.line(screen, BONE, (r.centerx, r.centery), (r.right - 9, r.bottom - 12), 2)
                pygame.draw.line(screen, (53, 67, 77), (r.centerx, r.centery), (r.x + 11, r.bottom - 8), 2)

            elif t.id == "altar":
                box(screen, (52, 45, 45), r)
                box(screen, (116, 105, 97), r.inflate(-6, -8))
                pygame.draw.line(screen, GOLD, (r.x + 7, r.y + 7), (r.right - 7, r.y + 7), 2)
                pygame.draw.polygon(screen, BLOOD, [(r.centerx, r.y + 10), (r.centerx + 6, r.centery),
                                                    (r.centerx, r.bottom - 8), (r.centerx - 6, r.centery)])

            elif t.id in ("up", "down", "attic", "exit"):
                box(screen, (50, 36, 29), r)
                box(screen, (137, 95, 57), r.inflate(-5, -5))
                for y in range(r.y + 6, r.bottom - 4, 8):
                    pygame.draw.line(screen, (71, 49, 35), (r.x + 5, y), (r.right - 5, y), 2)

            elif t.id == "arthur":
                box(screen, (61, 39, 28), r.inflate(-3, -4))
                box(screen, (134, 83, 48), (r.x + 3, r.y + 5, r.w - 6, r.h - 12))
                box(screen, (39, 63, 51), (r.x + 15, r.y + 8, r.w // 2, r.h // 3))
                box(screen, (188, 174, 143), (r.right - 33, r.y + 7, 20, 15))
                pygame.draw.line(screen, (69, 45, 29), (r.x + 6, r.bottom - 7), (r.x + 6, r.bottom), 4)
                pygame.draw.line(screen, (69, 45, 29), (r.right - 8, r.bottom - 7), (r.right - 8, r.bottom), 4)

            else:
                box(screen, (35, 26, 23), r.inflate(2, 2), border_radius=2)
                box(screen, t.color, r, border_radius=2)
                box(screen, (23, 18, 19), r.inflate(-6, -6), 1)
