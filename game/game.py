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
        self.scares_on = True
        self.touch = Touch()
        self.screech = scares.make_screech()
        self.reset()

    def reset(self):
        self.ghost, self.hidden = Ghost(layout.blocked(), layout.PATROL), False
        self.flash = 0
        self.scare, self.scare_style = 0, "mother"
        self.apparition = None
        self.apparition_timer = random.uniform(4.0, 8.0)
        self.player, self.story = Player(*self.world.spawn), Story()
        self.message, self.light, self.timer, self.shadow, self.page = "", False, 0, 0, 0

    def labels(self):
        return {"menu": ["New Game", "Continue", "Settings", "Quit"],
                "pause": ["Resume", "Save", "Settings", "Main Menu"],
                "settings": ["Toggle Fullscreen",
                             f"Jumpscares: {'On' if self.scares_on else 'Off'}", "Back"]}[self.state]

    def go(self, state):
        """Switch to another screen."""
        self.touch.release_all()
        self.state, self.selected, self.notice = state, 0, ""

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

    def mouse_ui_position(self, pos):
        """Map browser CSS-pixel input to the game's logical canvas coordinates."""
        if sys.platform != "emscripten":
            return pos
        try:
            from js import document

            canvas = document.getElementById("canvas")
            width, height = float(canvas.clientWidth), float(canvas.clientHeight)
            if width > 0 and height > 0 and (width < WIDTH or height < HEIGHT):
                scaled = (round(pos[0] * WIDTH / width), round(pos[1] * HEIGHT / height))
                labels = self.labels()
                if any(rect.collidepoint(scaled) for rect in self.ui.buttons(labels)):
                    return scaled
        except Exception:
            pass
        return pos

    def jumpscare(self, style="caught"):
        if not self.scares_on:
            return
        self.scare = scares.DURATION
        self.scare_style = style
        if self.screech:
            self.screech.play()

    def hide(self):
        # Hiding in front of her does not work
        seen = self.ghost.state == "CHASING" and self.ghost.sees(self.tile())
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
        if self.story.noise:
            self.story.noise = False
            if self.ghost.state == "DORMANT":
                self.ghost.reset("PATROLLING")
            self.ghost.investigate((7, 6))          # the generator room
        if "power" in self.story.flags and not had_power:
            self.ghost.reset("CHASING")
            self.ghost.goal = self.tile_cell()

    def tile(self):
        x, y = self.player.rect.center
        return x / TILE - 0.5, y / TILE - 0.5 - layout.TOP

    def tile_cell(self):
        return tuple(round(v) for v in self.tile())

    def checkpoint(self):
        """Put the player somewhere safe in the basement."""
        self.player.pos.update(self.world.cellar_arrival)
        self.hidden = False
        flags = self.story.flags
        self.ghost.reset("DORMANT" if "power" not in flags else
                         "PATROLLING" if "escaped" in flags else "CHASING")
        self.ghost.goal = self.tile_cell()

    def haunt(self, dt, running):
        """Let the ghost take her turn."""
        if not self.world.in_basement(*self.player.rect.center):
            return
        flags, before = self.story.flags, self.ghost.state
        if running and self.ghost.state != "DORMANT":
            here = self.ghost.pos
            if math.dist(here, self.tile()) < 10:
                self.ghost.investigate(self.tile_cell())
        if self.ghost.update(dt, self.tile(), self.hidden):
            self.player.health -= 35
            self.jumpscare("caught")
            if self.player.health <= 0:
                self.go("dead")
                return
            self.checkpoint()
            self.message = DATA["text"]["caught"]
        elif "power" in flags and self.ghost.state == "PATROLLING" and before != "PATROLLING":
            flags.add("escaped")

    def haunt_region(self, x, y):
        """Return the map region in which a wandering apparition may spawn."""
        if self.world.in_basement(x, y):
            return "basement"
        if x >= self.world.library:
            if y >= self.world.basement:
                return "chamber"
            if y >= self.world.attic_top:
                return "attic"
            return "library"
        return self.world.room_at(x, y)

    def line_clear(self, start, end):
        """Check a short ray against world solids so light cannot pass through walls."""
        dx, dy = end[0] - start[0], end[1] - start[1]
        steps = max(1, int(math.hypot(dx, dy) / 16))
        solids = self.world.solids(self.story.flags)
        for i in range(1, steps):
            point = (round(start[0] + dx * i / steps), round(start[1] + dy * i / steps))
            if pygame.Rect(point[0] - 1, point[1] - 1, 2, 2).collidelist(solids) >= 0:
                return False
        return True

    def spawn_apparition(self):
        """Choose a clear, nearby tile in the player's current room or area."""
        px, py = self.player.rect.center
        region = self.haunt_region(px, py)
        solids = self.world.solids(self.story.flags)
        for _ in range(70):
            angle = random.random() * math.tau
            distance = random.uniform(170, 430)
            point = (round(px + math.cos(angle) * distance),
                     round(py + math.sin(angle) * distance))
            body = pygame.Rect(point[0] - 12, point[1] - 38, 24, 38)
            if self.haunt_region(*point) != region or body.collidelist(solids) >= 0:
                continue
            if self.line_clear((px, py), point):
                self.apparition = point
                return
        # Narrow rooms may have no clear spawn point; try again soon.
        self.apparition_timer = 2.5

    def update_apparition(self, dt):
        """Let the house manifest its ghost; a flashlight hit dismisses it."""
        if self.light:
            source, aim = self.beam()
            ox, oy = self.offset()
            if (self.world.in_basement(*self.player.rect.center)
                    and self.ghost.state not in ("DORMANT", "REPELLED")):
                ghost_target = (
                    (self.ghost.pos[0] + 0.5) * TILE - ox,
                    (self.ghost.pos[1] + 0.5 + layout.TOP) * TILE - oy - 18,
                )
                ghost_world = (
                    (self.ghost.pos[0] + 0.5) * TILE,
                    (self.ghost.pos[1] + 0.5 + layout.TOP) * TILE,
                )
                if (lit(source, aim, ghost_target, reach=260, half=24)
                        and self.line_clear(self.player.rect.center, ghost_world)):
                    self.ghost.repel()

        if self.apparition is None:
            self.apparition_timer -= dt
            if self.apparition_timer <= 0:
                self.spawn_apparition()
            return
        if not self.light:
            return
        source, aim = self.beam()
        ox, oy = self.offset()
        target = (self.apparition[0] - ox, self.apparition[1] - oy - 18)
        if (lit(source, aim, target, reach=260, half=24)
                and self.line_clear(self.player.rect.center, self.apparition)):
            self.apparition = None
            self.apparition_timer = random.uniform(10.0, 18.0)

    def draw_apparition(self, offset):
        """Render the wandering ghost as a layered, pale figure in any area."""
        if self.apparition is None:
            return
        ox, oy = offset
        x, y = round(self.apparition[0] - ox), round(self.apparition[1] - oy)
        bob = round(math.sin(pygame.time.get_ticks() / 190) * 4)
        y += bob
        pygame.draw.ellipse(self.screen, (44, 74, 77), (x - 30, y - 60, 60, 82), 2)
        robe = [(x, y - 50), (x - 22, y - 26), (x - 29, y + 20),
                (x - 18, y + 13), (x - 8, y + 24), (x, y + 13),
                (x + 9, y + 24), (x + 19, y + 13), (x + 29, y + 20),
                (x + 22, y - 26)]
        pygame.draw.polygon(self.screen, (112, 145, 143), robe)
        pygame.draw.polygon(self.screen, (184, 203, 192), robe, 2)
        pygame.draw.ellipse(self.screen, (187, 194, 179), (x - 15, y - 72, 30, 34))
        pygame.draw.arc(self.screen, (43, 54, 53), (x - 17, y - 82, 34, 30), 0, math.pi, 5)
        pygame.draw.ellipse(self.screen, (28, 35, 36), (x - 9, y - 60, 5, 7))
        pygame.draw.ellipse(self.screen, (28, 35, 36), (x + 4, y - 60, 5, 7))
        pygame.draw.line(self.screen, (70, 25, 30), (x - 4, y - 45), (x + 4, y - 45), 2)
        pygame.draw.line(self.screen, (167, 184, 172), (x - 18, y - 25), (x - 32, y - 2), 4)
        pygame.draw.line(self.screen, (167, 184, 172), (x + 18, y - 25), (x + 32, y - 2), 4)

    def handle(self, event):
        """Keyboard and mouse input, depending on the screen."""
        if event.type in (pygame.FINGERDOWN, pygame.FINGERMOTION, pygame.FINGERUP):
            self.finger(event)
            return
        if getattr(event, "touch", False) and self.touch.active:
            # Ignore a synthetic mouse copy only when the actual touch was seen.
            return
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
                    self.tap(self.mouse_ui_position(event.pos))
                return
            if event.button == 3 and self.state == "play":
                if "flashlight" in self.story.flags:
                    self.light = not self.light
                return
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
        running = sprint and any(direction) and not self.hidden and not self.player.exhausted
        self.haunt(dt, running)
        if self.state != "play" or self.message:
            return
        self.update_apparition(dt)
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
        """Draw the world from back to front, then darkness, then the HUD."""
        flags = self.story.flags
        offset = self.offset()
        self.screen.blit(self.background, (-offset[0], -offset[1]))
        self.world.draw_things(self.screen, offset, flags)
        self.draw_apparitions(offset)
        self.draw_apparition(offset)
        self.draw_portrait_labels(offset)
        near = self.draw_ghost(offset)
        if not self.hidden:
            self.player.draw(self.screen, offset)

        self.draw_darkness(offset)
        if self.flash:
            self.draw_memory()
            return
        self.screen.blit(self.veil, (0, 0))
        if near:   # red edge grows as she closes in
            pygame.draw.rect(self.screen, (int(200 * near), 0, 0),
                             (0, 0, WIDTH, HEIGHT), 2 + int(22 * near))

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
        if self.ghost.state in ("DORMANT", "REPELLED") or not self.world.in_basement(*self.player.rect.center):
            return 0
        x = int((self.ghost.pos[0] + 0.5) * TILE) - offset[0]
        y = int((self.ghost.pos[1] + 0.5 + layout.TOP) * TILE) - offset[1]
        dress = [(x, y - 34), (x - 18, y + 16), (x + 18, y + 16)]
        pygame.draw.polygon(self.screen, (180, 174, 168), dress)
        # her face goes dark when she is hunting
        face = INK if self.ghost.state == "CHASING" else (200, 190, 180)
        pygame.draw.circle(self.screen, face, (x, y - 38), 11)
        return max(0, 1 - math.dist(self.ghost.pos, self.tile()) / 10)

    def draw_darkness(self, offset):
        x = self.player.rect.centerx - offset[0]
        y = self.player.rect.centery - offset[1] - 20
        self.veil.fill((3, 2, 8, 250 if self.story.dark else 225))
        pygame.draw.circle(self.veil, (3, 2, 8, 130), (x, y), 110)
        if not self.light:
            return
        aim = self.beam()[1]
        # a wide soft cone with a brighter one inside it
        for spread, alpha in ((30, 100), (22, 40)):
            points = [(x, y)]
            for degrees in range(-spread, spread + 1, spread // 2):
                angle = aim + math.radians(degrees)
                points.append((x + 250 * math.cos(angle), y + 250 * math.sin(angle)))
            pygame.draw.polygon(self.veil, (30, 22, 8, alpha), points)

    def draw_memory(self):
        """1972: warm and whole, then it collapses."""
        self.veil.fill((255, 196, 110, 60))
        if self.flash < 2:
            self.veil.fill((0, 0, 0, int(255 * (1 - self.flash / 2))))
        self.screen.blit(self.veil, (0, 0))
        if self.flash >= 2:
            line = DATA["voices"][min(3, int((10 - self.flash) // 2))]
            self.ui.text(self.screen, line, self.ui.font, BONE, (WIDTH // 2, 660))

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
            color = [int(c * max(0, fade)) for c in BONE]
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
            headings = {"menu": "THE FORGOTTEN HOUSE", "pause": "PAUSED", "settings": "SETTINGS"}
            subtitle = self.notice or ("Some doors were never meant to be opened."
                                       if self.state == "menu" else "")
            self.ui.menu(self.screen, headings[self.state], subtitle, self.labels(), self.selected)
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
