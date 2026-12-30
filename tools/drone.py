"""Builds the drone that flies beside the projects: public/volumes/drone.js.

    pip install numpy scipy pillow opencv-python          (and a C compiler: gcc or clang)
    python tools/drone.py

It is modelled on the one in the photo, public/img/drone.webp. The file holds two things. The outside as dots: where each one is,
which way it faces, and how open and how bright the place is. And slices, from which the page works out what stands in front of
what while the drone moves, and what it looks like when it is cut open.
"""
import base64
import json
import pathlib

import numpy as np
from scipy import ndimage as ndi

from brain import ramp, scatter, sheet
from plates import Points, blend, grid, true_distance

FINE, STEP, ROOM = .75, 1.3, 4                               # mm between two places: while building, in the slices; slices in one step of the coarse map
SIZE, ORIGIN = [168, 168, 96], [-109.2, -109.2, -64.4]
f4 = np.float32


def model(g):
    """Four arms, curved legs, a battery below and a GPS puck on a mast. One unit is 2 mm. Returns the distance to the surface and
    how bright each place is."""
    q, x, y, z = Points(g.x, g.y, g.z), g.x, g.y, g.z
    plate = lambda at, h: np.maximum(np.maximum(np.maximum(np.abs(x), np.abs(y)), (np.abs(x) + np.abs(y)) * .74) - 29, np.abs(z - at) - h)
    f, tone = np.minimum(plate(8, 1.6), plate(-8, 1.6)), np.full(x.shape, .72, f4)

    def put(shape, shade, soft=0.0):
        nonlocal f, tone
        tone = np.where(shape < np.minimum(f, 1.6), shade, tone).astype(f4)
        f = blend(f, shape, soft).astype(f4)

    for k in range(4):                                       # posts between the two plates
        a = np.radians(90 * k)
        put(q.cone((22 * np.cos(a), 22 * np.sin(a), -8), (22 * np.cos(a), 22 * np.sin(a), 8), 2.4, 2.4), .95, 1)
    battery, board = q.box((0, 0, -19), (29, 11.5, 8), 2.5), q.box((0, 1, 13), (18, 13, 3.4), 1)
    put(battery, .5)
    put(q.box((0, 0, -19), (6.5, 12.6, 9.2), 2), 1)          # the strap
    put(board, 1)
    put(q.box((-3, 5, 17.6), (11, 3.2, 1.6), .6), .4)
    put(q.cone((-6, -19, 8), (-6, -19, 46), 1.9, 1.9), .7, 1)
    put(np.maximum(np.hypot(x + 6, y + 19) - 14, np.abs(z - 49) - 3.6), 1)
    put(q.box((0, 33, 1), (8, 6, 7), 2), .6)                 # the camera
    put(q.cone((0, 38, 2), (0, 45, 3), 5, 4.4), 1)
    for k in range(4):
        a = np.radians(45 + 90 * k)
        c, s = np.cos(a), np.sin(a)
        u, v, shade = c * x + s * y, -s * x + c * y, 1 if s > 0 else .52
        arm = np.maximum(np.maximum(np.abs(v) - 6.4 + 2.2 * np.clip((u - 24) / 80, 0, 1), np.abs(z - 2.5 - (u - 24) * .015) - 3.2), np.maximum(18 - u, u - 101))
        for d in range(6):
            arm = np.maximum(arm, 3.3 - np.hypot(u - 35 - d * 10.4, v))                           # holes in the arm
        put(arm, shade)
        put(np.maximum(np.hypot(u - 100, v) - 9.6, np.abs(z - 3) - 4.2), shade)                   # the motor
        put(np.maximum(np.hypot(u - 100, v) - 8.4, np.abs(z - 15) - 7.6), .66)
        put(q.cone((100 * c, 100 * s, 22), (100 * c, 100 * s, 29), 2.6, 1.6), 1)
        leg = [((44 + 34 * np.sin(t * 2.2)) * c, (44 + 34 * np.sin(t * 2.2)) * s, -2 - 54 * t) for t in np.linspace(0, 1, 6)]
        put(q.tube(leg, [3.4, 3.2, 3, 2.8, 2.8, 3.4], .25, smooth=3), shade)
    inside = np.where((battery < 0) & (np.abs(((x + 29) / 14.5) % 1 - .5) > .45), .4, .86)         # four cells in the battery
    inside = np.where((board < 0) & (np.abs((z / 2.2) % 1 - .5) > .3), 1, inside)
    f = true_distance(f, g.step)
    return f, np.where(f > -2, tone, inside).astype(f4)


def camera(turn, tilt):
    """The way towards the viewer."""
    a, b = np.radians(turn), np.radians(tilt)
    return np.array([np.sin(a) * np.cos(b), np.cos(a) * np.cos(b), np.sin(b)])


def poses():
    """Every way the drone can stand, coarsely: turn, tilt and the height of the cut. See src/figures/drone.js."""
    for turn in range(180, 234, 8):
        for tilt in range(4, 53, 8):
            yield turn, tilt, 999
    for land in (.55, .65, .75, .85, 1):
        for a in (-24, 0, 24):
            for b in (-22, 0, 22):
                yield 214 * land + (206 + a) * (1 - land), 36 * land + (27 + b) * (1 - land), 99 - 86 * ramp(.5, 1, land)


