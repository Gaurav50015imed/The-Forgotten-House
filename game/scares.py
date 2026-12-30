"""Procedural, chapter-specific jumpscare cards with an optional screech."""
import array
import math
import random

import pygame

from .settings import WIDTH, HEIGHT

DURATION = 0.8
# Closing these objects' text sets one off, once per playthrough
TRIGGERS = ("diary", "arthur", "research", "cradle", "mirror")
STYLES = {
    "diary": "ink",
    "arthur": "portrait",
    "research": "static",
    "cradle": "doll",
    "mirror": "glass",
    "caught": "mother",
}


def make_screech():
    """A harsh falling tone mixed with noise. Returns None if there is no audio."""
    try:
        rate, size, channels = pygame.mixer.get_init()
        if size != -16:
            return None
        samples = array.array("h")
        length = int(rate * DURATION)
        phase = 0.0
        for i in range(length):
            fade = 1 - i / length
            phase = (phase + (1400 - 900 * i / length) / rate) % 1
            value = (phase * 2 - 1) * 0.6 + random.uniform(-0.4, 0.4)
            samples.extend([int(value * fade * 20000)] * channels)
        return pygame.mixer.Sound(buffer=samples.tobytes())
    except Exception:       # sound is optional, never crash over it
        return None


def draw_face(screen, time_left, style="mother"):
    """Draw a distinct, screen-filling apparition for each story beat."""
    progress = 1 - time_left / DURATION
    scale = 0.55 + min(1, progress * 4) * 1.05
    shake = random.randint(-12, 12)
    cx, cy = WIDTH // 2 + shake, HEIGHT // 2 - shake
    palettes = {
        "ink": ((12, 8, 13), (31, 22, 27), (214, 203, 177), (120, 25, 38)),
        "portrait": ((7, 9, 13), (32, 27, 30), (191, 157, 125), (170, 35, 40)),
        "static": ((3, 10, 12), (21, 37, 39), (185, 218, 204), (54, 220, 183)),
        "doll": ((19, 9, 14), (44, 24, 31), (224, 190, 174), (166, 39, 72)),
        "glass": ((8, 10, 18), (30, 34, 48), (198, 208, 218), (89, 143, 180)),
        "mother": ((8, 4, 8), (28, 15, 20), (188, 177, 166), (165, 18, 30)),
    }
    background, shadow, skin, accent = palettes.get(style, palettes["mother"])

    def oval(color, x, y, w, h):
        rect = (cx + int((x - w / 2) * scale), cy + int((y - h / 2) * scale),
                max(1, int(w * scale)), max(1, int(h * scale)))
        pygame.draw.ellipse(screen, color, rect)

    screen.fill(background)
    for _ in range(24):
        y = random.randrange(HEIGHT)
        shade = tuple(min(255, c + random.randrange(4, 20)) for c in background)
        pygame.draw.line(screen, shade, (0, y), (WIDTH, y), random.choice((1, 1, 2)))

    if style == "ink":
        for y in range(80, HEIGHT, 42):
            pygame.draw.line(screen, (77, 54, 50), (100, y), (WIDTH - 100, y), 1)
        for _ in range(7):
            x = cx + random.randint(-260, 260)
            pygame.draw.line(screen, accent, (x, 0), (x + random.randint(-80, 80), HEIGHT), 2)
        oval(shadow, 0, 0, 430, 560)
        oval(skin, 0, 5, 310, 420)
        for side in (-1, 1):
            oval((7, 4, 9), side * 72, -45, 80, 54)
            oval((239, 226, 190), side * 72, -45, 14, 12)
        oval((34, 3, 12), 0, 116, 100, 132)
        for x in range(-32, 33, 16):
            oval((223, 208, 176), x, 78, 9, 25)
    elif style == "portrait":
        frame = pygame.Rect(155, 35, WIDTH - 310, HEIGHT - 70)
        pygame.draw.rect(screen, (72, 43, 29), frame, border_radius=8)
        pygame.draw.rect(screen, (193, 145, 75), frame.inflate(-26, -26), 5)
        oval(shadow, 0, 18, 430, 590)
        oval(skin, 0, 0, 300, 450)
        oval((36, 25, 24), 0, -180, 410, 165)
        for side in (-1, 1):
            oval((13, 7, 9), side * 73, -45, 66, 45)
            oval((228, 213, 187), side * 73, -45, 12, 11)
        pygame.draw.line(screen, accent, (cx - 30, cy - 5), (cx + 15, cy + 120), max(2, int(4 * scale)))
        oval((35, 4, 9), 0, 139, 110, 75)
    elif style == "static":
        for y in range(0, HEIGHT, 9):
            if random.random() < 0.72:
                pygame.draw.line(screen, (52, 94, 89), (0, y), (WIDTH, y), 1)
        oval((67, 94, 87), 0, 8, 390, 520)
        oval(skin, 0, 0, 270, 360)
        for side in (-1, 1):
            oval((3, 8, 10), side * 63, -32, 64, 82)
            oval(accent, side * 63, -32, 13, 18)
        oval((3, 13, 14), 0, 105, 125, 145)
        pygame.draw.line(screen, (225, 247, 232), (0, cy + 200), (WIDTH, cy + 200), 3)
    elif style == "doll":
        oval((76, 35, 49), 0, -75, 430, 360)
        oval(skin, 0, 12, 330, 380)
        oval((239, 204, 185), 0, -150, 450, 155)
        for side in (-1, 1):
            oval((12, 4, 7), side * 70, -28, 34, 44)
            oval((237, 223, 202), side * 70, -28, 9, 10)
        oval((93, 19, 34), 0, 106, 105, 48)
        for x in range(-35, 36, 14):
            pygame.draw.line(screen, (38, 9, 18), (cx + int(x * scale), cy + int(84 * scale)),
                             (cx + int(x * scale), cy + int(126 * scale)), max(1, int(scale * 2)))
    elif style == "glass":
        pygame.draw.rect(screen, (56, 83, 106), (92, 40, WIDTH - 184, HEIGHT - 80), 12)
        oval(shadow, 0, 0, 430, 570)
        oval(skin, 0, 0, 315, 440)
        for side in (-1, 1):
            oval((9, 11, 18), side * 73, -40, 86, 62)
            oval((219, 234, 239), side * 73, -40, 13, 11)
        oval((18, 3, 12), 0, 125, 122, 115)
        for i, (dx, dy) in enumerate(((-120, -250), (25, -100), (-40, 35),
                                       (120, 160), (0, 270), (-200, 190))):
            pygame.draw.line(screen, (210, 232, 241), (cx, cy),
                             (cx + int(dx * scale), cy + int(dy * scale)), 2)
            if i % 2 == 0:
                pygame.draw.line(screen, (153, 191, 207),
                                 (cx + int(dx * scale), cy + int(dy * scale)),
                                 (cx + int((dx + 40) * scale), cy + int((dy - 25) * scale)), 1)
    else:
        oval((24, 12, 18), 0, 20, 520, 640)
        oval(skin, 0, 0, 340, 480)
        for side in (-1, 1):
            oval((10, 4, 6), side * 80, -70, 100, 130)
            oval((235, 235, 225), side * 80, -60, 12, 12)
        oval((30, 0, 4), 0, 130, 130, 210)
        for x in range(-40, 41, 20):
            oval((180, 170, 150), x, 40, 12, 34)

    if progress > 0.72 and math.sin(progress * 45) > 0.25:
        wash = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        wash.fill((*accent, 42))
        screen.blit(wash, (0, 0))
