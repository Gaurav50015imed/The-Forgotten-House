"""The main loop: screens, input, updating and drawing."""
import asyncio
import math
import pygame
import random
import sys
from .settings import *
from .world import GroundFloor
from .player import Player
from .camera import camera_offset
from .story import Story, DATA, lit
from .ui import UI
from .touch import Touch, KEYPAD, JOURNAL, draw_buttons
from . import save_manager, layout, scares
from .ghost import Ghost, DAMAGE, BURN_TIME
from . import gfx

class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("The Forgotten House")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.SCALED)
        self.clock = pygame.time.Clock()
        self.ui, self.world = UI(), GroundFloor()
        self.maps = gfx.build_maps(self.world)
        self.background = self.world.render(self.maps.albedo).convert()
        self.lighting = gfx.Lighting(*self.maps.normals())
        self.bloom = gfx.Bloom()
        self.lamps = gfx.place_lamps(self.world)
        self.maps = None          # free the large arrays
        self.has_save = save_manager.load() is not None
        self.veil = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self.state, self.back, self.selected = "menu", "menu", 0
        self.message, self.notice, self.running = "", "", True
        self.scares_on = True
        self.touch = Touch()
        self.screech = scares.make_screech()
        self.reset()

    def reset(self):
        self.ghost, self.hidden = Ghost(), False
        self.ghost_area, self.hurt = None, 0
        self._blocked_from, self._blocked = None, set()
        self.flash = 0
        self.scare, self.scare_style = 0, "mother"
        self.player, self.story = Player(*self.world.spawn), Story()
        self.message, self.light, self.timer, self.shadow, self.page = "", False, 0, 0, 0

    def labels(self):
        quit_button = [] if sys.platform == "emscripten" else ["Quit"]
        return {"menu": ["New Game", "Continue", "Settings"] + quit_button,
                "pause": ["Resume", "Save", "Settings", "Main Menu"],
                "settings": ["Toggle Fullscreen",
                             f"Jumpscares: {'On' if self.scares_on else 'Off'}", "Back"]}[self.state]

    def go(self, state):
        """Switch to another screen."""
        self.touch.release_all()
        self.state, self.selected, self.notice = state, 0, ""
        if state == "menu":
            self.has_save = save_manager.load() is not None

    def choose(self, label):
        """Run a menu button."""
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
            self.toggle_fullscreen()
        elif label.startswith("Jumpscares"):
            self.scares_on = not self.scares_on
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

    def toggle_fullscreen(self):
        """Use the browser fullscreen API on web; SDL fullscreen on desktop."""
        try:
            if sys.platform == "emscripten":
                from js import document

                if document.fullscreenElement:
                    document.exitFullscreen()
                else:
                    document.documentElement.requestFullscreen()
            else:
                pygame.display.toggle_fullscreen()
            self.notice = ""
        except Exception:
            self.notice = "Fullscreen is unavailable in this browser or window."

    def interact(self):
        """Handle a press of E."""
        if self.flash:
            return
        if self.message:            # first close whatever is being read
            self.message = ""
            if self.story.ending:
                self.go("ending")
            return
        if self.hidden:
            self.hidden = False
            return

        thing = self.world.nearby(self.player.rect, self.story.flags)
        if not thing:
            return
        if thing.id == "cabinet" and "cabinet" not in self.story.flags:
            self.code = ""
            self.go("lock")
        elif thing.id == "wardrobe":
            self.hide()
        else:
            self.use(thing.id)

    def finger(self, event):
        # Desktop trackpads also send finger events, with meaningless positions.
        # Only the browser build needs them; desktop touchscreens act as a mouse.
        if sys.platform != "emscripten":
            return
        self.touch.active = True
        pos = (int(event.x * WIDTH), int(event.y * HEIGHT))
        if event.type == pygame.FINGERUP:
            self.touch.up(event.finger_id)
        elif event.type == pygame.FINGERMOTION:
            self.touch.move(event.finger_id, pos)
        elif self.scare:
            return
        elif self.state != "play":
            self.tap(pos)
        elif self.message:              # tap anywhere to close text
            self.press(pygame.K_e)
        else:
            keys = {"E": pygame.K_e, "F": pygame.K_f, "J": pygame.K_j, "II": pygame.K_ESCAPE}
            name = self.touch.down(event.finger_id, pos)
            if name in keys:
                self.press(keys[name])

    def press(self, key, character=""):
        """Act as if a key had been pressed."""
        self.handle(pygame.event.Event(pygame.KEYDOWN, key=key, unicode=character))

    def tap(self, pos):
        """A tap or click on a screen other than the game itself."""
        if self.state == "intro":
            self.wake()
        elif self.state in ("dead", "ending"):
            self.press(pygame.K_RETURN)
        elif self.state == "lock":
            keys = {"<": pygame.K_BACKSPACE, "OK": pygame.K_RETURN, "Back": pygame.K_ESCAPE}
            for label, area in KEYPAD.items():
                if area.collidepoint(pos):
                    self.press(keys.get(label, 0), "" if label in keys else label)
        elif self.state == "journal":
            keys = {"<": pygame.K_LEFT, "Close": pygame.K_ESCAPE, ">": pygame.K_RIGHT}
            for label, area in JOURNAL.items():
                if area.collidepoint(pos):
                    self.press(keys[label])
        else:
            labels = self.labels()
            for label, area in zip(labels, self.ui.buttons(labels)):
                if area.collidepoint(pos):
                    self.choose(label)
                    return

    def jumpscare(self, style="caught"):
        if not self.scares_on:
            return
        self.scare = scares.DURATION
        self.scare_style = style
        if self.screech:
            self.screech.play()

    def hide(self):
        # Hiding in front of her does not work
        seen = self.ghost.active and math.dist(self.ghost.pos, self.tile()) < 3
        self.hidden = not seen
        if seen:
            self.message = "She saw you. No use hiding."

    def use(self, ident):
        """Use an object, then apply whatever that changes in the world."""
        had_power = "power" in self.story.flags
        had_photo = "first" in self.story.flags
        self.message = self.story.interact(ident)
        scare_style = None

        if ident == "first" and not had_photo:
            self.message, self.flash = "", 10       # memory of 1972
        if ident in scares.TRIGGERS and f"scared_{ident}" not in self.story.flags:
            self.story.flags.add(f"scared_{ident}")
            scare_style = scares.STYLES[ident]
        if ident == "flashlight":
            self.light = True

        self.travel(ident)
        self.disturb_ghost(had_power)

        if scare_style:
            self.jumpscare(scare_style)

        if self.story.ending == "escape":
            self.go("ending")

    def travel(self, ident):
        """Move the player when they go through a door or up stairs."""
        flags, world, position = self.story.flags, self.world, self.player.pos
        if ident == "library" and "complete" in flags:
            position.update(world.arrival)
        elif ident == "cellar" and "cellar" in flags:
            position.update(world.cellar_arrival)
        elif ident == "up":
            position.update(80 * TILE, 5 * TILE)
        elif ident == "attic" and "attic" in flags:
            position.update(world.attic_arrival)
        elif ident == "down":
            position.update(world.cellar_arrival)
        elif ident == "passage" and "ch4done" in flags:
            position.update(world.chamber_arrival)
            self.message += "  " + DATA["text"]["arrive"]
        elif ident == "back":
            position.update(world.attic_arrival)

    def disturb_ghost(self, had_power):
        """A loud bang, or the generator starting, brings her at once."""
        loud = self.story.noise or ("power" in self.story.flags and not had_power)
        self.story.noise = False
        if loud and not self.ghost.active:
            self.ghost.wait = min(self.ghost.wait, 0.5)

    def tile(self):
        x, y = self.player.rect.center
        return x / TILE - 0.5, y / TILE - 0.5

    def checkpoint(self):
        """Put the player somewhere safe in the basement."""
        self.player.pos.update(self.world.cellar_arrival)
        self.hidden = False
        self.ghost.despawn(6.0)

    def area(self):
        """Which separate map the player is in, as tile bounds."""
        x, y = self.player.rect.center
        if x < self.world.library:
            if self.world.in_basement(x, y):
                return (0, layout.TOP, layout.COLS, layout.TOP + layout.ROWS)
            return (0, 0, 46, layout.TOP)
        if y >= self.world.basement:
            return (46, layout.TOP, 86, layout.TOP + layout.ROWS)
        if y >= self.world.attic_top:
            return (46, layout.ATTIC_TOP, 86, layout.TOP - 1)
        return (46, 0, 86, 23)

    def blocked_tiles(self):
        solids = self.world.solids(self.story.flags)
        if solids is not self._blocked_from:
            self._blocked_from = solids
            self._blocked = {(x, y) for r in solids
                             for x in range(r.left // TILE, (r.right - 1) // TILE + 1)
                             for y in range(r.top // TILE, (r.bottom - 1) // TILE + 1)}
        return self._blocked

    def ghost_point(self):
        """Her centre in world pixels."""
        return ((self.ghost.pos[0] + 0.5) * TILE, (self.ghost.pos[1] + 0.5) * TILE)

    def ghost_lit(self):
        if not (self.light and self.ghost.active):
            return False
        source, aim = self.beam()
        ox, oy = self.offset()
        x, y = self.ghost_point()
        return (lit(source, aim, (x - ox, y - oy - 18), reach=260, half=30)
                and self.line_clear(self.player.rect.center, (x, y)))

    def haunt(self, dt):
        """Let the ghost take her turn."""
        self.hurt = max(0, self.hurt - dt)
        if "flashlight" not in self.story.flags:   # no way to fight back yet
            return
        area = self.area()
        if area != self.ghost_area:                # player used a door or stairs
            self.ghost_area = area
            self.ghost.despawn(4.0)
        result = self.ghost.update(dt, self.tile(), self.blocked_tiles(), area,
                                   self.ghost_lit(), self.hidden)
        if result == "hit":
            self.player.health = max(0, self.player.health - DAMAGE)
            self.hurt = 0.6
            self.jumpscare("caught")
            if self.player.health <= 0:
                self.go("dead")
        elif result in ("killed", "lost") and "power" in self.story.flags:
            self.story.flags.add("escaped")        # the story carries on

    def line_clear(self, start, end):
        """True if no wall stands between two world points."""
        return not any(wall.clipline(start, end) for wall in self.world.walls)

    def handle(self, event):
        """Keyboard and mouse input, depending on the screen."""
        if event.type == pygame.QUIT:
            self.running = False
            return
        if event.type in (pygame.FINGERDOWN, pygame.FINGERMOTION, pygame.FINGERUP):
            self.finger(event)
            return
        if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEMOTION):
            if not getattr(event, "touch", False):
                self.touch.active = False       # a real mouse: aim with it again
            elif self.touch.active:
                return                          # synthetic copy of a finger tap
        if self.scare:
            return
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                if self.state == "play":
                    if self.message:
                        self.press(pygame.K_e)
                    else:
                        self.interact()
                elif self.state == "intro":
                    self.wake()
                elif self.state in ("dead", "ending", "lock", "journal",
                                    "menu", "pause", "settings"):
                    self.tap(event.pos)
                return
            if event.button == 3 and self.state == "play":
                if "flashlight" in self.story.flags:
                    self.light = not self.light
                return
        key = event.key if event.type == pygame.KEYDOWN else None
        if self.state == "intro":
            if key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE):
                self.wake()
        elif self.state == "ending":
            if key in (pygame.K_RETURN, pygame.K_ESCAPE):
                self.go("menu")
        elif self.state == "dead":
            if key == pygame.K_RETURN:
                self.player.health, self.player.stamina = MAX_HEALTH, MAX_STAMINA
                if self.world.in_basement(*self.player.rect.center):
                    self.checkpoint()
                self.ghost.despawn(8.0)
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
        """Advance the game by dt seconds."""
        if self.scare:          # everything holds still
            self.scare = max(0, self.scare - dt)
            return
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
        if self.touch.active and not any(direction):
            direction = self.touch.direction()
        sprint = sprint or self.touch.runner is not None
        if not self.hidden:
            solids = self.world.solids(self.story.flags) if any(direction) else ()
            self.player.update(dt, direction, sprint, solids)
        self.haunt(dt)
        if self.state != "play" or self.scare:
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
        """Camera position, kept inside the current area."""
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
        if self.touch.active:       # the torch points where you walk
            return (x, y), math.atan2(self.player.facing.y, self.player.facing.x)
        mx, my = pygame.mouse.get_pos()
        return (x, y), math.atan2(my - y, mx - x)

    def draw_play(self):
        """World, then per-pixel light, then glowing things and bloom, then HUD."""
        flags = self.story.flags
        offset = self.offset()
        ox, oy = offset
        ticks = pygame.time.get_ticks() / 1000
        self.screen.blit(self.background, (-ox, -oy))
        self.world.draw_things(self.screen, offset, flags)
        self.draw_apparitions(offset)
        if not self.hidden:
            self.player.draw(self.screen, offset)

        self.bloom.clear()
        px, py = self.player.rect.centerx - ox, self.player.rect.centery - oy - 20
        dark = self.story.dark
        self.lighting.begin(offset, (0.07, 0.07, 0.11) if dark else (0.25, 0.24, 0.31))
        self.lighting.add((px, py + 20), 150, (0.45, 0.42, 0.45))
        lamps = []
        for i, (lx, ly) in enumerate(self.lamps):
            x, y = lx - ox, ly - oy
            if not dark and -140 < x < WIDTH + 140 and -140 < y < HEIGHT + 140:
                flicker = 0.9 + 0.1 * math.sin(ticks * 11 + i * 2.3)
                self.lighting.add((x, y + 8), 150, (0.9 * flicker, 0.55 * flicker, 0.22 * flicker))
                lamps.append((x, y))
        if self.light:
            aim = self.beam()[1]
            self.lighting.add((px, py), 320, (1.5, 1.35, 1.05), aim)
            lens = (px + int(14 * math.cos(aim)), py + 6 + int(14 * math.sin(aim)))
        self.lighting.apply(self.screen)

        for x, y in lamps:
            pygame.draw.rect(self.screen, (210, 196, 160), (x - 2, y, 5, 9))
            pygame.draw.circle(self.screen, (255, 214, 130), (x, y - 3), 3)
            self.bloom.circle((255, 150, 50), (x, y - 3), 10)
        for thing in self.world.visible(flags):       # pick-ups glint
            if not thing.solid:
                x, y = thing.rect.centerx - ox, thing.rect.centery - oy
                pulse = int(70 + 40 * math.sin(ticks * 3 + thing.rect.x))
                self.bloom.circle((pulse, pulse * 3 // 4, pulse // 4), (x, y), 14)
            elif thing.id == "generator" and "power" in flags:
                self.bloom.circle((60, 255, 120), (thing.rect.centerx - ox,
                                                   thing.rect.y - oy + 8), 16)
        if self.light and not self.hidden:
            pygame.draw.circle(self.screen, (255, 244, 200), lens, 3)
            self.bloom.circle((255, 225, 150), lens, 16)
        near = self.draw_ghost(offset)
        self.bloom.apply(self.screen)
        self.draw_portrait_labels(offset)

        if self.flash:
            self.draw_memory()
            return
        danger = max(near, self.hurt / 0.6)
        if danger:   # red edge grows as she closes in
            pygame.draw.rect(self.screen, (int(200 * danger), 0, 0),
                             (0, 0, WIDTH, HEIGHT), 2 + int(22 * danger))

        thing = self.world.nearby(self.player.rect, flags)
        if self.hidden:
            prompt = "[E] Leave hiding"
        else:
            prompt = f"[E] {thing.name}" if thing else ""
        self.ui.hud(self.screen, self.player, prompt, self.message, self.story.objective)
        if self.touch.active and not self.message:
            self.touch.draw(self.screen, self.ui)

    def draw_apparitions(self, offset):
        ox, oy = offset
        if self.shadow:                 # the figure crossing the corridor
            x = 23 * TILE - ox + int((1 - self.shadow) * 100)
            pygame.draw.ellipse(self.screen, (0, 0, 0), (x, 4 * TILE - oy, 30, 90))
        if self.story.dark:             # the woman in the library
            x, y = self.world.woman[0] - ox, self.world.woman[1] - oy
            dress = [(x, y - 30), (x - 22, y + 45), (x + 22, y + 45)]
            pygame.draw.polygon(self.screen, (150, 148, 140), dress)
            pygame.draw.circle(self.screen, (200, 196, 186), (x, y - 34), 11)
            pygame.draw.circle(self.screen, (20, 14, 14), (x, y - 32), 6)

    def draw_portrait_labels(self, offset):
        x, y = self.player.rect.x, self.player.rect.y
        in_attic = x >= self.world.library and self.world.attic_top <= y < self.world.basement
        if not in_attic:
            return
        for thing in self.world.things:
            if thing.id.startswith("pt"):
                slot = int(thing.id[2])
                # every other label sits lower so they don't overlap
                position = (thing.rect.centerx - offset[0],
                            thing.rect.bottom - offset[1] + 14 + 18 * (slot % 2))
                self.ui.text(self.screen, self.story.order[slot], self.ui.small, BONE, position)

    def draw_ghost(self, offset):
        """Draw her if she is about. Returns how close she is, from 0 to 1."""
        if not self.ghost.active:
            return 0
        wx, wy = self.ghost_point()
        x, y = round(wx - offset[0]), round(wy - offset[1])
        y += round(math.sin(pygame.time.get_ticks() / 190) * 4)
        burn = self.ghost.burn / BURN_TIME
        body = pygame.Surface((80, 110), pygame.SRCALPHA)
        robe = [(40, 22), (20, 46), (11, 98), (24, 90), (32, 103), (40, 90),
                (49, 103), (57, 90), (69, 98), (60, 46)]
        tint = (150 + int(100 * burn), 180 - int(70 * burn), 180 - int(120 * burn), 190)
        pygame.draw.polygon(body, tint, robe)
        pygame.draw.ellipse(body, (205, 212, 198, 230), (25, 0, 30, 36))
        pygame.draw.ellipse(body, (18, 20, 24), (31, 12, 7, 9))
        pygame.draw.ellipse(body, (18, 20, 24), (43, 12, 7, 9))
        pygame.draw.ellipse(body, (60, 10, 18), (36, 24, 9, 8))
        self.screen.blit(body, (x - 40, y - 72))
        self.bloom.circle((30, 70, 75), (x, y - 25), 56)
        for side in (-6, 6):
            self.bloom.circle((255, 30, 30), (x + side, y - 56), 8)
            pygame.draw.circle(self.screen, (255, 70, 60), (x + side, y - 56), 2)
        if burn:
            self.bloom.circle((int(255 * burn), int(150 * burn), 0), (x, y - 30), 70)
            pygame.draw.rect(self.screen, (30, 20, 20), (x - 30, y - 86, 60, 6))
            pygame.draw.rect(self.screen, (255, 180, 60), (x - 30, y - 86, int(60 * burn), 6))
        return max(0, 1 - math.dist(self.ghost.pos, self.tile()) / 10)

    def draw_memory(self):
        """1972: warm and whole, then it collapses."""
        self.veil.fill((255, 196, 110, 60))
        if self.flash < 2:
            self.veil.fill((0, 0, 0, int(255 * (1 - self.flash / 2))))
        self.screen.blit(self.veil, (0, 0))
        if self.flash >= 2:
            line = DATA["voices"][min(3, int((10 - self.flash) // 2))]
            self.ui.text(self.screen, line, self.ui.font, BONE, (WIDTH // 2, 660))

    def draw_menu_backdrop(self):
        """The hall, drifting slowly by candle light."""
        t = pygame.time.get_ticks() / 1000
        ox = int(80 + 60 * math.sin(t / 9))
        oy = int(700 + 140 * math.sin(t / 13))
        self.screen.blit(self.background, (-ox, -oy))
        self.lighting.begin((ox, oy), (0.09, 0.07, 0.1))
        flicker = 0.9 + 0.1 * math.sin(t * 9) * math.sin(t * 4.3)
        self.lighting.add((WIDTH // 2, 170), 640, (0.75 * flicker, 0.18, 0.16))
        self.lighting.apply(self.screen)
        self.bloom.clear()
        for x in (WIDTH // 2 - 260, WIDTH // 2 + 260):
            pygame.draw.rect(self.screen, (170, 150, 120), (x - 4, 350, 9, 90))
            pygame.draw.circle(self.screen, (255, 200, 110), (x, 342), 6)
            self.bloom.circle((int(255 * flicker), 130, 40), (x, 342), 28)
        self.bloom.apply(self.screen)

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
            self.ui.text(self.screen, "Tap: main menu" if self.touch.active else "Enter: main menu", self.ui.small, GOLD, (center, 670))
        elif self.state == "dead":
            self.ui.text(self.screen, "SHE REMEMBERS YOU", self.ui.title, BLOOD, (center, 300))
            self.ui.text(self.screen, "Tap to try again" if self.touch.active else "Enter: try again", self.ui.font, BONE, (center, 420))
        elif self.state == "lock":
            shown = " ".join(self.code.ljust(4, "_"))
            self.ui.text(self.screen, "LOCKED CABINET", self.ui.title, BONE, (center, 70))
            self.ui.text(self.screen, shown, self.ui.title, GOLD, (center, 160))
            self.ui.paragraph(self.screen, self.notice, 225)
            draw_buttons(self.screen, self.ui, KEYPAD)
        elif self.state == "intro":
            i = min(int(self.timer // 3.5), len(DATA["cinematic"]) - 1)
            fade = min(1, (self.timer % 3.5), 3.5 - self.timer % 3.5)
            color = tuple(int(c * max(0, fade)) for c in BONE)
            self.ui.text(self.screen, DATA["cinematic"][i], self.ui.font, color, (center, 360))
            self.ui.text(self.screen, "Tap to skip" if self.touch.active else "Enter to skip", self.ui.small, GOLD, (center, 680))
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
            draw_buttons(self.screen, self.ui, JOURNAL)
        else:
            self.draw_menu_backdrop()
            headings = {"menu": "THE FORGOTTEN HOUSE", "pause": "PAUSED", "settings": "SETTINGS"}
            subtitle = self.notice or ("Some doors were never meant to be opened."
                                       if self.state == "menu" else "")
            disabled = () if self.has_save else ("Continue",)
            self.ui.menu(self.screen, headings[self.state], subtitle, self.labels(),
                         self.selected, disabled)
        if self.scare:
            scares.draw_face(self.screen, self.scare, self.scare_style)
        pygame.display.flip()

    async def run(self):
        target_fps = 30 if sys.platform == "emscripten" else FPS
        while self.running:
            dt = min(self.clock.tick(target_fps) / 1000, 0.05)
            for event in pygame.event.get():
                self.handle(event)
            self.update(dt)
            self.draw()
            # Yield to the browser event loop so the page can render and accept input.
            await asyncio.sleep(0)
        pygame.quit()
