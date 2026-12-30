import textwrap
import pygame
from .settings import *

class UI:
    def __init__(self):
        horror_font = ROOT / "assets" / "fonts" / "Creepster-Regular.ttf"
        try:
            self.title = pygame.font.Font(str(horror_font), 72)
            self.menu_font = pygame.font.Font(str(horror_font), 40)
            self.menu_small = pygame.font.Font(str(horror_font), 27)
        except (OSError, pygame.error):
            self.title = pygame.font.SysFont("chiller", 72, bold=True)
            self.menu_font = pygame.font.SysFont("chiller", 40, bold=True)
            self.menu_small = pygame.font.SysFont("chiller", 27, bold=True)
        self.font = pygame.font.SysFont("georgia", 30)
        self.small = pygame.font.SysFont("georgia", 23)
        self._text_cache = {}

    def rendered(self, value, font, color):
        key = (font, value, color)
        image = self._text_cache.get(key)
        if image is None:
            if len(self._text_cache) >= 256:
                self._text_cache.clear()
            image = font.render(value, True, color)
            self._text_cache[key] = image
        return image

    def text(self, screen, value, font, color, center):
        image = self.rendered(value, font, color)
        screen.blit(image, image.get_rect(center=center))

    def buttons(self, labels):
        return [pygame.Rect(WIDTH // 2 - 190, 294 + i * 76, 380, 62) for i in range(len(labels))]

    def menu(self, screen, heading, subtitle, labels, selected, disabled=()):
        red = (191, 18, 38)
        bright_red = (225, 35, 54)
        self.text(screen, heading, self.title, bright_red, (WIDTH // 2, 155))
        pygame.draw.line(screen, (83, 8, 20), (WIDTH // 2 - 210, 202), (WIDTH // 2 + 210, 202), 2)
        self.text(screen, subtitle, self.menu_small, red, (WIDTH // 2, 235))
        for i, (label, rect) in enumerate(zip(labels, self.buttons(labels))):
            pygame.draw.rect(screen, (49, 3, 10) if i == selected else (17, 7, 10), rect, border_radius=3)
            pygame.draw.rect(screen, bright_red if i == selected else (91, 13, 26), rect, 2, border_radius=3)
            color = (244, 205, 200) if i == selected else (179, 105, 111)
            if label in disabled:
                color = (90, 66, 70)
            self.text(screen, label, self.menu_font, color, rect.center)
        self.text(screen, "Mouse or W/S to choose, click or Enter to select", self.small,
                  (150, 120, 120), (WIDTH // 2, 690))

    def hud(self, screen, player, prompt, message, objective):
        for i, (name, value, color) in enumerate((("Health", player.health, BLOOD),
                                                 ("Stamina", player.stamina, (60, 120, 80)))):
            y = 20 + i * 28
            screen.blit(self.rendered(name, self.small, BONE), (20, y))
            pygame.draw.rect(screen, (30, 24, 32), (110, y + 4, 200, 14))
            pygame.draw.rect(screen, color, (110, y + 4, int(value * 2), 14))
        goal = self.rendered(f"Objective: {objective}", self.small, GOLD)
        screen.blit(goal, goal.get_rect(topright=(WIDTH - 20, 20)))
        if message:
            lines = textwrap.wrap(message, 72)
            panel = pygame.Rect(150, 690 - len(lines) * 32 - 30, 980, len(lines) * 32 + 30)
            pygame.draw.rect(screen, INK, panel)
            pygame.draw.rect(screen, GOLD, panel, 2)
            self.paragraph(screen, message, panel.y + 30)
        elif prompt:
            self.text(screen, prompt, self.font, BONE, (WIDTH // 2, 660))

    def paragraph(self, screen, value, y):
        for i, line in enumerate(textwrap.wrap(value, 72)):
            self.text(screen, line, self.font, BONE, (WIDTH // 2, y + i * 32))
