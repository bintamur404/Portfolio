"""Builds the brain that you can cut open on the page: public/volumes/brain.js.

    pip install numpy scipy pillow nibabel nilearn          (and a C compiler: gcc or clang)
    python tools/brain.py

It is the ICBM 152 template, an average MRI of 152 people. The file holds two things. The slices: how bright each spot of a cut
is, and how far it is from the surface. And the outside, as dots seen from one side: where each dot stands on the screen, how
high it is, how bright, and at which height of the cut something comes to stand in front of it. With that, the page can draw
the brain cut at any height without working out any light or shadow itself.
"""
import base64
import ctypes
import io
import json
import pathlib
import subprocess
import tempfile

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

VIEW = 232, 28                                               # from the left and behind, a little from above
STEP = 1.35                                                  # millimetres between two spots of a slice
LOW, HIGH = -46, 90                                          # the lowest and the highest cut
f4 = np.float32

SCATTER = r'''
#include <math.h>
#include <stdlib.h>
/* Takes points in the given order and keeps each one that is far enough from those kept before. Goes through the list once for
   every distance, largest first, so that the first part of the result is always spread evenly. */
int scatter(int n, const float *p, int m, const float *far, int *out, int *count) {
  float hi[3] = {-1e9, -1e9, -1e9}, lo[3] = {1e9, 1e9, 1e9}; int kept = 0; char *used = calloc(n, 1);
  for (int i = 0; i < n; i++) for (int a = 0; a < 3; a++) { if (p[3*i+a] < lo[a]) lo[a] = p[3*i+a]; if (p[3*i+a] > hi[a]) hi[a] = p[3*i+a]; }
  for (int k = 0; k < m; k++) {
    float r = far[k]; int d[3]; for (int a = 0; a < 3; a++) d[a] = (int)((hi[a] - lo[a]) / r) + 3;
    int *head = malloc(sizeof(int) * d[0] * d[1] * d[2]), *next = malloc(sizeof(int) * n); for (long c = 0; c < (long)d[0] * d[1] * d[2]; c++) head[c] = -1;
    #define CELL(i) ((((int)((p[3*(i)+2]-lo[2])/r)+1) * d[1] + (int)((p[3*(i)+1]-lo[1])/r)+1) * d[0] + (int)((p[3*(i)]-lo[0])/r)+1)
    for (int j = 0; j < kept; j++) { int i = out[j], c = CELL(i); next[i] = head[c]; head[c] = i; }
    for (int i = 0; i < n; i++) {
      if (used[i]) continue; int c = CELL(i), free_ = 1;
      for (int z = -1; z < 2 && free_; z++) for (int y = -1; y < 2 && free_; y++) for (int x = -1; x < 2 && free_; x++)
        for (int j = head[c + (z * d[1] + y) * d[0] + x]; j >= 0; j = next[j]) { float a = p[3*i]-p[3*j], b = p[3*i+1]-p[3*j+1], e = p[3*i+2]-p[3*j+2]; if (a*a + b*b + e*e < r*r) { free_ = 0; break; } }
      if (free_) { used[i] = 1; out[kept++] = i; next[i] = head[c]; head[c] = i; }
    }
    count[k] = kept; free(head); free(next);
  }
  free(used); return kept;
}
'''


