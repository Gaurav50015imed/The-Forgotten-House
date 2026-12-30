"""Procedural PBR materials, instanced floor detail, per-pixel lighting and bloom.

Arrays are indexed [x, y] to match pygame.surfarray.
"""
import math
import random

import numpy as np
import pygame

from .settings import WIDTH, HEIGHT, TILE
from . import layout

PATCH = 96            # size of one material patch (3 x 3 tiles)
VARIANTS = 4


def noise(size, cells, rng):
    """Smooth, seamlessly tiling value noise from 0 to 1."""
    grid = rng.random((cells, cells))
    t = np.arange(size) * cells / size
    i = t.astype(int)
    f = t - i
    f = f * f * (3 - 2 * f)
    a, b = grid[i % cells], grid[(i + 1) % cells]
    rows = a + (b - a) * f[:, None]
    c, d = rows[:, i % cells], rows[:, (i + 1) % cells]
    return c + (d - c) * f[None, :]


def material(kind, seed):
    """One patch of albedo (RGB), height and gloss."""
    rng = np.random.default_rng(seed)
    x, y = np.mgrid[0:PATCH, 0:PATCH]
    fine, broad = noise(PATCH, 32, rng), noise(PATCH, 6, rng)

    def bevel(u, v, w, h):
        edge = np.minimum(np.minimum(u, w - 1 - u), np.minimum(v, h - 1 - v))
        return np.clip(edge / 3.0, 0, 1)

    if kind == "wood":
        row = y // 16
        u = (x + row * 37) % PATCH
        tone = rng.uniform(0.75, 1.15, 6)[row]
        grain = np.sin((y + broad * 14) * 1.3) * 0.5 + 0.5
        shade = tone * (0.7 + 0.38 * grain + 0.12 * fine)
        seam = np.clip(np.minimum(y % 16, 15 - y % 16) / 2.0, 0, 1)
        edge = seam * np.where(u < 2, 0.6, 1.0)     # faint plank ends
        base, height, gloss = (150, 100, 62), edge * 2 + grain * 0.5, 0.35 + 0.2 * broad
    elif kind in ("stone", "checker"):
        edge = bevel(x % 32, y % 32, 32, 32)
        tone = rng.uniform(0.8, 1.15, (3, 3))[x // 32, y // 32]
        shade = tone * (0.7 + 0.35 * broad + 0.2 * fine)
        height = edge * 3 + broad * 2 + fine * 0.6
        base, gloss = (92, 94, 108), 0.15 + 0.3 * broad
        if kind == "checker":
            light = ((x // 32 + y // 32) % 2)[..., None]
            base = np.where(light, (150, 146, 134), (62, 62, 68))
            height, gloss = edge * 2 + fine * 0.3, 0.7 * np.ones_like(fine)
    elif kind == "brick":
        row = y // 12
        u = (x + (row % 2) * 12) % 24
        edge = bevel(u, y % 12, 24, 12)
        shade = 0.65 + 0.3 * broad + 0.25 * fine
        base, height, gloss = (96, 70, 76), edge * 4 + fine, 0.08 * np.ones_like(fine)
    else:                                       # carpet
        weave = ((x + y) % 2) * 0.12
        shade = 0.75 + weave + 0.3 * fine
        edge = np.ones_like(fine)
        base, height, gloss = (130, 30, 42), fine * 1.2 + weave * 4, 0.04 * np.ones_like(fine)

    if kind != "carpet":
        shade = shade * (0.5 + 0.5 * edge)      # ambient occlusion in the seams
    albedo = np.clip(np.asarray(base) * shade[..., None], 0, 255)
    return albedo.astype(np.uint8), height.astype(np.float32), np.float32(gloss)


class Maps:
    """World-sized material maps built by instancing a few patches."""

    def __init__(self, width, height, seed=1972):
        self.rng = random.Random(seed)
        self.albedo = np.zeros((width, height, 3), np.uint8)
        self.height = np.zeros((width, height), np.float32)
        self.gloss = np.zeros((width, height), np.float32)
        self._library = {}

    def patches(self, kind):
        if kind not in self._library:
            self._library[kind] = [material(kind, i + len(kind) * 100) for i in range(VARIANTS)]
        return self._library[kind]

    def fill(self, rect, kind):
        """Cover a rectangle (x, y, w, h in pixels) with random instances."""
        x0, y0 = max(0, rect[0]), max(0, rect[1])
        x1 = min(self.height.shape[0], rect[0] + rect[2])
        y1 = min(self.height.shape[1], rect[1] + rect[3])
        options = self.patches(kind)
        for x in range(x0, x1, PATCH):
            for y in range(y0, y1, PATCH):
                albedo, height, gloss = self.rng.choice(options)
                w, h = min(PATCH, x1 - x), min(PATCH, y1 - y)
                self.albedo[x:x + w, y:y + h] = albedo[:w, :h]
                self.height[x:x + w, y:y + h] = height[:w, :h]
                self.gloss[x:x + w, y:y + h] = gloss[:w, :h]

    def scatter(self, count):
        """Instance cracks, stains and pebbles with random rotation and size."""
        shapes = []
        for seed in range(6):
            rng = np.random.default_rng(seed)
            x, y = np.mgrid[-12:12, -12:12] / 12.0
            rough = noise(24, 6, rng)
            if seed < 2:        # crack
                line = np.abs(y - (rough - 0.5) * 0.7)
                shapes.append((np.clip(1 - line * 9, 0, 1) * (np.abs(x) < 0.9), -2.0))
            elif seed < 4:      # stain
                shapes.append((np.clip(1 - np.hypot(x, y) - rough * 0.5, 0, 1), 0.0))
            else:               # pebbles
                shapes.append(((noise(24, 12, rng) > 0.72) * (np.hypot(x, y) < 0.9) * 0.6, 2.5))
        width, height = self.height.shape
        for _ in range(count):
            mask, bump = self.rng.choice(shapes)
            mask = np.rot90(mask, self.rng.randrange(4))
            if self.rng.random() < 0.4:
                mask = mask.repeat(2, 0).repeat(2, 1)
            w, h = mask.shape
            x, y = self.rng.randrange(width - w), self.rng.randrange(height - h)
            patch = self.albedo[x:x + w, y:y + h]
            patch[:] = patch * (1 - 0.6 * mask[..., None])
            self.height[x:x + w, y:y + h] += mask * bump

    def normals(self):
        """Half-resolution normal map and gloss, ready for lighting."""
        h = self.height[::2, ::2]
        gx, gy = np.gradient(h)
        length = np.sqrt(gx * gx + gy * gy + 1)
        return (np.float32(-gx / length), np.float32(-gy / length),
                np.float32(1 / length), self.gloss[::2, ::2].copy())


def build_maps(world):
    maps = Maps(world.width, world.height)
    t = TILE
    maps.fill((0, 0, world.width, world.height), "wood")
    maps.fill((t, 3 * t, 14 * t, 17 * t), "checker")
    maps.fill((0, layout.TOP * t, layout.COLS * t, layout.ROWS * t), "stone")
    maps.fill((world.library, layout.TOP * t, 40 * t, layout.ROWS * t), "stone")
    for carpet in ((19 * t, 3 * t, 8 * t, 17 * t), (19 * t, 22 * t, 8 * t, 24 * t)):
        maps.fill(carpet, "carpet")
    maps.scatter(900)
    for wall in world.walls:
        maps.fill((wall.x, wall.y, wall.w, wall.h), "brick")
        under = maps.albedo[wall.x:wall.right, wall.bottom:wall.bottom + 8]
        under[:] = under * 0.55                 # contact shadow
    return maps


def place_lamps(world):
    """Candles hung at intervals under horizontal walls wherever there is room."""
    solids = [w for w in world.walls] + [t.rect for t in world.things]
    lamps = []
    for wall in world.walls:
        if wall.w < wall.h:
            continue
        for x in range(wall.x + 96, wall.right - 48, 288):
            spot = pygame.Rect(x - 4, wall.bottom + 2, 8, 10)
            if spot.bottom < world.height and spot.collidelist(solids) < 0:
                lamps.append((x, wall.bottom + 4))
    return lamps


class Lighting:
    """Multiplies the scene by per-pixel light computed from the normal map."""

    def __init__(self, nx, ny, nz, gloss):
        self.nx, self.ny, self.nz, self.gloss = nx, ny, nz, gloss
        self.w, self.h = WIDTH // 2, HEIGHT // 2
        self.light = np.zeros((self.w, self.h, 3), np.float32)
        self.shine = np.zeros((self.w, self.h, 3), np.float32)

    def begin(self, offset, ambient):
        self.ox, self.oy = offset[0] // 2, offset[1] // 2
        self.light[:] = ambient
        self.shine[:] = 0

    def add(self, pos, radius, color, aim=None):
        """A point light at screen position pos; a cone if aim is given."""
        cx, cy, r = pos[0] / 2, pos[1] / 2, radius / 2
        x0, x1 = max(0, int(cx - r)), min(self.w, int(cx + r) + 1)
        y0, y1 = max(0, int(cy - r)), min(self.h, int(cy + r) + 1)
        # stay inside the normal map as well as the screen
        x1 = min(x1, self.nx.shape[0] - self.ox)
        y1 = min(y1, self.nx.shape[1] - self.oy)
        if x0 >= x1 or y0 >= y1:
            return
        dx = np.float32(cx - np.arange(x0, x1))[:, None]
        dy = np.float32(cy - np.arange(y0, y1))[None, :]
        flat = np.sqrt(dx * dx + dy * dy)
        dist = np.sqrt(flat * flat + 900)           # light sits above the floor
        lx, ly, lz = dx / dist, dy / dist, 30 / dist
        area = (slice(self.ox + x0, self.ox + x1), slice(self.oy + y0, self.oy + y1))
        nx, ny, nz = self.nx[area], self.ny[area], self.nz[area]
        ndl = np.clip(nx * lx + ny * ly + nz * lz, 0, 1)
        power = np.clip(1 - flat / r, 0, 1) ** 0.6
        if aim is not None:
            along = -(dx * math.cos(aim) + dy * math.sin(aim)) / np.maximum(flat, 1)
            outer, inner = math.cos(math.radians(34)), math.cos(math.radians(18))
            power = power * np.clip((along - outer) / (inner - outer), 0, 1)
        half = np.sqrt(lx * lx + ly * ly + (lz + 1) ** 2)
        ndh = np.clip((nx * lx + ny * ly + nz * (lz + 1)) / half, 0, 1)
        spec = ndh ** 24 * self.gloss[area] * power * 0.35
        color = np.float32(color)
        self.light[x0:x1, y0:y1] += (power * (0.35 + 0.65 * ndl))[..., None] * color
        self.shine[x0:x1, y0:y1] += spec[..., None] * color

    def apply(self, screen):
        for values, flag in ((self.light, pygame.BLEND_RGB_MULT),
                             (self.shine, pygame.BLEND_RGB_ADD)):
            small = pygame.surfarray.make_surface(
                np.clip(values * 255, 0, 255).astype(np.uint8))
            screen.blit(pygame.transform.smoothscale(small, (WIDTH, HEIGHT)), (0, 0),
                        special_flags=flag)


class Bloom:
    """Draw glowing things on .layer (quarter size), then apply() spreads the glow."""

    def __init__(self):
        self.layer = pygame.Surface((WIDTH // 4, HEIGHT // 4))

    def clear(self):
        self.layer.fill((0, 0, 0))

    def circle(self, color, pos, radius):
        pygame.draw.circle(self.layer, color, (pos[0] // 4, pos[1] // 4), max(1, radius // 4))

    def apply(self, screen):
        for size in ((WIDTH // 8, HEIGHT // 8), (WIDTH // 24, HEIGHT // 24)):
            blurred = pygame.transform.smoothscale(self.layer, size)
            screen.blit(pygame.transform.smoothscale(blurred, (WIDTH, HEIGHT)), (0, 0),
                        special_flags=pygame.BLEND_RGB_ADD)
