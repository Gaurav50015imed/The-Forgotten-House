"""The Hollow Mother: state machine and A* on a tile grid."""
import heapq, math, random

def astar(start, goal, blocked):
    """Path of cells from start to goal (4-way); empty if unreachable."""
    queue, came, cost = [(0, start)], {start: None}, {start: 0}
    while queue:
        cell = heapq.heappop(queue)[1]
        if cell == goal:
            path = []
            while cell:
                path.append(cell)
                cell = came[cell]
            return path[::-1]
        for dx, dy in ((1,0), (-1,0), (0,1), (0,-1)):
            nxt = (cell[0]+dx, cell[1]+dy)
            if nxt not in blocked and cost[cell]+1 < cost.get(nxt, 1e9):
                cost[nxt], came[nxt] = cost[cell]+1, cell
                heapq.heappush(queue, (cost[nxt] + abs(goal[0]-nxt[0]) + abs(goal[1]-nxt[1]), nxt))
    return []

class Ghost:
    def __init__(self, blocked, patrol):
        self.blocked, self.patrol = blocked, patrol
        self.reset()

    def reset(self, state="DORMANT"):
        self.cell = self.next = self.patrol[-1]
        self.pos = list(self.cell)
        self.state, self.goal, self.timer, self.sight, self.index = state, self.patrol[0], 0, 0, 0

    def investigate(self, cell):
        if self.state not in ("CHASING", "REPELLED"):
            self.state, self.goal = "INVESTIGATING", cell

    def repel(self, duration=4.0):
        """Hide briefly after a direct flashlight hit, then resume patrolling."""
        if self.state not in ("DORMANT", "REPELLED"):
            self.state, self.timer, self.sight = "REPELLED", duration, 0

    def sees(self, target):
        """In range, with no wall in the way."""
        dist = math.dist(self.pos, target)
        steps = int(dist*4) + 1
        return dist <= 8 and all(
            (round(self.pos[0] + (target[0]-self.pos[0])*i/steps),
             round(self.pos[1] + (target[1]-self.pos[1])*i/steps)) not in self.blocked
            for i in range(steps+1))

    def update(self, dt, player, hidden=False):
        """Advance; return True if the player is caught."""
        if self.state == "DORMANT":
            return False
        if self.state == "REPELLED":
            self.timer -= dt
            if self.timer <= 0:
                self.state = "PATROLLING"
                self.cell = tuple(round(value) for value in self.pos)
                self.goal = self.patrol[0]
                self.next = self.cell
                self.think()
            return False
        visible = not hidden and self.sees(player)
        self.sight = self.sight + dt if visible else 0
        here = (round(player[0]), round(player[1]))
        if self.sight >= 0.6:      # a short grace period, never instant
            self.state = "CHASING"
        if self.state == "CHASING" and visible:
            self.goal = here
        self.timer -= dt
        speed = (5.2 if self.state == "CHASING" else 2.6) * dt
        dx, dy = self.next[0]-self.pos[0], self.next[1]-self.pos[1]
        gap = math.hypot(dx, dy)
        if gap > speed:
            self.pos[0] += dx/gap*speed
            self.pos[1] += dy/gap*speed
        else:
            self.pos, self.cell = list(self.next), self.next
            self.think()
        return self.state == "CHASING" and not hidden and math.dist(self.pos, player) < 0.8

    def think(self):
        """On reaching a tile: decide what to do and which tile is next."""
        arrived = self.cell == self.goal
        if self.state in ("CHASING", "INVESTIGATING") and arrived:
            self.state, self.timer = "SEARCHING", 5
        if self.state == "SEARCHING":
            if self.timer <= 0:
                self.state, self.goal = "RETURNING", self.patrol[0]
            elif arrived:
                x, y = self.cell
                near = [(x+i, y+j) for i in range(-4,5) for j in range(-3,4)]
                self.goal = random.choice([c for c in near if c not in self.blocked
                                           and 0 < c[0] < 39 and 0 < c[1] < 22] or [self.cell])
        elif self.state in ("RETURNING", "PATROLLING") and arrived:
            self.state = "PATROLLING"
            self.index = (self.index+1) % len(self.patrol)
            self.goal = self.patrol[self.index]
        path = astar(self.cell, self.goal, self.blocked)
        self.next = path[1] if len(path) > 1 else self.cell
        if not path:        # unreachable, so give up on it
            self.goal = self.cell
