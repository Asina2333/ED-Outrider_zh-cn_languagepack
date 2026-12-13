"""Seated-space editing guides. Geometry and hit tests share the same ray."""
from math import sqrt, atan2, degrees, hypot
from .transforms import dot, inverse, transform
from .config import LIMITS

IDLE = (99, 176, 255)
HOVER = (61, 255, 168)
HELD = (255, 184, 48)
AXES = ((255, 79, 79), (77, 235, 118), (70, 154, 255))


def position(frame):
    return tuple(row[3] for row in frame)


def sub(a, b):
    return tuple(x-y for x, y in zip(a, b))


def along(origin, direction, distance):
    return tuple(a + distance*b for a, b in zip(origin, direction))


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return y*w-z*v, z*u-x*w, x*v-y*u


def unit(a):
    length = sqrt(dot(a, a))
    return tuple(x/length for x in a) if length > 1e-6 else None


def face(p, frame, head):
    eye = transform(inverse(frame), position(head))
    x, y, z = sub(eye, [p[k] for k in "xyz"])
    if hypot(x, y, z) < .001:
        return
    p.update(yaw=degrees(atan2(x, z)), pitch=-degrees(atan2(y, hypot(x, z))), roll=0.)


def quad(center, right, normal):
    up = cross(normal, right)
    return list(zip(right, up, normal, center))


def segment(start, end, eye):
    delta = sub(end, start)
    right = unit(delta)
    if not right:
        return None
    up = unit(cross(sub(eye, start), right))
    if not up:
        return None
    return quad(along(start, delta, .5), right, cross(right, up)), sqrt(dot(delta, delta))


def marker(point, head):
    normal = unit(sub(position(head), point))
    if normal:
        right = unit(cross((0, 1, 0), normal)) or (1, 0, 0)
        return quad(point, right, normal)


def handles(p, frame):
    center = [p[k] for k in "xyz"]
    # Offset the base so the depth handle is reachable on a centred panel.
    base = along(center, (1, -1, 0), .105)
    for i in range(3):
        end = list(base)
        end[i] += .12 if i != 2 else -.16
        yield transform(frame, base), transform(frame, end)


def pick_axis(points, ray):
    start, direction = ray
    hits = []
    for i, (_, end) in enumerate(points):
        depth = dot(sub(end, start), direction)
        miss = sub(end, along(start, direction, depth))
        if depth > 0 and dot(miss, miss) < .022**2:
            hits.append((dot(miss, miss), i, depth))
    return min(hits, default=None)


def fine_move(p, frame, axis, first, at, initial):
    # Project controller motion onto just one layout axis. Moving the hand
    # closer/further also works when the ray is parallel to the depth axis.
    delta = transform(inverse(frame), sub(at, first), False)
    key = "xyz"[axis]
    low, high = LIMITS[key]
    p[key] = max(low, min(high, initial + delta[axis]*.5))


def draw(backend, head, ray, distance, colour, points, active):
    eye = position(head)
    end = along(*ray, distance)
    visible = set()

    def line(name, a, b, rgb):
        geometry = segment(a, b, eye)
        if geometry:
            backend.guide(name, *geometry, rgb, False)
            visible.add(name)

    def dot_at(name, point, size, rgb):
        matrix = marker(point, head)
        if matrix:
            backend.guide(name, matrix, size, rgb, True)
            visible.add(name)

    line("beam", ray[0], end, colour)
    dot_at("tip", end, .014 * max(1, distance), colour)
    for i, (base, tip) in enumerate(points):
        rgb = HELD if i == active else AXES[i]
        line(f"axis{i}", base, tip, rgb)
        dot_at(f"handle{i}", tip, .036, rgb)
    backend.hide_guides(visible)
