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
        self.joystick = pygame.Surface((228, 228), pygame.SRCALPHA)
        pygame.draw.circle(self.joystick, (214, 204, 184, 45), (114, 114), 112)
        self.knob = pygame.Surface((100, 100), pygame.SRCALPHA)
        pygame.draw.circle(self.knob, (214, 204, 184, 130), (50, 50), 48)
        self.button_art = {}
        for name, (x, y, radius) in BUTTONS.items():
            size = radius * 2 + 4
            art = pygame.Surface((size, size), pygame.SRCALPHA)
            center = (size // 2, size // 2)
            pygame.draw.circle(art, (60, 10, 16, 150), center, radius)
            pygame.draw.circle(art, (214, 204, 184, 170), center, radius, 2)
            self.button_art[name] = art
        self._label_font = None
        self._labels = {}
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
        start = self.stick[1] if self.stick else (170, 560)
        now = self.stick[2] if self.stick else start
        knob = (start[0] + max(-70, min(70, now[0] - start[0])),
                start[1] + max(-70, min(70, now[1] - start[1])))
        screen.blit(self.joystick, (start[0] - 114, start[1] - 114))
        screen.blit(self.knob, (knob[0] - 50, knob[1] - 50))
        if self._label_font is not ui.font:
            self._label_font = ui.font
            self._labels = {name: ui.font.render(name, True, BONE) for name in BUTTONS}
        for name, (x, y, _) in BUTTONS.items():
            art = self.button_art[name]
            screen.blit(art, (x - art.get_width() // 2, y - art.get_height() // 2))
            screen.blit(self._labels[name], self._labels[name].get_rect(center=(x, y)))


def draw_buttons(screen, ui, buttons):
    for label, area in buttons.items():
        pygame.draw.rect(screen, BLOOD, area, border_radius=8)
        pygame.draw.rect(screen, BONE, area, 2, border_radius=8)
        ui.text(screen, label, ui.font, BONE, area.center)