def outside(f, tone, g):
    """The dots of the surface: places, the way they face, and how much light can reach them."""
    away = lambda p: ndi.map_coordinates(f, ((p - g.o) / g.step - .5).T, order=1, mode='nearest')
    found = []
    for axis in range(3):
        one, two = [np.s_[:]] * 3, [np.s_[:]] * 3
        one[axis], two[axis] = np.s_[:-1], np.s_[1:]
        v, w = f[tuple(one)], f[tuple(two)]
        at = np.argwhere((v < 0) != (w < 0))
        t = v[tuple(at.T)] / (v[tuple(at.T)] - w[tuple(at.T)])
        at = at.astype(float)
        at[:, axis] += t
        found.append(at)
    p, r = np.concatenate(found), np.random.default_rng(23)
    p = ((p + r.uniform(-.5, .5, p.shape))[r.permutation(len(p))] + .5) * g.step + g.o
    slope = lambda q, h=.9: np.stack([away(q + np.eye(3)[i] * h) - away(q - np.eye(3)[i] * h) for i in range(3)], 1) + 1e-6
    for _ in range(2):                                       # put them back on the surface
        n = slope(p)
        p = p - n * (away(p) / ((n ** 2).sum(1) / 1.8))[:, None]
    p = p[np.abs(away(p)) < .3]
    i, steps = scatter(p, [2.3, 1.95, 1.65, 1.35, 1.1], r)
    p = p[i]
    n = slope(p)
    n /= np.linalg.norm(n, axis=1)[:, None]
    ever = np.zeros(len(p), bool)                            # leave out what nobody can ever see
    for turn, tilt, cut in poses():
        back = camera(turn, tilt)
        look = np.flatnonzero(~ever & (n @ back > 0) & (p[:, 2] < cut))
        q, t, free = p[look] + n[look] * .7, np.full(len(look), 1.2), np.ones(len(look), bool)
        for _ in range(60):
            at = q + back * t[:, None]
            on = free & (t < 210) & (at[:, 2] < cut)
            if not on.any():
                break
            d = np.where(on, away(at), 40)
            free &= .7 + 6 * d / t > 0                       # a little more generous than the page
            t += np.maximum(d * .9, .9)
        ever[look[free]] = True
    steps = [[far, int(ever[:count].sum())] for far, count in steps]
    p, n = p[ever], n[ever]
    open_ = 1 - np.clip((1.6 - away(p + n * 1.6)) * .34 + (4 - away(p + n * 4)) * .15 + (6.2 - np.minimum(away(p + n * 7.5), 6.2)) * .06, 0, 1)
    skin = ndi.map_coordinates(tone, ((p - g.o) / g.step - .5).T, order=1, mode='nearest')
    return p, n, open_ * np.clip((skin - .28) * 1.9, .1, 1.15), steps


def slices(f, tone, g):
    """The distance to the surface, the tones of a cut, and a coarse map of how far one can go in any direction without hitting anything."""
    axes = [o + (np.arange(k) + .5) * STEP for o, k in zip(ORIGIN, SIZE)]
    at = [(a - o) / g.step - .5 for a, o in zip(np.meshgrid(*axes, indexing='ij'), g.o)]
    d = ndi.map_coordinates(f, at, order=1, mode='nearest')
    v = ndi.map_coordinates(np.where(f < 0, tone, .8), at, order=1, mode='nearest')
    v = v + .7 * (v - ndi.gaussian_filter(v, 1.8))           # a little extra contrast
    v = np.clip((v - .5) / .5, 0, 1)
    v = np.where(d > 2, ndi.gaussian_filter(np.where(d < .6, v, 0), 3), v)                        # nothing to draw outside, so nothing to store
    solid = d < 0
    far = ndi.distance_transform_edt(~solid) * STEP - STEP * .9
    room = far.reshape(*(k for n in SIZE for k in (n // ROOM, ROOM))).min((1, 3, 5))
    return np.clip(128 + d * 20, 0, 255), v * 255, np.clip(room, 0, 255)


def main():
    g = grid((220, 220, 128), FINE, (0, 0, -2))
    f, tone = model(g)
    p, n, open_, steps = outside(f, tone, g)
    shape, cut, room = slices(f, tone, g)
    # eight bytes for a dot: 12 bits each for x, y and z in sixteenths of a millimetre, then the way it faces, then how open it is
    x, y, z = (np.clip(np.round(p[:, k] * 16) + 2048, 0, 4095).astype(int) for k in range(3))
    way = np.round(np.arctan2(n[:, 1], n[:, 0]) / (2 * np.pi) * 256).astype(int) & 255
    pack = np.stack([x >> 4, (x & 15) << 4 | y >> 8, y & 255, z >> 4, (z & 15) << 4, way, np.round((n[:, 2] + 1) * 127.5), np.round(open_ / 1.15 * 255)], 1).astype(np.uint8)
    (shape, cols), (cut, _), (room, wide) = sheet(shape, 80), sheet(cut, 40), sheet(room, 100)
    data = dict(n=SIZE, step=STEP, origin=ORIGIN, cols=cols, steps=steps, shape=shape, scan=cut, rooms=dict(n=[k // ROOM for k in SIZE], cols=wide, picture=room), dots=base64.b64encode(pack.tobytes()).decode())
    out = pathlib.Path(__file__).resolve().parent.parent / 'public/volumes/drone.js'
    out.write_text('/* Modelled for this site. */\nwindow.DRONE=' + json.dumps(data, separators=(',', ':')))
    print(f'{len(p)} dots', steps, *(f'{len(v) // 1024} KB' for v in (shape, cut, room, data['dots'])), f'all {out.stat().st_size // 1024} KB')


if __name__ == '__main__':
    main()
