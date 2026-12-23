from .settings import WIDTH, HEIGHT

def camera_offset(target, world_w, world_h):
    """Center on the target, clamped to the room edges."""
    x = max(0, min(target[0] - WIDTH // 2, world_w - WIDTH))
    y = max(0, min(target[1] - HEIGHT // 2, world_h - HEIGHT))
    return int(x), int(y)
