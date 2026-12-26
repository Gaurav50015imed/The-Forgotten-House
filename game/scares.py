"""Jumpscares: a face that lunges at the screen, with a screech made in code."""
import array
import random

import pygame

from .settings import WIDTH, HEIGHT

DURATION = 0.8
# Closing these objects' text sets one off, once per playthrough
TRIGGERS = ("diary", "arthur", "research", "cradle", "mirror")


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


def draw_face(screen, time_left):
    """The face grows quickly towards the player."""
    progress = 1 - time_left / DURATION
    scale = 0.6 + min(1, progress * 4) * 0.9
    shake = random.randint(-10, 10)
    cx, cy = WIDTH // 2 + shake, HEIGHT // 2 - shake

    def oval(color, x, y, w, h):
        rect = (cx + int((x - w / 2) * scale), cy + int((y - h / 2) * scale),
                int(w * scale), int(h * scale))
        pygame.draw.ellipse(screen, color, rect)

    screen.fill((0, 0, 0))
    oval((24, 14, 20), 0, 20, 520, 640)         # hair
    oval((196, 190, 180), 0, 0, 340, 480)       # skin
    for side in (-1, 1):
        oval((10, 4, 6), side * 80, -70, 100, 130)
        oval((235, 235, 225), side * 80, -60, 12, 12)
    oval((30, 0, 4), 0, 130, 130, 210)          # mouth
    for x in range(-40, 41, 20):
        oval((180, 170, 150), x, 40, 12, 34)
