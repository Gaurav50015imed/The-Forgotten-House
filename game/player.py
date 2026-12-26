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
        walk = int(self.anim) % 2 * 3 if self.moving else 0
        box = pygame.draw.rect
        pygame.draw.ellipse(screen, (8, 5, 6), (x - 16, y - 6, 32, 10))

        # Boots and trousers remain visible below the coat.
        left_leg = pygame.Rect(x - 8, y - 17 - walk, 7, 14 + walk)
        right_leg = pygame.Rect(x + 1, y - 17 + walk, 7, 14 - walk)
        box(screen, (42, 44, 52), left_leg, border_radius=2)
        box(screen, (42, 44, 52), right_leg, border_radius=2)
        pygame.draw.ellipse(screen, (24, 23, 28), (left_leg.x - 1, y - 6 - walk, 9, 5))
        pygame.draw.ellipse(screen, (24, 23, 28), (right_leg.x - 1, y - 6 + walk, 9, 5))

        # Dark blue-gray travel coat, high collar, shoulder seams, and belt.
        coat = pygame.Rect(x - 11, y - 36, 22, 23)
        box(screen, (41, 52, 65), coat, border_radius=4)
        box(screen, (67, 81, 92), (x - 10, y - 35, 20, 5), border_radius=2)
        pygame.draw.line(screen, (25, 34, 44), (x, y - 30), (x, y - 15), 2)
        pygame.draw.line(screen, (113, 103, 82), (x - 9, y - 16), (x + 9, y - 16), 2)
        pygame.draw.circle(screen, (190, 156, 98), (x, y - 25), 1)
        pygame.draw.circle(screen, (190, 156, 98), (x, y - 20), 1)

        # Arms and gloved hands change side slightly while walking.
        arm_swing = walk if self.facing.y >= 0 else -walk
        pygame.draw.line(screen, (37, 47, 59), (x - 9, y - 32), (x - 13, y - 20 + arm_swing), 5)
        pygame.draw.line(screen, (37, 47, 59), (x + 9, y - 32), (x + 13, y - 20 - arm_swing), 5)
        pygame.draw.circle(screen, (164, 126, 99), (x - 13, y - 19 + arm_swing), 3)
        pygame.draw.circle(screen, (164, 126, 99), (x + 13, y - 19 - arm_swing), 3)

        # Head, swept dark hair, and a small face that turns with movement.
        head = pygame.Rect(x - 8, y - 49, 16, 16)
        pygame.draw.ellipse(screen, (181, 143, 111), head)
        box(screen, (39, 29, 27), (x - 9, y - 50, 18, 7), border_radius=4)
        box(screen, (39, 29, 27), (x - 8, y - 46, 4, 5))
        if self.facing.y < 0 and abs(self.facing.y) >= abs(self.facing.x):
            box(screen, (39, 29, 27), (x - 8, y - 43, 16, 8))
        else:
            look = round(self.facing.x * 3)
            pygame.draw.circle(screen, (29, 24, 25), (x - 4 + look, y - 41), 1)
            pygame.draw.circle(screen, (29, 24, 25), (x + 3 + look, y - 41), 1)
            pygame.draw.line(screen, (100, 63, 53), (x - 2 + look, y - 36),
                             (x + 2 + look, y - 36), 1)
