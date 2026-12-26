import asyncio
import math
import pygame
from .settings import *
from .world import GroundFloor
from .player import Player
from .camera import camera_offset
from .story import Story, DATA, lit
from .ui import UI
from . import save_manager, layout
from .ghost import Ghost

class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("The Forgotten House")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.SCALED)
        self.clock = pygame.time.Clock()
        self.ui, self.world = UI(), GroundFloor()
        self.background = self.world.render()
        self.veil = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self.state, self.back, self.selected = "menu", "menu", 0
        self.message, self.notice, self.running = "", "", True
        self.reset()

    def reset(self):
        self.ghost, self.hidden = Ghost(layout.blocked(), layout.PATROL), False
        self.flash = 0
        self.player, self.story = Player(*self.world.spawn), Story()
        self.message, self.light, self.timer, self.shadow, self.page = "", False, 0, 0, 0

    def labels(self):
        return {"menu": ["New Game", "Continue", "Settings", "Quit"],
                "pause": ["Resume", "Save", "Settings", "Main Menu"],
                "settings": ["Toggle Fullscreen", "Back"]}[self.state]

    def go(self, state):
        self.state, self.selected, self.notice = state, 0, ""

    def choose(self, label):
        if label == "New Game":
            self.reset()
            self.go("intro")
        elif label == "Continue":
            data = save_manager.load()
            if not data:
                self.notice = "No valid save found."
                return
            self.reset()
            self.story = Story(data["flags"], data["docs"])
            player = Player(data["x"], data["y"])
            if player.rect.collidelist(self.world.solids(self.story.flags)) < 0:
                self.player = player
            self.player.stamina = max(0, min(MAX_STAMINA, data["stamina"]))
            if self.world.in_basement(data["x"], data["y"]):   # safe checkpoint
                self.checkpoint()
            self.light = "flashlight" in self.story.flags and not self.story.dark
            self.go("play")
        elif label == "Settings":
            self.back = self.state
            self.go("settings")
        elif label == "Toggle Fullscreen":
            pygame.display.toggle_fullscreen()
        elif label == "Back":
            self.go(self.back)
        elif label == "Resume":
            self.go("play")
        elif label == "Save":
            ok = save_manager.save(self.player, self.story)
            self.notice = "Game saved." if ok else "Could not save."
        elif label == "Main Menu":
            self.go("menu")
        elif label == "Quit":
            self.running = False

    def interact(self):
        if self.flash:
            return
        if self.message:
            self.message = ""
            if self.story.ending:
                self.go("ending")
            return
        if self.hidden:
            self.hidden = False
            return
        thing = self.world.nearby(self.player.rect, self.story.flags)
        if thing:
            if thing.id == "cabinet" and "cabinet" not in self.story.flags:
                self.code = ""
                self.go("lock")
                return
            if thing.id == "wardrobe":
                # hiding in front of her does not work
                seen = self.ghost.state == "CHASING" and self.ghost.sees(self.tile())
                self.hidden = not seen
                if seen:
                    self.message = "She saw you. No use hiding."
                return
            powered = "power" in self.story.flags
            remembered = "first" in self.story.flags
            self.message = self.story.interact(thing.id)
            if thing.id == "first" and not remembered:
                self.message, self.flash = "", 10
            if thing.id == "attic" and "attic" in self.story.flags:
                self.player.pos.update(self.world.attic_arrival)
            elif thing.id == "down":
                self.player.pos.update(self.world.cellar_arrival)
            if thing.id == "passage" and "ch4done" in self.story.flags:
                self.player.pos.update(self.world.chamber_arrival)
                self.message += "  " + DATA["text"]["arrive"]
            elif thing.id == "back":
                self.player.pos.update(self.world.attic_arrival)
            if thing.id == "cellar" and "cellar" in self.story.flags:
                self.player.pos.update(self.world.cellar_arrival)
            elif thing.id == "up":
                self.player.pos.update(80 * TILE, 5 * TILE)
            if self.story.noise:
                self.story.noise = False
                if self.ghost.state == "DORMANT":
                    self.ghost.reset("PATROLLING")
                self.ghost.investigate((7, 6))
            if "power" in self.story.flags and not powered:
                self.ghost.reset("CHASING")
                self.ghost.goal = self.tile_cell()
            if thing.id == "library" and "complete" in self.story.flags:
                self.player.pos.update(self.world.arrival)
            if thing.id == "flashlight":
                self.light = True
            if self.story.ending == "escape":
                self.go("ending")

    def tile(self):
        x, y = self.player.rect.center
        return x / TILE - 0.5, y / TILE - 0.5 - layout.TOP

    def tile_cell(self):
        return tuple(round(v) for v in self.tile())

    def checkpoint(self):
        self.player.pos.update(self.world.cellar_arrival)
        self.hidden = False
        flags = self.story.flags
        self.ghost.reset("DORMANT" if "power" not in flags else
                         "PATROLLING" if "escaped" in flags else "CHASING")
        self.ghost.goal = self.tile_cell()

    def haunt(self, dt, running):
        if not self.world.in_basement(*self.player.rect.center):
            return
        flags, before = self.story.flags, self.ghost.state
        if running and self.ghost.state != "DORMANT":
            here = self.ghost.pos
            if math.dist(here, self.tile()) < 10:
                self.ghost.investigate(self.tile_cell())
        if self.ghost.update(dt, self.tile(), self.hidden):
            self.player.health -= 35
            if self.player.health <= 0:
                self.go("dead")
                return
            self.checkpoint()
            self.message = DATA["text"]["caught"]
        elif "power" in flags and self.ghost.state == "PATROLLING" and before != "PATROLLING":
            flags.add("escaped")

    def handle(self, event):
        key = event.key if event.type == pygame.KEYDOWN else None
        if event.type == pygame.QUIT:
            self.running = False
        elif self.state == "intro":
            if key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE):
                self.wake()
        elif self.state == "ending":
            if key in (pygame.K_RETURN, pygame.K_ESCAPE):
                self.go("menu")
        elif self.state == "dead":
            if key == pygame.K_RETURN:
                self.player.health, self.player.stamina = MAX_HEALTH, MAX_STAMINA
                self.checkpoint()
                self.go("play")
        elif self.state == "lock":
            if key == pygame.K_ESCAPE:
                self.go("play")
            elif key == pygame.K_BACKSPACE:
                self.code = self.code[:-1]
            elif key is not None and event.unicode in "0123456789" and event.unicode:
                self.code = (self.code + event.unicode)[:4]
            elif key in (pygame.K_RETURN, pygame.K_KP_ENTER) and len(self.code) == 4:
                if self.story.solve(self.code):
                    self.light = False
                    self.go("play")
                    self.message = DATA["text"]["solved"]
                else:
                    self.code, self.notice = "", DATA["text"]["wrong"]
        elif self.state == "journal":
            if key in (pygame.K_j, pygame.K_ESCAPE):
                self.go("play")
            elif key in (pygame.K_LEFT, pygame.K_RIGHT):
                self.page += 1 if key == pygame.K_RIGHT else -1
        elif self.state == "play":
            if key == pygame.K_ESCAPE:
                self.go("pause")
            elif key == pygame.K_e:
                self.interact()
            elif key == pygame.K_j:
                self.go("journal")
            elif key == pygame.K_f and "flashlight" in self.story.flags:
                self.light = not self.light
        else:
            labels = self.labels()
            if key in (pygame.K_UP, pygame.K_w):
                self.selected = (self.selected - 1) % len(labels)
            elif key in (pygame.K_DOWN, pygame.K_s):
                self.selected = (self.selected + 1) % len(labels)
            elif key in (pygame.K_RETURN, pygame.K_SPACE):
                self.choose(labels[self.selected])
            elif key == pygame.K_ESCAPE and self.state != "menu":
                self.go("play" if self.state == "pause" else self.back)
            elif event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
                for i, rect in enumerate(self.ui.buttons(labels)):
                    if rect.collidepoint(event.pos):
                        self.selected = i
                        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                            self.choose(labels[i])
                            return

    def wake(self):
        self.go("play")
        self.message = DATA["wake"]

    def update(self, dt):
        if self.state == "intro":
            self.timer += dt
            if self.timer >= 3.5 * len(DATA["cinematic"]):
                self.wake()
        if self.state != "play":
            return
        self.shadow = max(0, self.shadow - dt)
        if self.flash:
            self.flash = max(0, self.flash - dt)
            if not self.flash:
                self.message = DATA["text"]["first"]
            return
        if self.message:
            return
        k = pygame.key.get_pressed()
        direction = (k[pygame.K_d] - k[pygame.K_a], k[pygame.K_s] - k[pygame.K_w])
        sprint = k[pygame.K_LSHIFT] or k[pygame.K_RSHIFT]
        if not self.hidden:
            self.player.update(dt, direction, sprint, self.world.solids(self.story.flags))
        running = sprint and any(direction) and not self.hidden and not self.player.exhausted
        self.haunt(dt, running)
        if self.state != "play" or self.message:
            return
        if self.story.dark and self.light:
            (x, y), aim = self.beam()
            ox, oy = self.offset()
            target = (self.world.woman[0] - ox, self.world.woman[1] - oy)
            if lit((x, y), aim, target):
                self.story.flags.add("seen")
                self.message = DATA["text"]["woman"]
                return
        room = self.world.room_at(*self.player.rect.center)
        # wait until clear of the doorway so a slamming door cannot trap the player
        if self.player.rect.bottom < 19 * TILE:
            self.message = self.story.enter(room)
            if self.message and room == "corridor":
                self.shadow = 2

    def offset(self):
        x, y = self.player.rect.center
        left = top = 0
        w, h = self.world.library, 48 * TILE
        if self.world.in_basement(x, y):
            top, w, h = self.world.basement, layout.COLS * TILE, layout.ROWS * TILE
        elif x >= self.world.library:
            left, w, h = self.world.library, 40 * TILE, 23 * TILE
            if y >= self.world.basement:
                top = self.world.basement
            elif y >= self.world.attic_top:
                top = self.world.attic_top
        ox, oy = camera_offset((x - left, y - top), w, h)
        return left + ox, top + oy

    def beam(self):
        """Screen position of the light and the angle towards the mouse."""
        ox, oy = self.offset()
        x, y = self.player.rect.centerx - ox, self.player.rect.centery - oy - 20
        mx, my = pygame.mouse.get_pos()
        return (x, y), math.atan2(my - y, mx - x)

    def draw_play(self):
        flags = self.story.flags
        ox, oy = self.offset()
        self.screen.blit(self.background, (-ox, -oy))
        self.world.draw_things(self.screen, (ox, oy), flags)
        if self.shadow:
            x = 23 * TILE - ox + int((1 - self.shadow) * 100)
            pygame.draw.ellipse(self.screen, (0, 0, 0), (x, 4 * TILE - oy, 30, 90))
        if self.story.dark:
            wx, wy = self.world.woman[0] - ox, self.world.woman[1] - oy
            pygame.draw.polygon(self.screen, (150, 148, 140), [(wx, wy - 30), (wx - 22, wy + 45), (wx + 22, wy + 45)])
            pygame.draw.circle(self.screen, (200, 196, 186), (wx, wy - 34), 11)
            pygame.draw.circle(self.screen, (20, 14, 14), (wx, wy - 32), 6)
        if self.world.attic_top <= self.player.rect.y < self.world.basement and self.player.rect.x >= self.world.library:
            for t in self.world.things:
                if t.id.startswith("pt"):
                    self.ui.text(self.screen, self.story.order[int(t.id[2])], self.ui.small, BONE,
                                 (t.rect.centerx - ox, t.rect.bottom - oy + 14 + 18 * (int(t.id[2]) % 2)))
        near = 0
        if self.ghost.state != "DORMANT" and self.world.in_basement(*self.player.rect.center):
            gx = int((self.ghost.pos[0] + 0.5) * TILE) - ox
            gy = int((self.ghost.pos[1] + 0.5 + layout.TOP) * TILE) - oy
            pygame.draw.polygon(self.screen, (180, 174, 168), [(gx, gy - 34), (gx - 18, gy + 16), (gx + 18, gy + 16)])
            chasing = self.ghost.state == "CHASING"
            pygame.draw.circle(self.screen, INK if chasing else (200, 190, 180), (gx, gy - 38), 11)
            near = max(0, 1 - math.dist(self.ghost.pos, self.tile()) / 10)
        if not self.hidden:
            self.player.draw(self.screen, (ox, oy))
        x, y = self.player.rect.centerx - ox, self.player.rect.centery - oy - 20
        self.veil.fill((3, 2, 8, 250 if self.story.dark else 225))
        pygame.draw.circle(self.veil, (3, 2, 8, 130), (x, y), 110)
        if self.light:
            aim = self.beam()[1]
            for spread, alpha in ((30, 100), (22, 40)):
                points = [(x, y)] + [(x + 250 * math.cos(aim + math.radians(a)),
                                      y + 250 * math.sin(aim + math.radians(a)))
                                     for a in range(-spread, spread + 1, spread // 2)]
                pygame.draw.polygon(self.veil, (30, 22, 8, alpha), points)
        if self.flash:   # 1972: warm and whole, then it collapses
            self.veil.fill((255, 196, 110, 60))
            if self.flash < 2:
                self.veil.fill((0, 0, 0, int(255 * (1 - self.flash / 2))))
            self.screen.blit(self.veil, (0, 0))
            if self.flash >= 2:
                line = DATA["voices"][min(3, int((10 - self.flash) // 2))]
                self.ui.text(self.screen, line, self.ui.font, BONE, (WIDTH // 2, 660))
            return
        self.screen.blit(self.veil, (0, 0))
        if near:   # red edge grows as she closes in
            pygame.draw.rect(self.screen, (int(200 * near), 0, 0), (0, 0, WIDTH, HEIGHT), 2 + int(22 * near))
        thing = self.world.nearby(self.player.rect, flags)
        self.ui.hud(self.screen, self.player, "[E] Leave hiding" if self.hidden else f"[E] {thing.name}" if thing else "",
                    self.message, self.story.objective)

    def draw(self):
        self.screen.fill(INK)
        center = WIDTH // 2
        if self.state == "play":
            self.draw_play()
        elif self.state == "ending":
            title, body, last = DATA["endings"][self.story.ending]
            if self.story.ending == "truth":
                self.screen.fill((92, 56, 48))
                pygame.draw.circle(self.screen, (230, 170, 100), (1080, 120), 60)
            self.ui.text(self.screen, title, self.ui.title, BONE, (center, 140))
            self.ui.paragraph(self.screen, body, 270)
            self.ui.paragraph(self.screen, last, 510)
            self.ui.text(self.screen, "Enter: main menu", self.ui.small, GOLD, (center, 670))
        elif self.state == "dead":
            self.ui.text(self.screen, "SHE REMEMBERS YOU", self.ui.title, BLOOD, (center, 300))
            self.ui.text(self.screen, "Enter: try again", self.ui.font, BONE, (center, 420))
        elif self.state == "lock":
            shown = " ".join(self.code.ljust(4, "_"))
            self.ui.text(self.screen, "LOCKED CABINET", self.ui.title, BONE, (center, 180))
            self.ui.text(self.screen, shown, self.ui.title, GOLD, (center, 340))
            self.ui.paragraph(self.screen, self.notice, 440)
            self.ui.text(self.screen, "Type 4 digits, Enter to try, Esc to step back", self.ui.small, BONE, (center, 640))
        elif self.state == "intro":
            i = min(int(self.timer // 3.5), len(DATA["cinematic"]) - 1)
            fade = min(1, (self.timer % 3.5), 3.5 - self.timer % 3.5)
            color = [int(c * max(0, fade)) for c in BONE]
            self.ui.text(self.screen, DATA["cinematic"][i], self.ui.font, color, (center, 360))
            self.ui.text(self.screen, "Enter to skip", self.ui.small, GOLD, (center, 680))
        elif self.state == "journal":
            docs = self.story.docs
            self.ui.text(self.screen, "JOURNAL", self.ui.title, BONE, (center, 90))
            self.ui.text(self.screen, self.story.objective, self.ui.small, GOLD, (center, 160))
            body = "Nothing recorded yet."
            if docs:
                ident = docs[self.page % len(docs)]
                self.ui.text(self.screen, DATA["documents"][ident], self.ui.font, GOLD, (center, 220))
                body = DATA["text"][ident]
            self.ui.paragraph(self.screen, body, 270)
            self.ui.text(self.screen, "Left/Right: pages   J: close", self.ui.small, BONE, (center, 680))
        else:
            headings = {"menu": "THE FORGOTTEN HOUSE", "pause": "PAUSED", "settings": "SETTINGS"}
            subtitle = self.notice or ("Some doors were never meant to be opened."
                                       if self.state == "menu" else "")
            self.ui.menu(self.screen, headings[self.state], subtitle, self.labels(), self.selected)
        pygame.display.flip()

    async def run(self):
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000, 0.05)
            for event in pygame.event.get():
                self.handle(event)
            self.update(dt)
            self.draw()
            await asyncio.sleep(0)
        pygame.quit()
