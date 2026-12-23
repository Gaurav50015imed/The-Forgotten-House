import textwrap
import pygame
from .settings import *

class UI:
    def __init__(self):
        self.title = pygame.font.SysFont("georgia", 64, bold=True)
        self.font = pygame.font.SysFont("georgia", 26)
        self.small = pygame.font.SysFont("georgia", 19)

    def text(self, screen, value, font, color, center):
        image = font.render(value, True, color)
        screen.blit(image, image.get_rect(center=center))

    def buttons(self, labels):
        return [pygame.Rect(WIDTH // 2 - 150, 300 + i * 70, 300, 54) for i in range(len(labels))]

    def menu(self, screen, heading, subtitle, labels, selected):
        self.text(screen, heading, self.title, BONE, (WIDTH // 2, 160))
        self.text(screen, subtitle, self.small, GOLD, (WIDTH // 2, 225))
        for i, (label, rect) in enumerate(zip(labels, self.buttons(labels))):
            pygame.draw.rect(screen, BLOOD if i == selected else (30, 24, 32), rect)
            pygame.draw.rect(screen, GOLD, rect, 2)
            self.text(screen, label, self.font, BONE, rect.center)

    def hud(self, screen, player, prompt, message, objective):
        for i, (name, value, color) in enumerate((("Health", player.health, BLOOD),
                                                 ("Stamina", player.stamina, (60, 120, 80)))):
            y = 20 + i * 28
            screen.blit(self.small.render(name, True, BONE), (20, y))
            pygame.draw.rect(screen, (30, 24, 32), (110, y + 4, 200, 14))
            pygame.draw.rect(screen, color, (110, y + 4, int(value * 2), 14))
        goal = self.small.render(f"Objective: {objective}", True, GOLD)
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