def ramp(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def scatter(p, far, r):
    """Chooses points that keep a distance from each other. far: the distances, largest first. Returns their numbers, and how many
    belong to each distance."""
    folder = pathlib.Path(tempfile.mkdtemp())
    (folder / 's.c').write_text(SCATTER)
    subprocess.run(['cc', '-O3', '-shared', '-fPIC', str(folder / 's.c'), '-o', str(folder / 's.so'), '-lm'], check=True)
    ptr = lambda v: v.ctypes.data_as(ctypes.c_void_p)
    far = np.array(far, f4)
    q, out, count = np.ascontiguousarray(p, f4), np.zeros(len(p), np.int32), np.zeros(len(far), np.int32)
    total = ctypes.CDLL(str(folder / 's.so')).scatter(len(p), ptr(q), len(far), ptr(far), ptr(out), ptr(count))
    for k in range(len(far)):                                # inside each step the order does not matter
        a, b = (count[k - 1] if k else 0), count[k]
        out[a:b] = r.permutation(out[a:b])
    return out[:total], [[round(float(g), 2), int(c)] for g, c in zip(far, count)]


def sheet(v, quality):
    """All slices of a volume side by side in one picture. Returns it, and how many lie in a row."""
    nx, ny, nz = v.shape
    cols = int(np.ceil(np.sqrt(nz * ny / nx)))
    out = np.zeros((int(np.ceil(nz / cols)) * ny, cols * nx), np.uint8)
    for k in range(nz):
        j, i = divmod(k, cols)
        out[j * ny:(j + 1) * ny, i * nx:(i + 1) * nx] = v[:, :, k].T
    b = io.BytesIO()
    Image.fromarray(out).save(b, 'WEBP', method=6, **(dict(quality=quality) if quality < 100 else dict(lossless=True)))
    return 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode(), cols


def load():
    """The scan, and the distance to the surface (below 0 inside). The folds are rebuilt from the maps of white and grey matter:
    the surface is everything within one thickness of cortex from white matter."""
    import nibabel as nib
    import nilearn
    data = pathlib.Path(nilearn.__file__).parent / 'datasets/data'
    read = lambda k: nib.load(data / f'mni_icbm152_{k}_tal_nlin_sym_09a_converted.nii.gz')
    corner = read('t1').affine[:3, 3]
    scan, white, grey = (np.asarray(read(k).dataobj).astype(f4) for k in ('t1', 'wm', 'gm'))
    white, grey, fine = white / 255, grey / 255, .75
    at = np.argwhere(white + grey > .2)
    lo, hi = at.min(0) - 6, at.max(0) + 7
    q = np.meshgrid(*[lo[i] + np.arange(int((hi[i] - lo[i]) / fine)) * fine for i in range(3)], indexing='ij')
    take = lambda v: ndi.map_coordinates(v, q, order=1, mode='nearest')
    core, tissue = take(white) > .45, take(white + grey) > .5
    x, y, z = (a + c for a, c in zip(q, corner))
    part, _ = ndi.label(core)
    size = np.bincount(part.ravel())
    size[0] = 0
    core = part == size.argmax()
    whole = (np.where(tissue, .5, -.5) - ndi.distance_transform_edt(tissue) + ndi.distance_transform_edt(~tissue)) * fine
    cortex = np.maximum(ndi.distance_transform_edt(~core) * fine - 2.4, whole)
    # Only the outer folds are rebuilt. Further in, and in the cerebellum and brain stem, all tissue counts: that is where the
    # hippocampus, the thalamus and the other deep grey matter lie.
    inside = ndi.distance_transform_edt(ndi.binary_fill_holes(ndi.binary_closing(tissue, iterations=14))) * fine
    low = ((z < -14) & (y < -36)) | ((z < -22) & (np.abs(x) < 18) & (y < -14))
    deep = np.maximum(ramp(10, 15, inside), ramp(.35, .65, ndi.gaussian_filter(low.astype(f4), 1.2)))
    f = cortex * (1 - deep) + np.minimum(cortex, whole + .3) * deep
    return scan, corner, ndi.gaussian_filter(f, .6).astype(f4), lo + corner, fine


def slices(scan, corner, f, lo, fine):
    """Both volumes on one coarser grid, as tones from 0 to 255."""
    mid, n = np.array([1.8, -14, (LOW + HIGH) / 2]), [int(np.ceil(s / STEP / 2) * 2) for s in (148, 186, HIGH - LOW + 2)]
    axes = [c + (np.arange(k) - (k - 1) / 2) * STEP for c, k in zip(mid, n)]
    p = np.meshgrid(*axes, indexing='ij')
    v = ndi.map_coordinates(ndi.gaussian_filter(scan, .6), [a - c for a, c in zip(p, corner)], order=1) / 236
    v = v + .7 * (v - ndi.gaussian_filter(v, 1.8))            # a little extra contrast, as a radiologist would set it
    d = ndi.map_coordinates(f, [(a - c) / fine for a, c in zip(p, lo)], order=1, cval=9)
    tone = np.clip((v - .6) / .34, 0, 1)
    tone = np.where(d > 2, ndi.gaussian_filter(np.where(d < .6, tone, 0), 3), tone)              # nothing to draw outside, so nothing to store
    return n, [float(a[0] - STEP / 2) for a in axes], tone * 255, np.clip(128 + d * 40, 0, 255)


def outside(f, lo, fine):
    """The dots of the surface from one side: [right, up, height, height of the cut from which it is hidden, light]."""
    a, b = np.radians(VIEW)
    back = np.array([np.sin(a) * np.cos(b), np.cos(a) * np.cos(b), np.sin(b)])
    right = np.array([-np.cos(a), np.sin(a), 0])
    up = np.cross(back, right)
    away = lambda p: ndi.map_coordinates(f, ((p - lo) / fine).T, order=1, mode='constant', cval=40)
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
    p = np.concatenate(found)
    r = np.random.default_rng(17)
    p = (p + r.uniform(-.5, .5, p.shape))[r.permutation(len(p))] * fine + lo
    slope = lambda q, h=.9: np.stack([away(q + np.eye(3)[i] * h) - away(q - np.eye(3)[i] * h) for i in range(3)], 1) + 1e-6
    for _ in range(2):                                       # put them back on the surface
        g = slope(p)
        p = p - g * (away(p) / ((g ** 2).sum(1) / 1.8))[:, None]
    n = slope(p)
    n /= np.linalg.norm(n, axis=1)[:, None]
    facing = n @ back
    keep = (facing > .02) & (np.abs(away(p)) < .5)
    p, n, facing = p[keep], n[keep], facing[keep]

    def walk(to, start, far, reach=1e3):
        """Goes from every point towards `to`. Returns how free the way is, and the height at which it is first blocked."""
        free, stop, t = np.ones(len(p)), np.full(len(p), 1e3), np.full(len(p), start)
        for _ in range(90):
            q = p + n * .7 + to * t[:, None]
            on = (t < far) & (q[:, 2] < p[:, 2] + reach)
            if not on.any():
                break
            d = np.where(on, away(q), 40)
            free = np.where(on, np.minimum(free, .5 + 6 * d / t), free)
            stop = np.where((free < .35) & (stop > 900), q[:, 2], stop)
            t = t + np.maximum(d * .9, .9)
        return np.clip(free, 0, 1), stop

    seen, hidden = walk(back, 1.2, 210)
    lamp = -.52 * right + .6 * up + .6 * back
    lamp /= np.linalg.norm(lamp)
    lit, _ = walk(lamp, 1.5, 60, 15)
    soft = back * .9 - .1 * right - .35 * up
    fill = np.maximum(n @ (soft / np.linalg.norm(soft)), 0)
    open_ = 1 - np.clip((1.6 - away(p + n * 1.6)) * .34 + (4 - away(p + n * 4)) * .15 + (6.2 - np.minimum(away(p + n * 7.5), 6.2)) * .06, 0, 1)
    light = open_ * (.06 + .98 * np.maximum(n @ lamp, 0) ** 1.35 * lit + .5 * fill ** 2 + .3 * (1 - facing) ** 3) * ramp(0, .22, facing)
    light = np.where(hidden > 900, light * seen, light)
    keep = (light > .05 + r.random(len(p)) * .13) & (hidden > p[:, 2] + 1.5) & (hidden > LOW) & (p[:, 2] < HIGH + 8)
    p, light, hidden = p[keep], light[keep], hidden[keep]
    i, steps = scatter(p, [2.2, 1.95, 1.75, 1.6, 1.45, 1.32, 1.2, 1.1, 1.0], r)
    return np.stack([p[i] @ right, p[i] @ up, p[i][:, 2], hidden[i], light[i]], 1), steps, right, up


def main():
    scan, corner, f, lo, fine = load()
    n, origin, tone, shape = slices(scan, corner, f, lo, fine)
    (tone, cols), (shape, _) = sheet(tone, 40), sheet(shape, 60)
    dots, steps, right, up = outside(f, lo, fine)
    # six bytes for a dot: 12 bits each for right and up in sixteenths of a millimetre, then height, hidden from, light
    x, y = (np.clip(np.round(dots[:, k] * 16) + 2048, 0, 4095).astype(int) for k in (0, 1))
    z, h = (np.clip(np.round((dots[:, k] - LOW) * 1.75 + 1), 0, 255).astype(int) for k in (2, 3))
    s = np.clip(np.round(np.minimum(dots[:, 4], 1) * 255), 1, 255).astype(int)
    pack = np.stack([x >> 4, (x & 15) << 4 | y >> 8, y & 255, z, h, s], 1).astype(np.uint8)
    out = pathlib.Path(__file__).resolve().parent.parent / 'public/volumes/brain.js'
    note = 'ICBM 152 T1 template, Copyright (C) 1993-2009 Louis Collins, McConnell Brain Imaging Centre, Montreal Neurological Institute, McGill University. See LICENSES.txt.'
    data = dict(n=n, step=STEP, origin=[round(v, 3) for v in origin], cols=cols, low=LOW, right=[round(float(v), 5) for v in right], up=[round(float(v), 5) for v in up],
                steps=steps, scan=tone, shape=shape, dots=base64.b64encode(pack.tobytes()).decode())
    out.write_text(f'/* {note} */\nwindow.BRAIN=' + json.dumps(data, separators=(',', ':')))
    print(n, f'{len(dots)} dots', steps, *(f'{len(v) // 1024} KB' for v in (tone, shape, data["dots"])), f'all {out.stat().st_size // 1024} KB')


if __name__ == '__main__':
    main()
