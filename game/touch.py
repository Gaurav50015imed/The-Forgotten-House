"""On-screen controls for phones and tablets. They appear after the first touch."""
import pygame

from .settings import WIDTH, HEIGHT, BONE, BLOOD

BUTTONS = {  # name: (x, y, radius)
    "E": (1140, 560, 82), "RUN": (975, 630, 68), "F": (1185, 405, 56),
    "J": (1085, 100, 44), "II": (1190, 100, 44),
}


def rect(x, y, w=110, h=64):
    return pygame.Rect(x - w // 2, y - h // 2, w, h)


# cabinet keypad ("<" deletes, "OK" enters) and journal buttons
KEYPAD = {label: rect(520 + 120 * (i % 3), 300 + 76 * (i // 3))
          for i, label in enumerate(["1", "2", "3", "4", "5", "6", "7", "8", "9", "<", "0", "OK"])}
KEYPAD["Back"] = rect(640, 620, 200)
JOURNAL = {"<": rect(250, 630), "Close": rect(640, 630, 200), ">": rect(1030, 630)}


class Touch:
    def __init__(self):
        self.active = False
        self.layer = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self.release_all()

    def release_all(self):
        self.stick = None       # [finger, start, current]
        self.runner = None      # finger holding RUN

    def down(self, finger, pos):
        """Returns the name of a tapped button, if any."""
        for name, (x, y, radius) in BUTTONS.items():
            if (pos[0] - x) ** 2 + (pos[1] - y) ** 2 <= radius ** 2:
                if name == "RUN":
                    self.runner = finger
                return name
        if pos[0] < WIDTH // 2:     # the stick starts wherever the thumb lands
            self.stick = [finger, pos, pos]
        return None

    def move(self, finger, pos):
        if self.stick and self.stick[0] == finger:
            self.stick[2] = pos

    def up(self, finger):
        if self.stick and self.stick[0] == finger:
            self.stick = None
        if self.runner == finger:
            self.runner = None

    def direction(self):
        if not self.stick:
            return (0, 0)
        _, start, now = self.stick
        dx, dy = now[0] - start[0], now[1] - start[1]
        return (dx, dy) if dx * dx + dy * dy > 18 ** 2 else (0, 0)

    def draw(self, screen, ui):
        layer = self.layer
        layer.fill((0, 0, 0, 0))
        start = self.stick[1] if self.stick else (170, 560)
        now = self.stick[2] if self.stick else start
        knob = (start[0] + max(-70, min(70, now[0] - start[0])),
                start[1] + max(-70, min(70, now[1] - start[1])))
        pygame.draw.circle(layer, (214, 204, 184, 45), start, 112)
        pygame.draw.circle(layer, (214, 204, 184, 130), knob, 48)
        for x, y, radius in BUTTONS.values():
            pygame.draw.circle(layer, (60, 10, 16, 150), (x, y), radius)
            pygame.draw.circle(layer, (214, 204, 184, 170), (x, y), radius, 2)
        screen.blit(layer, (0, 0))
        for name, (x, y, _) in BUTTONS.items():
            ui.text(screen, name, ui.font, BONE, (x, y))


def draw_buttons(screen, ui, buttons):
    for label, area in buttons.items():
        pygame.draw.rect(screen, BLOOD, area, border_radius=8)
        pygame.draw.rect(screen, BONE, area, 2, border_radius=8)
        ui.text(screen, label, ui.font, BONE, area.center)
