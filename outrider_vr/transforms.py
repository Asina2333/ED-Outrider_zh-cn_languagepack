"""3x4 rigid transforms in metres, OpenVR axes (+Y up, -Z forward)."""
from math import cos, sin, radians, atan2, degrees


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def transform(m, v, point=True):
    return tuple(dot(row[:3], v) + (row[3] if point else 0) for row in m)


def inverse(m):
    return [(*col, -dot(col, [r[3] for r in m])) for col in list(zip(*m))[:3]]


def compose(a, b):
    return [tuple(dot(row, col) + (row[3] if i == 3 else 0)
                  for i, col in enumerate(zip(*b))) for row in a]


def pose(x=0, y=0, z=0, yaw=0, pitch=0, roll=0, **_):
    a, b, c = map(radians, (yaw, pitch, roll))
    return compose([(cos(a), 0, sin(a), x), (0, 1, 0, y), (-sin(a), 0, cos(a), z)],
                   compose([(1, 0, 0, 0), (0, cos(b), -sin(b), 0), (0, sin(b), cos(b), 0)],
                           [(cos(c), -sin(c), 0, 0), (sin(c), cos(c), 0, 0), (0, 0, 1, 0)]))


def centre(head):
    return pose(*(row[3] for row in head), yaw=degrees(atan2(head[0][2], head[2][2])))


def hit(matrix, width, aspect, origin, direction):
    inv = inverse(matrix)
    x, y, z = transform(inv, origin)
    dx, dy, dz = transform(inv, direction, False)
    if dz >= -1e-6 or z <= 0:
        return None
    distance = -z/dz
    u, v = .5 + (x + distance*dx)/width, .5 - (y + distance*dy)*aspect/width
    if 0 <= u <= 1 and 0 <= v <= 1:
        return distance, u, v
