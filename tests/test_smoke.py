"""Starts the real game without a window and draws every screen."""
import os
import sys
import unittest
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from game.game import Game


class SmokeTest(unittest.TestCase):
    def test_every_screen_draws(self):
        pygame.SCALED = 0               # the dummy display cannot scale
        game = Game()
        game.draw()
        game.choose("New Game")
        game.draw()
        game.wake()
        game.story.flags.add("flashlight")
        game.light = True
        game.ghost.despawn(0)
        for _ in range(5):
            game.message = ""
            game.update(1 / 60)
            game.draw()
        self.assertTrue(game.ghost.active)
        game.code = "12"
        game.go("lock")
        game.draw()
        for ending in ("escape", "sacrifice", "truth"):
            game.story.ending = ending
            game.go("ending")
            game.draw()
        game.story.docs.append("note")
        game.scare = 0.4
        for state in ("pause", "settings", "journal", "dead", "menu"):
            game.go(state)
            game.draw()


if __name__ == "__main__":
    unittest.main()
