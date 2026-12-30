"""The Hollow Mother: she follows the player, hurts on touch, and burns in torchlight.

No pygame here, so it can be tested on its own. Positions are in world tiles.
"""
import math
import random
from collections import deque

BURN_TIME = 1.5       # seconds of torchlight needed to kill her
DAMAGE = 25           # health lost per touch
HIT_COOLDOWN = 1.5    # she pauses this long after touching you
RESPAWN = 20.0        # seconds before she comes back after being killed
SPEED = 2.7           # tiles per second (the player walks at 5)
STEPS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def distances(goal, blocked, bounds):
    """Walking distance to goal from every reachable cell (breadth-first)."""
    x0, y0, x1, y1 = bounds
    found, queue = {goal: 0}, deque([goal])
    while queue:
        x, y = queue.popleft()
        for dx, dy in STEPS:
            cell = (x + dx, y + dy)
            if (cell not in found and cell not in blocked
                    and x0 <= cell[0] < x1 and y0 <= cell[1] < y1):
                found[cell] = found[(x, y)] + 1
                queue.append(cell)
    return found


class Ghost:
    def __init__(self):
        self.pos = [0.0, 0.0]
        self.despawn(6.0)

    def despawn(self, delay):
        self.active, self.wait = False, delay
        self.burn = self.cooldown = self.unseen = 0.0
        self.next, self._key, self._map = None, None, {}

    def spawn(self, target, blocked, bounds):
        """Appear some walking distance away from the player."""
        goal = (round(target[0]), round(target[1]))
        found = distances(goal, blocked, bounds)
        far = [c for c, d in found.items() if 8 <= d <= 14]
        if not far:
            far = [max(found, key=found.get)]
        if found[far[0]] < 3:           # boxed in: try again shortly
            self.wait = 1.0
            return
        self.pos = list(random.choice(far))
        self.active = True

    def update(self, dt, target, blocked, bounds, lit=False, hidden=False):
        """Advance. Returns "hit", "killed", "lost" or None."""
        if not self.active:
            self.wait -= dt
            if self.wait <= 0 and not hidden:
                self.spawn(target, blocked, bounds)
            return None

        if lit:
            self.burn += dt
            if self.burn >= BURN_TIME - 1e-6:
                self.despawn(RESPAWN)
                return "killed"
        else:
            self.burn = max(0.0, self.burn - 2 * dt)

        if hidden:                      # she loses you after a few seconds
            self.unseen += dt
            if self.unseen >= 3:
                self.despawn(10.0)
                return "lost"
            return None
        self.unseen = 0.0

        if self.cooldown > 0:
            self.cooldown -= dt
            return None

        self._move(SPEED * (0.35 if lit else 1.0) * dt, target, blocked, bounds)
        if math.dist(self.pos, target) < 0.75:
            self.cooldown = HIT_COOLDOWN
            return "hit"
        return None

    def _move(self, step, target, blocked, bounds):
        goal = (round(target[0]), round(target[1]))
        if self._key != (goal, len(blocked), bounds):
            self._key = (goal, len(blocked), bounds)
            self._map = distances(goal, blocked, bounds)
        point = target
        if math.dist(self.pos, target) > 1.3:
            if self.next is None or math.dist(self.pos, self.next) < 0.05:
                here = (round(self.pos[0]), round(self.pos[1]))
                near = [(here[0] + dx, here[1] + dy) for dx, dy in STEPS]
                near = [c for c in near if c in self._map]
                # no route (a shut door): she is a ghost, so she drifts through
                self.next = min(near, key=self._map.get) if near else None
            point = self.next or target
        else:
            self.next = None
        dx, dy = point[0] - self.pos[0], point[1] - self.pos[1]
        gap = math.hypot(dx, dy)
        if gap <= step:
            self.pos = list(point)
        else:
            self.pos[0] += dx / gap * step
            self.pos[1] += dy / gap * step
