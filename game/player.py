import pygame
from .settings import *

class Player:
    W, H = 22, 18   # collision box at the feet

    def __init__(self, x, y):
        self.pos = pygame.Vector2(x, y)
        self.health, self.stamina = MAX_HEALTH, MAX_STAMINA
        self.facing = pygame.Vector2(0, -1)
        self.anim, self.moving, self.exhausted = 0.0, False, False

    @property
    def rect(self):
        return pygame.Rect(round(self.pos.x), round(self.pos.y), self.W, self.H)

    def update(self, dt, direction, sprint, solids):
        move = pygame.Vector2(direction)
        self.moving = move.length_squared() > 0
        if self.exhausted and self.stamina >= 25:
            self.exhausted = False
        running = sprint and self.moving and not self.exhausted
        if running:
            self.stamina = max(0, self.stamina - STAMINA_DRAIN * dt)
            self.exhausted = self.stamina == 0
        else:
            self.stamina = min(MAX_STAMINA, self.stamina + STAMINA_REGEN * dt)
        if not self.moving:
            return
        move.normalize_ip()
        self.facing = pygame.Vector2(move)
        speed = SPRINT_SPEED if running else WALK_SPEED
        self.anim += dt * speed / 20
        for axis in (0, 1):
            step = move[axis] * speed * dt
            self.pos[axis] += step
            box = self.rect
            for wall in solids:
                if box.colliderect(wall) and step:
                    if axis == 0:
                        self.pos.x = wall.left - self.W if step > 0 else wall.right
                    else:
                        self.pos.y = wall.top - self.H if step > 0 else wall.bottom
                    box = self.rect

    def draw(self, screen, offset):
        x, y = self.rect.move(-offset[0], -offset[1]).midbottom
        step = int(self.anim) % 2 * 4 if self.moving else 0
        box = pygame.draw.rect
        pygame.draw.ellipse(screen, (8, 5, 6), (x - 15, y - 6, 30, 10))
        box(screen, (32, 30, 44), (x - 9, y - 12, 7, 12 - step))
        box(screen, (32, 30, 44), (x + 2, y - 12, 7, 8 + step))
        box(screen, (74, 88, 104), (x - 11, y - 30, 22, 20))
        box(screen, (188, 150, 122), (x - 8, y - 45, 16, 15))
        box(screen, (48, 30, 24), (x - 10, y - 48, 20, 7))
        if self.facing.y < 0 and abs(self.facing.y) >= abs(self.facing.x):
            box(screen, (48, 30, 24), (x - 9, y - 43, 18, 11))
        else:
            look = round(self.facing.x * 3)
            box(screen, INK, (x - 5 + look, y - 38, 3, 3))
            box(screen, INK, (x + 2 + look, y - 38, 3, 3))
