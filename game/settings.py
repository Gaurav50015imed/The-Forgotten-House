from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAVE_FILE = ROOT / "savegame.json"
WIDTH, HEIGHT, FPS, TILE = 1280, 720, 60, 32
WALK_SPEED, SPRINT_SPEED = 160, 250
MAX_STAMINA, MAX_HEALTH = 100, 100
STAMINA_DRAIN, STAMINA_REGEN = 30, 18   # per second
INK, BONE, BLOOD, GOLD = (10, 8, 12), (214, 204, 184), (130, 28, 32), (190, 150, 80)
