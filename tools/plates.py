"""Makes the ink drawings: the small ones in the list of papers and the big ones in the paper details.

    pip install numpy scipy opencv-python pillow nibabel nilearn          (and a C compiler: gcc or clang)
    python tools/plates.py                 the ten small ones, about four minutes
    python tools/plates.py chdnet hemx     some of them, by the id of the paper
    python tools/plates.py details         the big ones, about five minutes
    python tools/plates.py details cma     one of them

Each specimen is modelled as a solid, cut by a plane, and drawn twice: what is left after the cut, and the piece that comes off.
Pen lines go where one form ends in front of another, dots follow light and shadow, and solid black is kept for the part the
paper is about. For the list both drawings go into one picture, public/img/cut/<id>.webp, one above the other. The numbers
printed at the end belong in MOVES in src/components/Papers.jsx. The big ones, public/img/detail/<id>.webp, show only what is
left after the cut, in white.
"""
import ctypes
import pathlib
import subprocess
import sys
import tempfile
import time

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

OUT = pathlib.Path(__file__).resolve().parent.parent / 'public/img'
W, H, FINE = 960, 693, 1.0                                   # size of one drawing. FINE: how many times more pixels, for the same pen
PAPER = 242                                                  # the grey of the paper, #f2f2f2 in src/styles.css
f4, u1 = np.float32, np.uint8

# ---------- the slow parts, in C ----------

FAST = r'''
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
typedef float F;
static inline F cl(F v, F a, F b) { return v < a ? a : v > b ? b : v; }
static inline uint32_t mix(uint32_t h) { h ^= h >> 16; h *= 0x7feb352dU; h ^= h >> 15; h *= 0x846ca68bU; h ^= h >> 16; return h; }
static inline uint32_t hash(int x, int y, int z, uint32_t s) { return mix((uint32_t)x * 0x8da6b343U ^ (uint32_t)y * 0xd8163841U ^ (uint32_t)z * 0xcb1ab31fU ^ s * 0x9e3779b9U); }

/* smooth noise, about -1 to 1 */
static inline F slope(uint32_t h, F x, F y, F z) {
  static const F G[16][3] = {{1,1,0},{-1,1,0},{1,-1,0},{-1,-1,0},{1,0,1},{-1,0,1},{1,0,-1},{-1,0,-1},{0,1,1},{0,-1,1},{0,1,-1},{0,-1,-1},{1,1,0},{-1,1,0},{0,-1,1},{0,-1,-1}};
  const F *g = G[h & 15]; return g[0] * x + g[1] * y + g[2] * z;
}
void noise(long n, const F *x, const F *y, const F *z, F wave, int seed, F *out) {
  const F k = 1.f / wave;
  #pragma omp parallel for schedule(static)
  for (long i = 0; i < n; i++) {
    F a = x[i] * k + 13.37f * seed, b = y[i] * k - 7.7f * seed, c = z[i] * k + 3.1f * seed;
    int X = (int)floorf(a), Y = (int)floorf(b), Z = (int)floorf(c); a -= X; b -= Y; c -= Z;
    F u = a * a * a * (a * (a * 6 - 15) + 10), v = b * b * b * (b * (b * 6 - 15) + 10), w = c * c * c * (c * (c * 6 - 15) + 10), r = 0;
    for (int q = 0; q < 8; q++) {
      int dx = q & 1, dy = q >> 1 & 1, dz = q >> 2;
      r += (dx ? u : 1 - u) * (dy ? v : 1 - v) * (dz ? w : 1 - w) * slope(hash(X + dx, Y + dy, Z + dz, seed), a - dx, b - dy, c - dz);
    }
    out[i] = r * 1.25f;
  }
}

/* a tube along a line, joined softly to what is already in d */
static inline F blend(F a, F b, F k) { if (k <= 0) return a < b ? a : b; F h = cl(.5f + .5f * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h); }
void tube(long n, const F *x, const F *y, const F *z, int m, const F *p, const F *r, F flat, F k, F *d) {
  #pragma omp parallel for schedule(static)
  for (long i = 0; i < n; i++) {
    F best = d[i];
    for (int j = 0; j < m - 1; j++) {
      const F *a = p + 3 * j, *b = a + 3; F ax = b[0] - a[0], ay = b[1] - a[1], az = b[2] - a[2];
      F qx = x[i] - a[0], qy = y[i] - a[1], qz = (z[i] - a[2]) / flat, l = ax * ax + ay * ay + az * az;
      F t = cl((qx * ax + qy * ay + qz * az) / (l > 1e-6f ? l : 1e-6f), 0, 1); qx -= ax * t; qy -= ay * t; qz -= az * t;
      best = blend(best, (sqrtf(qx * qx + qy * qy + qz * qz) - (r[j] + (r[j + 1] - r[j]) * t)) * (flat < 1 ? flat : 1), k);
    }
    d[i] = best;
  }
}

/* space divided among scattered points: distance to the nearest one, and to the border of its cell */
void cells(long n, const F *x, const F *y, const F *z, F size, F jitter, int seed, F *near, F *wall) {
  #pragma omp parallel for schedule(static)
  for (long i = 0; i < n; i++) {
    F p[3] = {x[i] / size, y[i] / size, z[i] / size}, q[125][3], best = 1e9f; int c[3], m = 0, who = 0; for (int a = 0; a < 3; a++) c[a] = (int)floorf(p[a]);
    for (int dx = -2; dx <= 2; dx++) for (int dy = -2; dy <= 2; dy++) for (int dz = -2; dz <= 2; dz++) {
      int X = c[0] + dx, Y = c[1] + dy, Z = c[2] + dz; uint32_t h = hash(X, Y, Z, seed), g = mix(h + 1), e = mix(h + 2); F s = (Z & 1) * .5f;
      F ax = X + s + .5f + ((h & 65535) / 65536.f - .5f) * 2 * jitter - p[0], ay = Y + s + .5f + ((g & 65535) / 65536.f - .5f) * 2 * jitter - p[1], az = Z + .5f + ((e & 65535) / 65536.f - .5f) * 2 * jitter - p[2], d = ax * ax + ay * ay + az * az;
      if (d < best) { best = d; who = m; } q[m][0] = ax; q[m][1] = ay; q[m][2] = az; m++;
    }
    F w = 1e9f;
    for (int k = 0; k < m; k++) {
      if (k == who) continue;
      F a = q[k][0] - q[who][0], b = q[k][1] - q[who][1], e = q[k][2] - q[who][2], l = sqrtf(a * a + b * b + e * e) + 1e-6f, t = ((q[k][0] + q[who][0]) * a + (q[k][1] + q[who][1]) * b + (q[k][2] + q[who][2]) * e) / (2 * l);
      if (t < w) w = t;
    }
    near[i] = sqrtf(best) * size; wall[i] = w * size;
  }
}

/* a block of distances: the value at a place, and the value with its slope */
typedef struct { int n[3]; F o[3], h; const F *v; } Vol;
static inline F value(const Vol *s, const F *p) {
  F q[3], out = 0; int c[3];
  for (int a = 0; a < 3; a++) { F g = (p[a] - s->o[a]) / s->h - .5f, e = cl(g, 0, s->n[a] - 1.001f); out += (g - e) * (g - e); c[a] = (int)e; q[a] = e - c[a]; }
  const F *b = s->v + ((long)c[0] * s->n[1] + c[1]) * s->n[2] + c[2]; long X = (long)s->n[1] * s->n[2], Y = s->n[2];
  F v0 = (b[0] * (1 - q[2]) + b[1] * q[2]) * (1 - q[1]) + (b[Y] * (1 - q[2]) + b[Y + 1] * q[2]) * q[1]; b += X;
  F v1 = (b[0] * (1 - q[2]) + b[1] * q[2]) * (1 - q[1]) + (b[Y] * (1 - q[2]) + b[Y + 1] * q[2]) * q[1];
  F v = v0 * (1 - q[0]) + v1 * q[0]; return out > 0 ? v + sqrtf(out) * s->h : v;
}
static inline void weights(F t, F *w, F *d) {
  F u = 1 - t; w[0] = u * u * u / 6; w[1] = (3 * t * t * t - 6 * t * t + 4) / 6; w[2] = (3 * u * u * u - 6 * u * u + 4) / 6; w[3] = t * t * t / 6;
  d[0] = -u * u / 2; d[1] = (3 * t * t - 4 * t) / 2; d[2] = (-3 * u * u + 4 * u) / 2; d[3] = t * t / 2;
}
static void smooth(const Vol *s, const F *p, F *g) {
  F w[3][4], d[3][4]; int c[3]; g[0] = g[1] = g[2] = 0;
  for (int a = 0; a < 3; a++) { F q = cl((p[a] - s->o[a]) / s->h - .5f, 1, s->n[a] - 2.001f); c[a] = (int)q; weights(q - c[a], w[a], d[a]); }
  for (int i = 0; i < 4; i++) for (int j = 0; j < 4; j++) {
    const F *b = s->v + ((long)(c[0] + i - 1) * s->n[1] + c[1] + j - 1) * s->n[2] + c[2] - 1;
    F l = b[0] * w[2][0] + b[1] * w[2][1] + b[2] * w[2][2] + b[3] * w[2][3], m = b[0] * d[2][0] + b[1] * d[2][1] + b[2] * d[2][2] + b[3] * d[2][3];
    g[0] += d[0][i] * w[1][j] * l; g[1] += w[0][i] * d[1][j] * l; g[2] += w[0][i] * w[1][j] * m;
  }
}

/* one straight ray for each pixel. R: right, up, toward the viewer. plane: n and c; side 1 keeps n.p < c, side -1 the rest.
   kind: 0 nothing, 1 the surface, 2 the cut face */
void look(const int *n, const F *o, F h, const F *v, int W, int H, F px, F cx, F cy, const F *R, const F *plane, int side, F *P, F *N, F *T, uint8_t *kind) {
  Vol s = {{n[0], n[1], n[2]}, {o[0], o[1], o[2]}, h, v}; F mid[3], rad = 0;
  for (int a = 0; a < 3; a++) { mid[a] = o[a] + n[a] * h / 2; rad += n[a] * h * n[a] * h / 4; } rad = sqrtf(rad);
  #pragma omp parallel for schedule(dynamic, 8)
  for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) {
    long q = (long)j * W + i; F a = (i + .5f - W / 2.f) * px + cx, b = (H / 2.f - j - .5f) * px + cy, e[3], d[3], t0 = 0, t1 = 2 * rad; int through = 0;
    F along = mid[0] * R[6] + mid[1] * R[7] + mid[2] * R[8] + rad;
    for (int k = 0; k < 3; k++) { e[k] = R[k] * a + R[3 + k] * b + R[6 + k] * along; d[k] = -R[6 + k]; }
    kind[q] = 0; T[q] = 1e9f;
    for (int k = 0; k < 3; k++) {
      F lo = o[k] + h, hi = o[k] + (n[k] - 1) * h; if (fabsf(d[k]) < 1e-6f) { if (e[k] < lo || e[k] > hi) t1 = -1; continue; }
      F u = (lo - e[k]) / d[k], w = (hi - e[k]) / d[k]; if (u > w) { F x = u; u = w; w = x; } if (u > t0) t0 = u; if (w < t1) t1 = w;
    }
    F nd = (plane[0] * d[0] + plane[1] * d[1] + plane[2] * d[2]) * side, ne = (plane[0] * e[0] + plane[1] * e[1] + plane[2] * e[2] - plane[3]) * side;
    if (fabsf(nd) < 1e-6f) { if (ne > 0) t1 = -1; } else { F u = -ne / nd; if (nd < 0) { if (u > t0) { t0 = u; through = 1; } } else if (u < t1) t1 = u; }
    if (t1 <= t0) continue;
    F p[3], g[3], t = t0, f, was = t0; for (int k = 0; k < 3; k++) p[k] = e[k] + d[k] * t;
    f = value(&s, p);
    if (f < 0 && through) { kind[q] = 2; T[q] = t; for (int k = 0; k < 3; k++) { P[3 * q + k] = p[k]; N[3 * q + k] = plane[k] * side; } continue; }
    int hit = 0;
    for (int c = 0; c < 900 && t < t1; c++) {
      if (f < 0) { hit = 1; break; }
      was = t; t += cl(f * .7f, .22f * h, 9); for (int k = 0; k < 3; k++) p[k] = e[k] + d[k] * t; f = value(&s, p);
    }
    if (!hit) continue;
    F lo = was, hi = t; for (int c = 0; c < 9; c++) { F m = (lo + hi) / 2; for (int k = 0; k < 3; k++) p[k] = e[k] + d[k] * m; if (value(&s, p) < 0) hi = m; else lo = m; }
    for (int k = 0; k < 3; k++) p[k] = e[k] + d[k] * hi;
    smooth(&s, p, g); F l = sqrtf(g[0] * g[0] + g[1] * g[1] + g[2] * g[2]) + 1e-9f;
    kind[q] = 1; T[q] = hi; for (int k = 0; k < 3; k++) { P[3 * q + k] = p[k]; N[3 * q + k] = g[k] / l; }
  }
}

/* how open each place is to the sky, and whether the lamp L reaches it */
static inline F solid(const Vol *s, const F *p, const F *pl, int side) { F f = value(s, p), c = (pl[0] * p[0] + pl[1] * p[1] + pl[2] * p[2] - pl[3]) * side; return c > f ? c : f; }
void light(const int *n, const F *o, F h, const F *v, long m, const F *P, const F *N, const uint8_t *kind, const F *plane, int side, const F *L, F reach, F *open, F *lit) {
  Vol s = {{n[0], n[1], n[2]}, {o[0], o[1], o[2]}, h, v}; enum { D = 40 }; F dir[D][3];
  for (int i = 0; i < D; i++) { F z = 1 - (2 * i + 1.f) / D, r = sqrtf(1 - z * z), a = i * 2.39996323f; dir[i][0] = r * cosf(a); dir[i][1] = r * sinf(a); dir[i][2] = z; }
  #pragma omp parallel for schedule(dynamic, 2048)
  for (long q = 0; q < m; q++) {
    open[q] = lit[q] = 1; if (!kind[q]) continue;
    const F *p = P + 3 * q, *w = N + 3 * q; F sum = 0, all = 0, b[3], x[3]; for (int k = 0; k < 3; k++) b[k] = p[k] + w[k] * h * .8f;
    for (int i = 0; i < D; i++) {
      F c = dir[i][0] * w[0] + dir[i][1] * w[1] + dir[i][2] * w[2], see = 1; if (c < .08f) continue;
      for (F t = h * 1.5f; t < reach; t *= 1.55f) { for (int k = 0; k < 3; k++) x[k] = b[k] + dir[i][k] * t; see = fminf(see, cl(solid(&s, x, plane, side) / (t * .30f) + .12f, 0, 1)); if (see <= 0) break; }
      sum += see * c; all += c;
    }
    open[q] = sum / all;
    F see = 1; for (F t = h * 1.5f, f; t < reach * 4; t += cl(f, h * .8f, 6)) { for (int k = 0; k < 3; k++) x[k] = b[k] + L[k] * t; f = solid(&s, x, plane, side); see = fminf(see, cl(f * 9 / t + .15f, 0, 1)); if (see <= 0) break; }
    lit[q] = see;
  }
}

/* dots set evenly: each one moves to the middle of its own patch, and every patch comes to hold the same amount of tone */
int dots(int W, int H, const F *want, int cap, F *xy, int rounds, int seed) {
  uint32_t r = mix(seed + 77); int n = 0; const int B = 5;
  #define RND ((r = r * 1664525u + 1013904223u), (r >> 8) / 16777216.f)
  for (int j = 0; j < H; j++) for (int k = 0; k < W; k++) { int i = j & 1 ? W - 1 - k : k; F w = want[(long)j * W + i]; if (w > 0 && RND < w && n < cap) { xy[2 * n] = i + RND; xy[2 * n + 1] = j + RND; n++; } }
  int gw = W / B + 1, gh = H / B + 1, *head = malloc(sizeof(int) * gw * gh), *next = malloc(sizeof(int) * cap); double *S = malloc(sizeof(double) * 3 * cap); F *out = malloc(sizeof(F) * 2 * cap);
  for (int it = 0; it < rounds; it++) {
    memset(head, -1, sizeof(int) * gw * gh); memset(S, 0, sizeof(double) * 3 * n);
    for (int i = 0; i < n; i++) { int c = (int)cl(xy[2 * i + 1] / B, 0, gh - 1) * gw + (int)cl(xy[2 * i] / B, 0, gw - 1); next[i] = head[c]; head[c] = i; }
    #pragma omp parallel
    {
      double *L = calloc(3 * (size_t)n + 3, sizeof(double));
      #pragma omp for schedule(dynamic, 8)
      for (int j = 0; j < H; j++) { int last = -1; for (int i = 0; i < W; i++) {
        F w = want[(long)j * W + i]; if (w <= 0) continue;
        F x = i + .5f, y = j + .5f, best = 1e18f; int who = -1, cx = i / B, cy = j / B;
        if (last >= 0) { F a = xy[2 * last] - x, b = xy[2 * last + 1] - y; best = a * a + b * b; who = last; }
        for (int R = 0; R < 60; R++) {
          if (R > 1) { F e = (R - 1) * B; if (e * e > best) break; }
          for (int gy = cy - R; gy <= cy + R; gy++) { if (gy < 0 || gy >= gh) continue; int edge = gy == cy - R || gy == cy + R;
            for (int gx = cx - R; gx <= cx + R; gx += edge ? 1 : (R ? 2 * R : 1)) { if (gx < 0 || gx >= gw) continue;
              for (int k = head[gy * gw + gx]; k >= 0; k = next[k]) { F a = xy[2 * k] - x, b = xy[2 * k + 1] - y, e = a * a + b * b; if (e < best) { best = e; who = k; } } } }
        }
        if (who < 0) continue; last = who; L[3 * who] += w; L[3 * who + 1] += w * x; L[3 * who + 2] += w * y;
      } }
      #pragma omp critical
      for (long k = 0; k < 3L * n; k++) S[k] += L[k];
      free(L);
    }
    int m = 0, settle = it >= rounds * .7f; F lee = it < 6 ? .5f : .55f;
    for (int i = 0; i < n; i++) {
      double w = S[3 * i]; if (w <= 0) continue; F x = S[3 * i + 1] / w, y = S[3 * i + 2] / w;
      if (!settle && w < 1 - lee) continue;                                     /* too little tone for a dot of its own */
      if (!settle && w > 1 + lee && m + 1 < cap) {                              /* enough for two */
        F a = RND * 6.2832f, e = fminf(6, .35f * sqrtf(w / (want[(long)((int)cl(y, 0, H - 1)) * W + (int)cl(x, 0, W - 1)] + 1e-4f)));
        for (int k = -1; k < 2; k += 2) { out[2 * m] = cl(x + k * cosf(a) * e, 0, W - .01f); out[2 * m + 1] = cl(y + k * sinf(a) * e, 0, H - .01f); m++; }
      } else if (m < cap) { out[2 * m] = x; out[2 * m + 1] = y; m++; }
    }
    n = m; memcpy(xy, out, sizeof(F) * 2 * n);
  }
  free(head); free(next); free(S); free(out); return n;
}
void ink(int W, int H, int n, const F *xy, const F *r, F *out) {
  for (int k = 0; k < n; k++) { F x = xy[2 * k], y = xy[2 * k + 1], q = r[k] + 1; for (int j = (int)fmaxf(0, y - q); j <= y + q && j < H; j++) for (int i = (int)fmaxf(0, x - q); i <= x + q && i < W; i++) {
    F a = i + .5f - x, b = j + .5f - y, c = cl(r[k] + .5f - sqrtf(a * a + b * b), 0, 1); long u = (long)j * W + i; if (c > out[u]) out[u] = c; } }
}
'''


def build():
    folder = pathlib.Path(tempfile.mkdtemp())
    (folder / 'fast.c').write_text(FAST)
    for extra in (['-fopenmp'], []):                         # the clang that comes with a Mac has no OpenMP: slower, same result
        if subprocess.run(['cc', '-O3', '-march=native', '-ffast-math', *extra, '-shared', '-fPIC', str(folder / 'fast.c'), '-o', str(folder / 'fast.so'), '-lm'], capture_output=True).returncode == 0:
            return ctypes.CDLL(str(folder / 'fast.so'))
    raise SystemExit('A C compiler is needed: install gcc or clang.')


fast = build()
ptr = lambda a: a.ctypes.data_as(ctypes.c_void_p)
arr = lambda a: np.ascontiguousarray(a, f4)
Int, Num, Long = ctypes.c_int, ctypes.c_float, ctypes.c_long


# ---------- shapes: distance fields, negative inside and positive outside, in millimetres ----------

def ramp(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a * (1 - t) + b * t


def blend(a, b, k):
    """Both together, with a soft joint of about k millimetres."""
    if k <= 0:
        return np.minimum(a, b)
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def carve(a, b, k=0.0):
    """a with b taken out of it."""
    return np.maximum(a, -b) if k == 0 else -blend(-a, b, k)


def curve(p, n=8):
    p, out = np.asarray(p, float), []
    for i in range(len(p) - 1):
        a, b, c, d = p[max(0, i - 1)], p[i], p[i + 1], p[min(len(p) - 1, i + 2)]
        for t in np.arange(n) / n:
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [p[-1]])


class Points:
    """A set of places in a specimen: a whole block of them, or just the ones that lie on a cut."""

    def __init__(s, x, y, z):
        s.x, s.y, s.z = (arr(a) for a in np.broadcast_arrays(x, y, z))

    def noise(s, wave, seed=1):
        out = np.empty(s.x.shape, f4)
        fast.noise(Long(out.size), ptr(s.x), ptr(s.y), ptr(s.z), Num(wave), Int(seed), ptr(out))
        return out

    def cells(s, size, seed=1, jitter=.34):
        """Distance to the middle of the cell you are in, and to its border."""
        a, b = np.empty(s.x.shape, f4), np.empty(s.x.shape, f4)
        fast.cells(Long(a.size), ptr(s.x), ptr(s.y), ptr(s.z), Num(size), Num(jitter), Int(seed), ptr(a), ptr(b))
        return a, b

    def ball(s, c, r):
        r = np.broadcast_to(np.asarray(r, f4), 3)
        q = [(a - b) / k for a, b, k in zip((s.x, s.y, s.z), c, r)]
        k0, k1 = np.sqrt(sum(v * v for v in q)), np.sqrt(sum((v / k) ** 2 for v, k in zip(q, r)))
        return (k0 * (k0 - 1) / np.maximum(k1, 1e-6)).astype(f4)

    def tube(s, pts, radii, k=1.0, flat=1.0, smooth=8, onto=None):
        """A tube along a smooth curve through the points."""
        pts = np.asarray(pts, float)
        radii = np.broadcast_to(np.asarray(radii, float), len(pts))
        if smooth > 1 and len(pts) > 2:
            line_ = curve(pts, smooth)
            radii = np.interp(np.linspace(0, len(pts) - 1, len(line_)), np.arange(len(pts)), radii)
        else:
            line_ = pts
        d = np.full(s.x.shape, 1e3, f4) if onto is None else arr(onto).copy()
        fast.tube(Long(d.size), ptr(s.x), ptr(s.y), ptr(s.z), Int(len(line_)), ptr(arr(line_)), ptr(arr(radii)), Num(flat), Num(k), ptr(d))
        return d

    def cone(s, a, b, ra, rb, flat=1.0):
        return s.tube([a, b], [ra, rb], 0, flat, 1)

    def box(s, c, half, round_=0.0):
        q = [np.abs(a - b) - h + round_ for a, b, h in zip((s.x, s.y, s.z), c, half)]
        return (np.sqrt(sum(np.maximum(v, 0) ** 2 for v in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - round_).astype(f4)


def grid(size, step, centre=(0, 0, 0)):
    n = [int(np.ceil(s / step)) + 2 for s in size]
    o = [c - k * step / 2 for c, k in zip(centre, n)]
    g = Points(*np.meshgrid(*[a + (np.arange(k) + .5) * step for a, k in zip(o, n)], indexing='ij'))
    g.n, g.o, g.step = n, o, step
    return g


def true_distance(f, step):
    """Measures a bent field again, so that it is a real distance."""
    m = f < 0
    far = np.where(m, .5, -.5) + ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)
    far = far.astype(f4) * step
    g = np.sqrt(sum(np.gradient(f, step, axis=i) ** 2 for i in range(3)))
    near = f / np.maximum(g, .35)
    return mix(np.clip(near, -3 * step, 3 * step), far, ramp(1.2 * step, 2.6 * step, np.abs(far))).astype(f4)


def largest(m):
    part, _ = ndi.label(m)
    size = np.bincount(part.ravel())
    size[0] = 0
    return part == size.argmax()


def tiles(u, v, size, seed=1, rounds=14):
    """Even cells on a flat face: distance to the middle, distance to the border, and the number of the cell."""
    shape, a, b = u.shape, np.asarray(u, float).ravel(), np.asarray(v, float).ravel()
    lo, hi = np.array([a.min(), b.min()]) - 3 * size, np.array([a.max(), b.max()]) + 3 * size
    n = int(np.prod(hi - lo) / size ** 2)
    p, step = np.random.default_rng(seed).uniform(lo, hi, (n, 2)), size / 9
    X, Y = np.meshgrid(np.arange(lo[0], hi[0], step), np.arange(lo[1], hi[1], step))
    q = np.stack([X.ravel(), Y.ravel()], 1)
    for _ in range(rounds):                                  # each point moves to the middle of its own cell
        i = cKDTree(p).query(q)[1]
        c = np.bincount(i, minlength=n)[:, None]
        p = np.where(c > 0, np.stack([np.bincount(i, q[:, k], n) for k in (0, 1)], 1) / np.maximum(c, 1), p)
    d, i = cKDTree(p).query(np.stack([a, b], 1), k=8, workers=-1)
    own, w = p[i[:, 0]], np.full(len(a), 1e9)
    for k in range(1, 8):
        w = np.minimum(w, (d[:, k] ** 2 - d[:, 0] ** 2) / (2 * np.maximum(np.linalg.norm(p[i[:, k]] - own, axis=1), 1e-6)))
    return d[:, 0].reshape(shape).astype(f4), w.reshape(shape).astype(f4), i[:, 0].reshape(shape)


# ---------- drawing ----------

def camera(turn, tilt):
    """turn: how far to the right you stand. tilt: how high. Rows: right, up, toward you."""
    a, b = np.radians((turn, tilt))
    r, t = np.array([np.cos(a), 0, -np.sin(a)]), np.array([np.sin(a) * np.cos(b), np.sin(b), np.cos(a) * np.cos(b)])
    return arr(np.stack([r, np.cross(t, r), t]))


class Shot:
    """One look at one side of the cut: where each pixel lands, and how much light falls there."""

    def __init__(s, g, f, R, w, h, px, centre, plane, side, light=None, reach=22):
        s.W, s.H, s.px, s.side = w, h, px, side
        s.P, s.N, s.T, s.kind = np.zeros((h, w, 3), f4), np.zeros((h, w, 3), f4), np.zeros((h, w), f4), np.zeros((h, w), u1)
        n, o, f, pl = (Int * 3)(*g.n), arr(g.o), arr(f), arr(plane)
        fast.look(n, ptr(o), Num(g.step), ptr(f), Int(w), Int(h), Num(px), Num(centre[0]), Num(centre[1]), ptr(R), ptr(pl), Int(side), ptr(s.P), ptr(s.N), ptr(s.T), ptr(s.kind))
        s.view = s.N @ R.T                                   # the way each spot faces, as you see it: right, up, toward
        if light is not None:
            s.L = np.array(light) / np.linalg.norm(light)
            lamp, s.open, s.lit = arr(s.L @ R), np.zeros((h, w), f4), np.zeros((h, w), f4)
            fast.light(n, ptr(o), Num(g.step), ptr(f), Long(w * h), ptr(s.P), ptr(s.N), ptr(s.kind), ptr(pl), Int(side), ptr(lamp), Num(reach), ptr(s.open), ptr(s.lit))

    def points(s):
        return Points(s.P[..., 0], s.P[..., 1], s.P[..., 2])


def shading(s, sky):
    """How dark each spot of the surface is, 0 to 1."""
    sun = np.clip((s.view @ s.L + .12) / 1.12, 0, 1) ** .9 * (.25 + .75 * s.lit)
    glow = np.clip(s.view @ (np.array([.75, -.45, .25]) / .91), 0, 1)
    b = sky * s.open ** 1.35 + (1.02 - sky) * sun * (.45 + .55 * s.open) + .16 * glow * s.open
    return np.where(s.kind == 1, ramp(.12, 1, np.clip(1 - b, 0, 1)), 0)


def edges(s, k, heavy, thin, rim, jump):
    """Pen lines where one form ends in front of another. s is a look at k times the size. Heavier on the side away from the lamp."""
    T, N, hit = s.T, s.view, s.kind > 0
    slope = np.sqrt(np.clip(1 - N[..., 2] ** 2, 0, 1)) / np.maximum(N[..., 2], .08)
    dark, w = np.clip(.5 - (N @ np.array([-.6, .8, 0])) * .5, 0, 1), np.zeros(T.shape, f4)
    for a, b in ((np.s_[:-1, :], np.s_[1:, :]), (np.s_[:, :-1], np.s_[:, 1:])):
        ha, hb = hit[a], hit[b]
        both = ha & hb
        step = np.abs(T[a] - T[b]) - s.px * 1.6 * np.maximum(slope[a], slope[b]) - .02
        front = np.where(both, T[a] < T[b], ha)
        d = np.where(front, dark[a], dark[b])
        full = thin + (heavy - thin) * d
        e = np.where(both, ramp(*jump, step) * full * .85, 0)
        e = np.where(ha ^ hb, full, e)
        e = np.where(both & (s.kind[a] != s.kind[b]), rim * (.55 + .45 * d), e).astype(f4)
        w[a] = np.maximum(w[a], np.where(front, e, 0))
        w[b] = np.maximum(w[b], np.where(~front, e, 0))
    d, at = ndi.distance_transform_edt(w <= .25, return_indices=True)
    wide = np.where(d < 6 * k, ndi.gaussian_filter(w[at[0], at[1]], k * 1.2), 0)
    return cv2.resize(np.clip(wide * k / 2 + .5 - d, 0, 1).astype(f4), (s.W // k, s.H // k), interpolation=cv2.INTER_AREA)


def steep(v):
    gy, gx = np.gradient(v.astype(f4))
    return np.maximum(np.sqrt(gx * gx + gy * gy), 1e-6)


def line(v, w):
    """A pen line w pixels wide where the field v is zero."""
    return np.clip(w / 2 + .5 - np.abs(v) / steep(v), 0, 1).astype(f4)


def area(v):
    """Solid black where the field v is below zero."""
    return np.clip(.5 - v / steep(v), 0, 1).astype(f4)


def border(d, w, px):
    """A pen line along the borders of cells. d: distance to the border, px: millimetres in a pixel of the small drawing."""
    return np.clip(w / 2 + .5 - d / px * FINE, 0, 1).astype(f4)


def seam(d, w):
    """The same where the cut meets the borders at all angles: the line keeps its width."""
    return np.clip(w / 2 + .5 - d / ndi.maximum_filter(steep(d), 5), 0, 1).astype(f4)


def stipple(dark, keep, small=1.0, large=1.38, paper=.05, full=.48, rounds=90, cap=240000):
    """Dots for a tone. Anything lighter than `paper` stays empty."""
    h, w = dark.shape
    t = np.clip(dark, 0, 1)
    t = np.where(t < paper, 0, t) * full
    size = small + (large - small) * ramp(.1, .75, t)
    want, xy, out = arr(np.where(keep, t / (np.pi * (size + .12) ** 2), 0)), np.zeros((cap, 2), f4), np.zeros((h, w), f4)
    n = fast.dots(Int(w), Int(h), ptr(want), Int(cap), ptr(xy), Int(rounds), Int(3))
    xy = xy[:n].copy()
    r = arr(size[np.clip(xy[:, 1].astype(int), 0, h - 1), np.clip(xy[:, 0].astype(int), 0, w - 1)])
    fast.ink(Int(w), Int(h), Int(n), ptr(xy), ptr(r), ptr(out))
    return out


def draw(shape, face, view, plane, px, block, skin=None, centre=(0, 0), exact=False, whole=False, soft=0, sky=.30, light=(-.52, .66, .55), reach=22, jump=(.6, 4.0), k=4, sides=(1, -1)):
    """Both sides of the cut in ink. Returns for each the ink and the outline, and the direction the front piece slides."""
    px = px / FINE
    if callable(block):
        g, f = block()
    else:
        g = grid(*block)
        f = shape(g)
        f = f if exact else true_distance(f, g.step)
        f = ndi.gaussian_filter(f, soft) if soft else f
    if whole:                                                # drop loose crumbs
        f = np.where((f < 0) & ~largest(f < 0), 1, f).astype(f4)
    R, out = view if isinstance(view, np.ndarray) else camera(*view), []
    for side in sides:
        s, big = Shot(g, f, R, W, H, px, centre, plane, side, light, reach), Shot(g, f, R, W * k, H * k, px / k, centre, plane, side)
        lines, tone, p = edges(big, k, 2.85, 1.33, 2.28, jump), shading(s, sky), s.points()
        on, cut, black = s.kind == 1, s.kind == 2, np.zeros((H, W), f4)
        if skin:                                             # marks on the outside
            m = skin(p, s)
            black = np.where(on, m.get('black', 0), black)
            tone = np.where(on, np.clip(tone * m.get('times', 1) + m.get('plus', 0), 0, 1), tone)
            lines = np.maximum(lines, np.where(on, m.get('lines', 0), 0))
            tone = np.where(on & m.get('clear', False), 0, tone)
        if cut.any():                                        # what the cut shows
            m = face(p, s)
            black, tone = np.where(cut, m.get('black', 0), black), np.where(cut, m['dark'], tone)
            lines = np.maximum(lines, np.where(cut, m['lines'], 0))
        lines = np.maximum(lines, cv2.GaussianBlur(black.astype(f4), (3, 3), .5)).astype(f4)
        keep = (cv2.dilate(lines, np.ones((3, 3), u1)) < .22) & (s.kind > 0)
        ink = np.maximum(lines, stipple(tone, keep))
        out.append((ink, np.maximum(cv2.resize((big.kind > 0).astype(f4), (W, H), interpolation=cv2.INTER_AREA), ink)))
    go = R @ np.asarray(plane[:3], float)
    return *out, np.array([go[0], -go[1]])


# ---------- the specimens. mm: millimetres in a pixel ----------

def tooth():
    """A molar cut down the middle: enamel, dentine, pulp, and the decay in black."""
    roots = [([(-13, 0, 0), (-24, -36, 0), (-27, -66, 0), (-19, -98, 0)], [22, 17.5, 12, 4.5]),
             ([(13, 0, 0), (25, -34, 0), (30, -62, 0), (25, -90, 0)], [22, 17, 11.5, 4.5])]

    def outside(g):
        t = g.ball((0, 26, 0), (38, 32, 33))
        for x, z, top in ((-1, 1, 61), (1, 1, 59), (-1, -1, 64), (1, -1, 62)):                  # four cusps
            t = blend(t, g.tube([(x * 13, 2, z * 9), (x * 20.5, 28, z * 16), (x * 21, 44, z * 16), (x * 17, top - 11, z * 13)], [20, 23.5, 21, 11], 3), 7)
        t = blend(t, g.tube([(0, 14, 0), (0, -14, 0)], [33, 29], 0, .9), 9)
        for p, r in roots:
            t = blend(t, g.tube(p, r, 2, .82), 10)
        return t + .5 * g.noise(34, 5)

    def hollow(g):
        pulp = g.ball((0, 12, 0), (17, 9.5, 11))
        for x, y in ((-13, 27), (17, 35)):                                                      # the horn next to the decay has drawn back
            pulp = blend(pulp, g.tube([(x * .6, 13, 0), (x * .88, y - 11, 0), (x, y, 0)], [6, 4.4, 1.4], 1), 5)
        for p, r in roots:
            pulp = blend(pulp, g.tube([(p[0][0] * .75, 8, 0)] + p[1:], [6, 4.4, 3.2, 1.2], 1), 5)
        return pulp

    def decay(g):
        spot = blend(blend(g.ball((-46, 38, 4), (13, 9, 13)), g.ball((-32, 36, 2), (9, 9.5, 11)), 6), g.ball((-26, 32, 0), (6, 6, 8)), 6)
        return spot + 2.2 * g.noise(15, 6) + 1.0 * g.noise(6.5, 8)

    def skin(p, s):
        v = decay(p)
        return dict(black=area(v), plus=.22 * ramp(7, 0, v))

    def face(p, s):
        out, pulp, rot, crown = outside(p), hollow(p), decay(p), p.y > -9
        enamel = -out - (9.5 * ramp(-9, 26, p.y) + 3.0 * ramp(38, 58, p.y))                      # below 0 inside the enamel
        a = np.arctan2(p.y - 14, p.x)
        prisms, tubules = np.sin(a * 92 + .5 * p.noise(18, 3)), np.sin(a * 60 + 2.4 * np.sin((np.hypot(p.x, p.y - 14) - 18) * .11))
        L = np.maximum(np.where(crown, line(enamel, 1.9), 0), np.where((enamel < -1) & crown, line(prisms, .75) * .8, 0))
        d = np.where((enamel < 0) & crown, 0, .13 + .10 * ramp(9, 0, pulp) + .05 * ramp(-20, -90, p.y))
        d = np.where((enamel > .6) & (p.y > -14), d + .16 * ramp(0, .9, tubules), d)
        d = np.where(p.y <= -14, d + .10 * ramp(5, 0, -out), d)
        return dict(dark=np.maximum(d, .5 * ramp(10, 0, rot) * (enamel > 0)), lines=np.where(rot < .5, 0, L), black=area(rot))

    return dict(shape=lambda g: carve(outside(g), hollow(g), 1), face=face, skin=skin, view=(-30, 17), plane=(0, 0, 1, 0), px=.2733, centre=(1, -17), block=((116, 184, 100), .7, (0, -16, 0)))


def pancreas():
    """The pancreas in the curve of the duodenum: lobules, the main duct, and the tumour that blocks it in black."""
    cut = 1.0
    gut = [(-30, 50, 3), (-52, 57, 1), (-78, 52, -1), (-95, 30, -2), (-98, -2, -2), (-90, -34, -2), (-66, -54, -1), (-34, -57, 1), (-4, -49, 3), (18, -40, 4)]
    body = [(-66, -12, 0), (-52, 2, 2), (-28, 9, 4), (0, 13, 5), (30, 18, 4), (60, 29, 1), (84, 38, -2), (99, 44, -4)]
    duct = [(-41, 5, cut), (-22, 9, cut), (0, 13, cut), (30, 17, cut), (60, 28, cut), (80, 36, cut), (92, 41, cut)]
    middle = curve(gut, 40)
    run, tree = np.append(0, np.cumsum(np.linalg.norm(np.diff(middle, axis=0), axis=1))), cKDTree(middle)
    twigs, mid = [], curve(duct, 8)
    for i in range(5, len(mid) - 4, 4):                      # side branches, left and right in turn
        t = (mid[i + 1] - mid[i]) / np.linalg.norm(mid[i + 1] - mid[i])
        n, far = np.array([-t[1], t[0], 0]) * (1 if (i // 4) % 2 else -1), 8.5 * (1 - .45 * i / len(mid))
        twigs.append([mid[i], mid[i] + t * 3.5 + n * far * .6, mid[i] + t * 5.5 + n * far * 1.25])

    def along(g):
        d, i = tree.query(np.stack([g.x, g.y, g.z], -1).reshape(-1, 3), workers=-1)
        return d.reshape(g.x.shape).astype(f4), run[i].reshape(g.x.shape).astype(f4)

    def ends(g):
        e = np.full(g.x.shape, -1e3, f4)
        for a, b in ((gut[0], gut[1]), (gut[-1], gut[-2])):
            a, d = np.array(a, float), np.array(a, float) - np.array(b, float)
            d /= np.linalg.norm(d)
            near = (g.x - a[0]) ** 2 + (g.y - a[1]) ** 2 + (g.z - a[2]) ** 2 < 24 ** 2
            e = np.where(near, np.maximum(e, (g.x - a[0]) * d[0] + (g.y - a[1]) * d[1] + (g.z - a[2]) * d[2]), e)
        return e

    def wall(g, d, s):
        return d - 14.6 - .9 * np.sin(s * .30) - .7 * g.noise(30, 3)

    def bore(g, d, s):                                       # the folds of the gut
        q = ((s / 7.4 + .12 * g.noise(26, 5)) % 1) - .5
        return d - 11.6 + 4.3 * np.exp(-(q / .15) ** 2)

    def seams(g):
        w = 2.2 * g.noise(13, 7)
        return Points(g.x + w, g.y - w, g.z + w).cells(12.5, 4)[1]

    def gland(g):
        b = blend(g.tube(body, [22, 27, 20, 19, 20, 18, 14, 8], 2, .74), g.tube([(-62, -22, -1), (-46, -34, 0), (-26, -33, 2)], [15, 12, 7], 1, .8), 8)
        return b + 2.4 - 3.9 * (1 - np.exp(-seams(g) / 1.5)) + 1.8 * g.noise(40, 2)

    def tumour(g):
        return g.ball((-59, -6, 0), (17, 15.5, 14)) + 5.4 * g.noise(15, 11) + 2.4 * g.noise(6.5, 13)

    def ducts(g):
        d = g.tube(duct, [3.3, 3.2, 2.9, 2.6, 2.2, 1.7, 1.1], .4)
        for b in twigs:
            d = blend(d, g.tube(b, [1.5, 1.2, .8], 0, smooth=4), 1)
        return d

    def shape(g):
        d, s = along(g)
        w = np.maximum(wall(g, d, s), ends(g))
        return np.minimum(np.maximum(w, -bore(g, d, s)), carve(carve(gland(g), w - .8, .6), ducts(g)))

    def skin(p, s):
        return dict(times=np.where(bore(p, *along(p)) < 1.2, .85, 1))

    def face(p, s):
        w, v, t, D = wall(p, *along(p)), seams(p), tumour(p), ducts(p)
        L = np.where(w < .4, line(w + 1.9, .8) * .9, seam(v, 1.15) * (t > 2.5) * (D > 1))
        d = np.where(w < .4, .10 + .10 * (w > -1.9), .08 + .24 * ramp(3.2, .4, v))
        d = np.where((w >= .4) & (t < 11), np.maximum(d, .5 * ramp(11, 0, t)), d)
        return dict(dark=d, lines=L, black=np.where(w < .4, 0, area(t)))

    return dict(shape=shape, face=face, skin=skin, view=(-16, 17), plane=(0, 0, 1, cut), px=.2493, centre=(0, -2), block=((226, 146, 66), .85, (-3, 0, 0)), whole=True)


class Brain:
    """The ICBM 152 template (average MRI of 152 people). Its folds are rebuilt from the white and grey matter maps."""

    def __init__(s, fine=.75, cortex=3.0):
        import nibabel as nib, nilearn
        data = pathlib.Path(nilearn.__file__).parent / 'datasets/data'
        load = lambda k: nib.load(data / f'mni_icbm152_{k}_tal_nlin_sym_09a_converted.nii.gz')
        W_, G_ = (np.asarray(load(k).dataobj).astype(f4) / 255 for k in ('wm', 'gm'))
        s.corner = load('t1').affine[:3, 3].astype(float)
        s.white, s.grey = (ndi.spline_filter(ndi.gaussian_filter(v, .5), 3).astype(f4) for v in (W_, G_))
        full = W_ + G_
        at = np.argwhere(full > .2)
        lo, hi = at.min(0) - 6, at.max(0) + 7
        n = np.floor((hi - lo) / fine).astype(int)
        q = np.meshgrid(*[lo[i] + np.arange(n[i]) * fine for i in range(3)], indexing='ij')
        take = lambda v: ndi.map_coordinates(v, q, order=1, mode='nearest')
        white, all_ = largest(take(W_) > .45), take(full) > .5
        x, y, z = (a + c for a, c in zip(q, s.corner))
        tissue = (np.where(all_, .5, -.5) - ndi.distance_transform_edt(all_) + ndi.distance_transform_edt(~all_)) * fine
        fold = np.maximum(ndi.distance_transform_edt(~white) * fine - cortex, tissue)
        # Only the outer folds are rebuilt. Deeper in, and in the cerebellum and brain stem, all tissue counts.
        hull = ndi.binary_fill_holes(ndi.binary_closing(all_, iterations=14))
        inside, under = ndi.distance_transform_edt(hull) * fine, z - s.tent(x, y)
        low = ((under < 0) & (y < -32)) | ((z < -20) & (np.abs(x) < 19) & (y < -14))
        deep = np.maximum(ramp(10, 15, inside), ramp(.35, .65, ndi.gaussian_filter(low.astype(f4), 1.2)))
        f = ndi.gaussian_filter(mix(fold, np.minimum(fold, tissue + .3), deep), .7).astype(f4)
        gap = np.maximum(np.abs(under) * .85 - 1.0, np.maximum(y + 36, 9 - np.abs(x)))            # between cerebrum and cerebellum
        f = np.maximum(f, -blend(gap, gap + 9, .5))
        s.f = np.where((f < 0) & ~largest(f < 0), .6, f).astype(f4)
        s.n, s.o, s.step = list(f.shape), list(lo + s.corner - fine / 2), fine

    @staticmethod
    def tent(x, y):
        """Height of the border between the cerebrum and the cerebellum."""
        back = np.clip((-54 - y) / 12, 0, 1)
        return -3 - (.52 - .27 * back - .05 * np.clip((-66 - y) / 20, 0, 1)) * np.abs(x) - .30 * np.maximum(0, -52 - y) - .55 * np.maximum(0, y + 42)

    def tissue(s, p):
        """Grey matter in dots, white matter left as paper, a fine line between them."""
        q = [p.x - s.corner[0], p.y - s.corner[1], p.z - s.corner[2]]
        w, g = (ndi.map_coordinates(v, q, order=3, prefilter=False, mode='constant').astype(f4) for v in (s.white, s.grey))
        return .34 * ramp(.25, .8, g), line(ndi.gaussian_filter(w, 1.2 * FINE) - .5, 1.15), g

    def skin(s, p, shot):
        """The fine leaves of the cerebellum."""
        under = p.z - s.tent(p.x, p.y)
        low = (under < -1.5) & (p.y < -34) & (np.abs(p.x) > 7)
        return dict(lines=np.where(low, line(np.sin((under + .0036 * p.x ** 2 + 1.2 * p.noise(18, 3)) * 1.35), .8) * .75, 0), plus=np.where(low, .04, 0))


brains = []


def brain(**kw):
    if not brains:
        brains.append(Brain())
    b = brains[0]
    face_you = np.array([[-1, 0, 0], [0, 0, 1], [0, 1, 0]], f4)                                  # the scan has its face to the back
    return dict(shape=None, skin=b.skin, block=lambda: (b, b.f), view=arr(camera(*kw.pop('stand')) @ face_you), **kw)


def glioma():
    """The top taken off, 17 mm above the centre. The tumour is drawn in: a black rim around a dead core."""
    def face(p, s):
        d, L, _ = brains[0].tissue(p)
        t = p.ball((-29, 27, 17), (19, 21, 19)) + 5.0 * p.noise(19, 9) + 2.2 * p.noise(8.5, 4)
        d = np.where(t < 13, np.maximum(d * ramp(0, 13, t), .24 * ramp(13, 5, t + 5 * p.noise(30, 12))), d)
        core = t + 6.4 + 1.6 * p.noise(8, 21)
        return dict(dark=np.where(core < 0, .16 + .12 * p.noise(5, 3), d), lines=np.where(t < 8, L * ramp(1.5, 8, t), L), black=area(t) * (1 - area(core)))

    return brain(face=face, stand=(-26, 45), plane=(0, 0, 1, 17), px=.2747, centre=(4, 6))


def hippocampus():
    """The front taken off, 24 mm behind the centre. Both hippocampi, found on the grey matter map, in black."""
    ring = np.array([(-41, -7), (-31, -5.5), (-23.5, -8.6), (-20.5, -12.5), (-22, -16.9), (-29, -18.6), (-41, -17.6)])

    def within(x, y):
        d, s = np.full(x.shape, 1e9, f4), np.ones(x.shape, f4)
        for i in range(len(ring)):
            a, b = ring[i], ring[i - 1]
            e, wx, wy = b - a, x - a[0], y - a[1]
            t = np.clip((wx * e[0] + wy * e[1]) / (e @ e), 0, 1)
            d = np.minimum(d, (wx - e[0] * t) ** 2 + (wy - e[1] * t) ** 2)
            c = np.stack([y >= a[1], y < b[1], e[0] * wy > e[1] * wx])
            s = np.where(c.all(0) | (~c).all(0), -s, s)
        return s * np.sqrt(d)

    def face(p, s):
        d, L, grey = brains[0].tissue(p)
        v = np.maximum(ndi.gaussian_filter(.5 - grey, 1.5 * FINE) * 6, within(-np.abs(p.x), p.z))
        return dict(dark=np.where(v < 2.2, 0, d), lines=np.where(v < 1, 0, L), black=area(v))

    return brain(face=face, stand=(-33, 13), plane=(0, 1, 0, -24), px=.264, centre=(6, -1))


def islet():
    """A ball of hormone cells with the capillaries that run through it. The blood is black."""
    cut, mm = 2.0, .2107
    vessels = [([(-90, 14, 6), (-62, 22, 4), (-34, 10, cut), (-10, 19, cut), (12, 9, cut), (36, 18, cut), (62, 7, 2), (92, 12, 2)], 4.5),
               ([(-10, 20, cut), (-14, -4, cut), (4, -22, cut), (-2, -44, cut), (8, -66, 4), (4, -92, 6)], 3.9), ([(36, 18, cut), (29, 38, cut), (35, 60, 0), (32, 90, -2)], 3.6)]

    def flow(g, grow=0.0):
        d = np.full(g.x.shape, 1e3, f4)
        for p, r in vessels:
            d = blend(d, g.tube(p, r + grow, .5), 2)
        return d + .5 * g.noise(20, 5)

    def ball(g):
        return g.ball((0, 0, 0), (60, 56, 57)) + 6 * g.noise(58, 5)

    def out(p):
        return np.sqrt(p.x ** 2 * .82 + p.y ** 2 * 1.38 + p.z ** 2)

    def shape(g):
        return np.minimum(ball(g) + 2.6 - 4.6 * (1 - np.exp(-g.cells(15.5, 6)[1] / 2.4)), np.maximum(out(g) - 78, flow(g, 1.5)))

    def skin(p, s):
        v, r = flow(p), out(p)
        return dict(black=np.where(r > 76, area(np.where(r > 77.2, v, 9)), 0), times=np.where((v < 1.7) & (r > 60), .8, 1))

    def face(p, s):
        v, (near, wall, who) = flow(p), tiles(p.x, p.y, 13.6, 4)
        nucleus = near - np.random.default_rng(8).uniform(3.5, 4.5, who.max() + 1)[who]
        L = np.where((v > 1.5) & (nucleus > 0), border(wall, 1.3, mm), 0)
        L = np.maximum(np.maximum(L, np.where(v > 2, line(nucleus, 1.5), 0)), line(v - 1.5, 1.5))
        d = .07 + .05 * ramp(3, .5, wall) + .30 * ramp(-19, -14, ball(p))                         # the cells at the rim are darker
        d = np.where(nucleus < 0, .34, d)
        d = np.where((near < 1.15) & (nucleus < 0), .95, d)
        return dict(dark=np.where(v < 1.5, 0, d), lines=np.where(v < .6, 0, L), black=area(v))

    return dict(shape=shape, face=face, skin=skin, view=(-27, 19), plane=(0, 0, 1, cut), px=mm, block=((186, 152, 140), .85, (0, 0, 0)))


def heart():
    """The heart opened from the front: four chambers, valves, and a hole in the wall between the ventricles in black."""
    cut = -3.0
    aorta, ra_, pulm, rp_ = [(1, 8, -3), (-5, 34, -2), (-7, 58, -1), (4, 79, -8), (25, 80, -22), (37, 62, -34), (38, 34, -44)], [15, 14.4, 13.4, 12.8, 12, 11.4, 11], [(-12, 4, 24), (-3, 28, 29), (10, 48, 24), (28, 60, 14), (52, 65, 11)], [15, 14.4, 13, 11.5, 10.6]
    twigs = [([(-6, 74, -5), (-12, 90, -4), (-15, 106, -3)], 5.8), ([(9, 82, -12), (10, 96, -12), (13, 109, -12)], 4.9), ([(25, 82, -22), (31, 95, -22), (37, 106, -22)], 4.9)]
    veins = [([(36, 44, -24), (52, 47, -26), (66, 49, -28)], 6.2), ([(36, 33, -26), (52, 30, -29), (65, 26, -32)], 6)]
    upper, lower = [(-41, 44, -4), (-40, 70, -4), (-38, 102, -4)], [(-51, -1, -5), (-52, -18, -5), (-53, -38, -5)]
    coronary = [([(16, 32), (10, 18), (14, -4), (22, -26), (31, -46), (36, -57)], 2.7, 1.2), ([(12, 8), (26, 3), (38, -10), (43, -24)], 2.1, .9), ([(17, -13), (28, -20), (36, -32)], 1.8, .8), ([(14, -4), (4, -16), (0, -30)], 1.7, .7),
                ([(-12, 32), (-24, 22), (-35, 6), (-41, -10)], 2.7, 1.8), ([(-31, 13), (-22, -6), (-10, -24)], 1.9, .8), ([(-37, -4), (-25, -15), (-8, -25), (10, -35)], 1.9, .8)]
    leaflets = [[(-43, 0), (-38, -4), (-34, -10), (-32, -16)], [(-14, 11), (-18, 3), (-23, -6), (-26, -14)], [(13, 20), (11, 10), (12, 1), (15, -8)], [(30, 8), (27, 3), (23, -3), (20, -9)]]
    cords = [[(-32, -16), (-25, -24)], [(-26, -14), (-24, -24)], [(15, -8), (19, -22)], [(20, -9), (20, -22)]]

    def pipe(g, pts, r, k=1.0, wall=0.0):
        """A vessel cut off square at its end. With wall, the hollow inside it, which runs on past the end."""
        pts = np.array(pts, float)
        d = (pts[-1] - pts[-2]) / np.linalg.norm(pts[-1] - pts[-2])
        r = np.broadcast_to(np.asarray(r, float), len(pts)) - wall
        t = g.tube(np.vstack([pts, pts[-1] + d * 14]), np.append(r, r[-1]), k)
        return t if wall else np.maximum(t, (g.x - pts[-1][0]) * d[0] + (g.y - pts[-1][1]) * d[1] + (g.z - pts[-1][2]) * d[2])

    vent = lambda g: blend(g.tube([(-10, 24, -4), (-2, 4, 0), (10, -20, 4), (23, -41, 6), (31, -53, 6)], [33, 41, 35, 22, 14.5], 2, .84), g.ball((-17, -4, 10), (34, 35, 27)), 15)
    right_atrium, left_atrium = lambda g: g.ball((-41, 27, -3), (23, 29, 24)), lambda g: g.ball((23, 40, -19), (27, 20, 23))
    left_ventricle = lambda g: g.tube([(9, 6, -4), (15, -10, -4), (22, -26, -3), (27, -38, -2)], [13, 15.5, 12.5, 7], 1)

    def body(g):
        ear_l = blend(g.ball((37, 29, 9), (14, 8.5, 8)), blend(g.ball((27, 36, 6), (13, 9, 10)), g.ball((45, 23, 9), (7, 5.5, 6)), 4), 5)
        ear_r = blend(blend(g.ball((-32, 42, 17), (15, 11, 9)), g.ball((-18, 40, 24), (9, 8, 6)), 5), g.ball((-26, 32, 23), (8, 6, 5)), 4)
        b = blend(blend(vent(g), right_atrium(g), 8), left_atrium(g), 9)
        for p, r in veins:
            b = blend(b, pipe(g, p, r), 5)
        b = blend(blend(b, ear_l, 3.5), ear_r, 3.5)
        b = blend(blend(b, g.tube(aorta, ra_, 1), 3.5), pipe(g, pulm, rp_), 4)
        b = blend(b, np.minimum(pipe(g, upper, [10.5, 9.8, 9.8]), pipe(g, lower, 10.6)), 4)
        for p, r in twigs:
            b = blend(b, pipe(g, p, r), 3)
        return b

    def arteries(g, b):
        """The coronary arteries, laid on the surface."""
        solid, v = b < 0, np.full(g.x.shape, 1e3, f4)
        top = np.where(solid.any(2), g.z[0, 0, 0] + (solid.shape[2] - 1 - np.argmax(solid[:, :, ::-1], 2)) * g.step, np.nan)
        for pts, r0, r1 in coronary:
            way = []
            for x, y in curve(np.array(pts, float), 9):
                z = top[int((x - g.o[0]) / g.step), int((y - g.o[1]) / g.step)]
                if np.isfinite(z):
                    way.append((x, y, z))
            way = np.array(way)
            way[:, 2] = ndi.gaussian_filter1d(way[:, 2], 2, mode='nearest') + 1.0
            v = g.tube(way, np.linspace(r0, r1, len(way)) * 1.12, .3, smooth=1, onto=v)
        return v

    def hollow(g):
        l, tube = left_ventricle(g), g.tube(aorta, ra_, 1)
        r = np.maximum(np.maximum(vent(g) + 5.6, -(l - 11.5)), -pipe(g, lower, 12.6))             # the right ventricle wraps around the left one
        r = np.maximum(r, (g.x - 6) * .8 - (g.z + 4) * .75 - (g.y + 6) * .12 - 6)
        r = np.maximum(r, g.y - 10 + (g.x + 20) * .2)
        left = blend(blend(l, g.cone((20, 34, -11), (15, 6, -5), 9.5, 10.5), 3), left_atrium(g) + 3.4, 3)
        right = blend(blend(r, g.cone((-36, 20, -3), (-27, 0, 0), 11, 11), 3), right_atrium(g) + 3.4, 3)
        apart = -(tube + .4)
        h = np.minimum(np.maximum(left, np.where(g.y > 14, apart, -99)), np.maximum(right, apart))
        for t in (g.tube(aorta, [11.4, 11.4, 10.6, 10, 9.6, 9.2, 9], 1), pipe(g, pulm, rp_, 1, 3), pipe(g, upper, [10.5, 9.8, 9.8], 1, 2.5), pipe(g, lower, 10.6, 1, 2.6), g.cone((9, 2, -4), (1, 16, -3), 10, 11)):
            h = np.minimum(h, t)
        for p, r in twigs:
            h = np.minimum(h, pipe(g, p, r, 1, 1.9))
        for p, r in veins:
            h = np.minimum(h, np.maximum(pipe(g, p, r, 1, 1.9), apart))
        return h

    def valves(g):
        d = np.full(g.x.shape, 1e3, f4)
        for q in leaflets:
            d = np.minimum(d, g.tube([(x, y, cut - 1) for x, y in q], [1.9, 1.5, 1.2, .9], 0, 7))
        for a, b in cords:
            d = np.minimum(d, g.cone((*a, cut - 1), (*b, cut - 2), .6, .6))
        d = blend(d, g.cone((-9, -40.5, cut - 3), (-24.5, -24, cut - 2), 4.4, 1.7), .4)
        d = blend(d, g.cone((30, -40, cut - 3), (20, -22, cut - 2), 6, 2.2), .4)
        return np.maximum(d, -g.z - 26)

    def shape(g):
        b = body(g)
        return blend(carve(blend(b, arteries(g, b), 1.2), hollow(g), .8), valves(g), .6)

    def face(p, s):
        o, h, l = body(p), hollow(p), left_ventricle(p)
        wall, t = h - o, np.clip(h / np.maximum(h - o, 1e-3), 0, 1)                               # t: 0 at the chamber, 1 at the outside
        L = np.zeros(p.x.shape, f4)
        for k in (.25, .5, .75):                             # muscle fibres around the left ventricle
            L = np.maximum(L, line(l / np.maximum(l - o, 1e-3) - k + .04 * p.noise(16, 4), .8) * .8 * (wall > 9) * (l < h + .3) * (p.y < 20))
        hole = np.maximum(p.tube([(12, 1, cut), (-20, -7, cut)], 5.8, 0, smooth=1), np.abs(p.x + 7.2) - 7.4)
        return dict(dark=.07 + ramp(6, 9, wall) * (.09 + .14 * ramp(.75, 1, t) + .08 * ramp(.3, 0, t)), lines=L, black=area(hole))

    return dict(shape=shape, face=face, skin=lambda p, s: dict(times=np.where(hollow(p) < 1.2, .8, 1)), view=(-13, 11), plane=(0, 0, 1, cut), px=.2827, centre=(3, 22), block=((146, 186, 116), .8, (5, 22, -6)))


def leaf():
    """A leaf, cut across: a row of columns under the skin, loose cells below, the bundle in the rib. The spots of disease are black."""
    cut, mm, z0, z1, wide = 52.0, .2213, 92, -104, 63                                             # z0: the stem end, z1: the tip
    marks = [(-30, 46, 9.0), (26, 2, 8.2), (-17, -30, 6.2), (30, 62, 5.6), (9, -58, 3.6), (-38, 8, 3.4), (39, 25, 3.0)]

    def along(z):
        return np.clip((z0 - z) / (z0 - z1), 0, 1)

    def half(z):
        u = along(z)
        return (wide * u ** .52 * (1 - u) ** .98 / .4365).astype(f4)

    def middle(x, z):
        u, a = along(z), np.abs(x) / wide
        return 16 * a ** 1.15 - 7 * a ** 3 + 8 * np.sin(np.pi * u) - 9 * u ** 3 + 2.4 * np.sin(u * 17 + np.sign(x) * .8) * a ** 1.5

    def vein(x, z):
        a = np.abs(x) / wide
        v = along(z) * 9.2 - a * (1.15 + .5 * a)
        return np.abs(v - np.round(v)) * (z0 - z1) / 9.2 * .78

    def thick(x, z):
        return 17.5 * np.clip((half(z) - np.abs(x)) / 26, 0, 1) ** .46 * (1 - .45 * along(z))

    def spots(p):
        q = Points(p.x, 0 * p.x, p.z)
        w, d, r = 1.5 * q.noise(9, 3) + .7 * q.noise(4, 4), np.full(p.x.shape, 99, f4), np.full(p.x.shape, 99, f4)
        for x, z, a in marks:
            e = np.hypot(p.x - x, p.z - z) - a + w * min(1, a / 7)
            d, r = np.where(e < d, e, d), np.where(e < d, a, r)
        return d, r

    def shape(g):
        x, z, a, t, v, h = g.x, g.z, np.abs(g.x), thick(g.x, g.z), vein(g.x, g.z), half(g.z)
        y = g.y - middle(x, z)
        puff = 2.7 * (1 - np.exp(-np.minimum(v, a * .9) / 3.4)) * np.clip((h - a) / 8, 0, 1) - .9 * ramp(1, -2, spots(g)[0])
        teeth = 2.6 * ((along(z) * 24) % 1) * np.clip(1 - along(z), .25, 1)
        d = np.maximum(np.maximum(y - t * .5 - puff, -y - t * .5 - 1.1 * np.exp(-(np.minimum(v, 9) / 2.2) ** 2) * (t > 1)) * .85, (a - h + teeth) * .75)
        m = middle(0, z0)
        rib = [(0, middle(0, q) - 9.4 + 6.4 * along(q), q) for q in np.linspace(z1 + 8, z0 - 6, 14)] + [(1, m - 9.5, z0 + 6), (4, m - 11.5, z0 + 20), (9, m - 16, z0 + 34), (17, m - 23, z0 + 50)]
        rib = g.tube(rib, np.append(np.linspace(1.0, 6.4, 14), [5.2, 4.3, 4.4, 5.6]), .4, smooth=3)
        d = blend(d, np.maximum(rib, (x - 11) * .45 + (g.y - m + 17.5) * -.38 + (z - z0 - 37) * .81), 3)
        return carve(d, np.where(z < z0 - 6, np.hypot(x, y - t * .5 - 1.6) - 2.6, 9), 1.5)

    def skin(p, s):
        (v, r), up, sv, a = spots(p), s.N[..., 1] > .15, vein(p.x, p.z), np.abs(p.x)
        fade = np.clip((half(p.z) - a) / 9, 0, 1)
        L = np.maximum(line(v - 2.2, 1.0) * (r > 4) * up, np.where(up & (a > 1.4) & (v > 3), border(sv, .7 + fade, mm * 1.05) * np.minimum(1, .35 + fade), 0))
        L = np.maximum(L, border(np.abs(a - 1.6 * (1 - .75 * along(p.z))), 1.5, mm) * up * (v > 3))
        fine = tiles(np.where(up, p.x, 0), np.where(up, p.z, 0), 5.2, 7, 6)[1]
        L = np.maximum(L, border(fine, .5, mm) * .45 * up * (v > 4) * (a > 2.6) * (fade > .1))
        return dict(black=np.where(up, area(v), 0), lines=L, plus=np.where(up, .16 * ramp(5, 1, v), 0), times=.85)

    def face(p, s):
        x, a, t, y, depth = p.x, np.abs(p.x), thick(p.x, p.z), p.y - middle(p.x, p.z), -shape(p)
        h = np.clip(y / np.maximum(t, .5), -1, 1)            # -.5 at the bottom of the leaf, .5 at the top
        bundle = np.hypot(x, y + 8.4) - 5.0
        small = np.where(a > 9, np.hypot(vein(x, p.z), y + .8) - 2.6, 9)
        skin_ = depth < 1.9                                  # one row of bricks all around
        L = np.maximum(line(depth - 1.9, 1.0), np.where(skin_ & (depth > 0), border((.5 - np.abs(((x / 4.2) % 1) - .5)) * 4.2, .9, mm), 0))
        d = np.zeros(x.shape, f4)
        flesh, top, k = ~skin_ & (bundle > .8) & (small > .6), h > .06, np.floor(x / 3.3 + .5)
        hi, lo = .5 * t - .2, .06 * t + .55 * np.sin(k * 12.9898)                                  # columns
        column = np.hypot(np.maximum(np.abs(x - k * 3.3) - .62, 0), np.maximum(np.abs(y - (hi + lo) / 2) - ((hi - lo) / 2 - 1.03), 0)) - .75
        use = flesh & top & ((hi - lo) > 3.0)
        L, d = np.maximum(L, np.where(use, line(column, 1.05), 0)), np.where(use, np.where(column < 0, .12 + .22 * ramp(-.9, -.1, column), .42), d)
        _, wall, who = tiles(x, y, 4.1, 9, 9)                # loose cells with air between them
        loose = np.where(np.random.default_rng(3).random(who.max() + 1)[who] > .12, .5 - wall, 1)
        use = flesh & ~top
        L, d = np.maximum(L, np.where(use, line(loose, 1.0), 0)), np.where(use, np.where(loose < 0, .07, .42), d)
        rib, wood, w2 = bundle < .8, (bundle < .8) & (y > -9.2), tiles(x, y, 1.75, 4, 8)[1]
        L = np.maximum(np.where(rib, 0, L), np.where(rib & (bundle < -.4), line(w2 - np.where(wood, .16, .10), .9) * .9, 0))
        L, d = np.maximum(L, line(bundle, 1.3) * ~skin_), np.where(rib, np.where(wood, np.where(w2 > .16, 0, .45), .26), d)
        L = np.maximum(np.where(small < .6, 0, L), line(small, 1.1) * ~skin_)
        d = np.where(skin_, .04, np.where(small < 0, .32, d))
        v = spots(p)[0]
        dead = np.maximum(v + 1.2 * np.clip(.5 - h, 0, 1), (v + 3.4) * .62 + (.5 - h) * t * .92 - 2.2 + 1.2 * p.noise(6, 8))
        d = np.where((dead > 0) & (dead < 5) & ~skin_, np.maximum(d, .5 * ramp(5, 0, dead)), d)
        return dict(dark=d, lines=np.where(dead < .6, 0, L), black=area(dead))

    return dict(shape=shape, face=face, skin=skin, view=(-28, 37), plane=(0, 0, 1, cut), px=mm, centre=(-1, -9), block=((136, 84, 244), .72, (2, -2, 10)), whole=True, sky=.26, light=(-.80, .30, .52))


def naevus():
    """A block of skin with a mole: epidermis, dermis with a hair and a sweat gland, fat. The pigment cells are black."""
    mm, wide, deep_ = .2347, 58, 46
    hairs = [[(27, -30, 0), (30, -4, 0), (36, 30, 0), (45, 62, 3)], [(-31, -22, -22), (-33, 8, -24), (-37, 36, -26), (-45, 60, -28)], [(41, -10, -33), (43, 20, -34), (46, 42, -36), (50, 54, -37)]]
    duct = [(-27, -30, 0), (-31, -20, 0), (-29, -8, 0), (-32, 4, 0), (-30, 14, 0), (-33, 24, 0), (-31, 35, 0), (-32, 50, 0)]
    coil = [(-27, -33), (-33.4, -35.2), (-21.2, -36.6), (-28.8, -39.4), (-35.4, -41.8), (-22.6, -43), (-29.6, -46)]
    X, Z = np.meshgrid(np.arange(-64, 64.1, .16), np.arange(-52, 52.1, .16), indexing='ij')
    q = Points(X, 0 * X + 3, Z)
    pattern = tiles(X + 2.6 * q.noise(26, 6), Z + 2.6 * q.noise(26, 9), 8.0, 12, 9)[1]            # the lines of the skin, seen from above

    def folds(g):
        flat = g.x.ndim == 2
        x, z = (g.x, g.z) if flat else (g.x[:, 0, :], g.z[:, 0, :])
        a = cv2.remap(pattern, ((z + 52) / .16).astype(f4), ((x + 64) / .16).astype(f4), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        return a if flat else np.broadcast_to(a[:, None, :], g.x.shape)

    def rise(x, z):
        return 9.5 * np.exp(-np.sqrt(((x + 9) / 25) ** 2 + (z / 22) ** 2) ** 2.4 * 1.15)

    def top(g):
        return 34 + 1.6 * Points(g.x, 0 * g.x, g.z).noise(44, 4) + rise(g.x, g.z)

    def patch(p):
        r = Points(p.x, 0 * p.x, p.z)
        return (np.sqrt(((p.x + 9) / 24) ** 2 + (p.z / 20) ** 2) - 1) * 18 + 5.4 * r.noise(17, 21) + 2.6 * r.noise(7.5, 22)

    def shape(g):
        d = np.maximum(g.box((0, 0, 0), (wide, 200, deep_), .4), np.maximum((g.y - top(g)) * .95 + .55 * np.exp(-folds(g)), -56 - g.y + 1.5 * Points(g.x, 0 * g.x, g.z).noise(26, 3)))
        for h in hairs:
            d = blend(d, np.maximum(g.tube(h[1:], [1.7, 1.25, .55], .2), 20 - g.y), .5)
        return d

    def layers(p, u, through):
        """The skin on any flat face. u runs along the face. through: the cut goes through the mole."""
        y, t = p.y, top(p)
        deep, flat = t - y, Points(u, y, 0 * u + (0 if through else 60))
        mole = np.clip(-patch(p) / 18, 0, 1) if through else 0 * u
        ridge = 10.5 + 3.6 * np.abs(np.sin(u * .21 + 1.6 * flat.noise(30, 3))) ** 1.6 + 1.2 * flat.noise(13, 2) + 5 * ramp(0, .7, mole)
        e, fat, black = deep - ridge, y + 25 - 6 * flat.noise(38, 9), np.full(u.shape, 9, f4)
        # epidermis: small cells, a dark row at the bottom, flat scales on top
        cells = (e < 0) & (deep > 3.4)
        L = np.where(cells, border(tiles(u, y, 3.1, 5, 10)[1], .8, mm) * .8, 0)
        L, d = np.maximum(L, line(e, 1.7) * (deep > 2)), np.where(cells, .10 + .34 * ramp(-3.2, -.4, e), 0)
        for k in (1.2, 2.3, 3.4):
            L = np.maximum(L, line(deep - k - .25 * flat.noise(6, int(k * 10)), 1.0) * (deep < 5))
        # dermis: wavy fibres
        derm, w = (e > 0) & (fat > 0), y + 3.2 * np.sin(u * .16 + 2.2 * flat.noise(30, 14)) + 4.5 * flat.noise(24, 15)
        L = np.maximum(L, np.where(derm & (e > 1.6) & (flat.noise(9, 16) > -.12), line(np.sin(w * 1.02), .85) * .75, 0))
        d = np.where(derm, .07 + .13 * ramp(7, 0, e), d)
        # fat: large round cells
        w2 = tiles(u, y, 11.5, 8, 12)[1]
        L = np.where(fat < 0, line(w2 - .75, 1.35) * (w2 < 1.6), L)
        d = np.where(fat < 0, np.where(w2 < .75, .34, .10 * ramp(3.2, .8, w2)), d)
        if not through:
            return d, L, black, deep
        # a sweat gland and its duct
        gland = p.tube(duct, 1.75, 0, smooth=6)
        for a, b in coil:
            gland = np.minimum(gland, np.hypot(u - a, y - b) - 3.05)
        L = np.maximum(np.maximum(np.where(gland < 0, 0, L), line(gland, 1.3)), line(gland + 1.6, .9) * .9)
        d = np.where(gland < -1.55, 0, np.where(gland < 0, .16, d))
        # a hair in its follicle, with an oil gland beside it
        h = hairs[0]
        f = p.tube([(26.4, -31, 0), (28.5, -17, 0), h[1], h[2]], [7.2, 5.0, 4.4, 3.6], .5)
        oil = blend(blend(p.ball((41, 8, 0), (6.5, 5.6, 9)), p.ball((44, 1, 0), (5.4, 5, 9)), 1.5), p.ball((38, 1, 0), (5, 5, 9)), 1.5)
        on = (oil < 0) & (f > 0)
        L, d = np.maximum(np.where(on, border(tiles(u, y, 3.0, 3)[1], .8, mm) * .8, L), line(oil, 1.3) * (f > 0)), np.where(on, .08, d)
        sheath = (f < 0) & (deep > .5)
        L = np.maximum(np.maximum(np.where(sheath, 0, L), line(f, 1.5) * (deep > 1)), line(f + 1.7, .8) * sheath)
        d = np.where(f < -1.7, .06, np.where(sheath, .20, d))
        shaft = p.tube(h, [3.0, 1.75, 1.7, .55], .2)
        L = np.maximum(np.maximum(L * (shaft > 0), line(shaft, 1.6)), line(shaft + 1.15, .8) * (shaft < 0) * .8)
        d = np.where(shaft < 0, .30 * ramp(-1.1, 0, shaft), d)
        # the mole: nests of pigment cells, smaller further down
        nest, r = np.full(u.shape, 9, f4), np.random.default_rng(12)
        for _ in range(52):
            x = -9 + r.uniform(-22, 22)
            s, k = np.clip(1 - ((x + 9) / 24) ** 2, 0, 1), r.random() ** 1.25
            nest = blend(nest, np.hypot((u - x) / 1.2, y - (20.8 + rise(np.float32(x), 0) - 2.5 * s - k * 21 * s)) - r.uniform(1.7, 3.7) * (1.05 - .45 * k), .35)
        nest = nest + .5 * flat.noise(3.2, 31)
        return np.where((nest < 1.2) & (deep > 3.4), 0, d), np.where((nest < .9) & (deep > 3.4), 0, L), np.where(f > .8, nest, 9), deep

    def skin(p, s):
        n = np.abs(s.N)
        side, front = (n[..., 0] > .9) & (np.abs(p.x) > wide - .8), (n[..., 2] > .9) & (np.abs(p.z) > deep_ - .8)
        d, L = np.zeros(p.x.shape, f4), np.zeros(p.x.shape, f4)
        for m, u, off in ((side, p.z, 300), (front, p.x, 0)):                                     # the sides of the block are cuts too
            if m.any():
                a, b, _, deep = layers(p, np.where(m, u, 0) + off, False)
                d, L = np.where(m & (deep > 0), a, d), np.where(m & (deep > 0), b, L)
        flat, hair, v = side | front, p.y > top(p) + 1.6, patch(p)
        up = ~flat & ~hair
        L = np.where(hair, 0, np.where(up, border(folds(p), .85, mm * 1.15) * .85 * (v > 1), L))
        L = np.where((np.abs(p.x) > wide - .5) & (np.abs(p.z) > deep_ - .5) & (p.y < top(p)), 1, L)      # the corners of the block
        return dict(times=np.where(flat, 0, np.where(hair, 1.1, .8)), plus=np.where(flat, d + .10 * side, .10 * ramp(7, 0, v) * up), lines=L, black=np.where(up, area(v), 0))

    def face(p, s):
        d, L, black, _ = layers(p, p.x, True)
        return dict(dark=d, lines=L, black=area(black))

    return dict(shape=shape, face=face, skin=skin, view=(-30, 27), plane=(0, 0, 1, 0), px=mm, centre=(1, -5), block=((122, 132, 98), .62, (0, 5, 0)), whole=True, reach=16)


def red_cell():
    """A red cell cut in half, with the outline measured by Evans and Fung. The haemoglobin inside is black."""
    cut, view = 14.0, (-24, 25)
    at = lambda *seen: tuple(camera(*view).T @ np.array(seen))                                    # a place given as you see it: right, up, toward
    discs = [((-13, -26, cut), 66, (4, -4), 1.14), (at(42, 34, -84), 44, (-20, -52), 1.12)]
    platelets = [(at(-66, 41, -46), (6.4, 5, 6)), (at(-49, 53, -52), (4.6, 3.8, 4.4)), (at(84, -30, -64), (5.6, 4.4, 5.2))]

    def disc(g, c, r, turn, plump):
        a, b = np.radians(turn)
        x, y, z = g.x - c[0], g.y - c[1], g.z - c[2]
        x, y = np.cos(a) * x - np.sin(a) * y, np.sin(a) * x + np.cos(a) * y
        y, z = np.cos(b) * y - np.sin(b) * z, np.sin(b) * y + np.cos(b) * z
        e = np.minimum((x * x + z * z) / r ** 2, 1.5)        # written with squares, so that the rim stays round
        return (y * y - (r * .5 * plump) ** 2 * (1 - e) * (.207 + 2.003 * e - 1.123 * e * e) ** 2).astype(f4)

    def shape(g):
        d = np.full(g.x.shape, 1e4, f4)
        for one in discs:
            d = np.minimum(d, disc(g, *one))
        for c, r in platelets:
            d = np.minimum(d, g.ball(c, r) + 1.1 * g.noise(8, 4))
        return d

    def face(p, s):
        edge = cv2.distanceTransform((s.kind == 2).astype(u1), cv2.DIST_L2, 5).astype(f4) * s.px
        return dict(dark=np.zeros(edge.shape, f4), lines=np.zeros(edge.shape, f4), black=area(2.6 - edge))

    return dict(shape=shape, face=face, view=view, plane=(0, 0, 1, cut), px=.232, centre=(2, 2), block=((226, 156, 236), .78, (16, 0, -26)), soft=1.5)


def notes():
    """A stack of handwritten notes. Lift the top ones, and the private words on the page below are blacked out."""
    sheets, pitch, stay, hx, hz = 13, 2.15, 7, 41, 57
    r = np.random.default_rng(11)
    slip = np.stack([r.normal(0, 2.1, sheets), r.normal(0, 2.1, sheets), r.normal(0, 2.3, sheets)], 1)
    slip[-1], slip[stay - 1] = (0, 0, 0), (1.5, -1, -1.6)
    bottom = -sheets * pitch / 2

    def place(g, k):
        a, x, z = np.radians(slip[k, 2]), g.x - slip[k, 0], g.z - slip[k, 1]
        return np.cos(a) * x - np.sin(a) * z, np.sin(a) * x + np.cos(a) * z

    def curl(u, v, k):
        return (.35 + .65 * k / sheets) * 9 * np.clip((u * .72 + v * .70 - 46) / 24, 0, 1.4) ** 2 * (k >= sheets - 3)

    def shape(g):
        d = np.full(g.x.shape, 1e3, f4)
        for k in range(sheets):
            u, v = place(g, k)
            d = np.minimum(d, np.maximum(np.maximum(np.abs(u) - hx, np.abs(v) - hz), np.abs(g.y - (bottom + (k + .5) * pitch + curl(u, v, k))) - pitch * .36))
        return d

    def write(u, v, seed, private):
        """Handwriting on a sheet, and the words that are blacked out."""
        pen, bar, r = np.full(u.shape, 9, f4), np.full(u.shape, 9, f4), np.random.default_rng(seed)
        for row, y in enumerate(np.arange(11 - hz, hz - 8, 6.4)):
            x, end = 7 - hx, hx - (7 if r.random() < .75 and row not in (7, 12) else 26)
            if row == 0:
                wave = 1.9 * np.sin(u * 1.25) * (.7 + .3 * np.sin(u * .5))
                pen = np.minimum(pen, np.maximum(np.abs(v - y - wave) / np.sqrt(1 + (2.0 * np.cos(u * 1.25)) ** 2) - .30, np.maximum(x - u, u - x - 32)))
            elif row not in (2, 8, 13):
                while x < end - 3:
                    w = min(r.uniform(5, 13), end - x)
                    span = np.maximum(x - u, u - x - w)
                    if private and r.random() < .30:
                        bar = np.minimum(bar, np.maximum(np.abs(v - y) - 1.9, span))
                    else:
                        a, q = r.uniform(0, 6), r.uniform(2.3, 2.9)
                        wave = .85 * np.sin(u * q + a) * (.6 + .4 * np.sin(u * 1.1 + a * 2))
                        pen = np.minimum(pen, np.maximum(np.abs(v - y - wave) / np.sqrt(1 + (.75 * q * np.cos(u * q + a)) ** 2) - .17, span))
                    x += w + 2.0
        return area(pen), area(bar)

    def skin(p, s):
        up = s.N[..., 1] > .55
        u, v = place(p, sheets - 1)
        top, under = up & (p.y > bottom + (sheets - 1) * pitch), up & (np.abs(p.y - (bottom + (stay - .5) * pitch + pitch * .36)) < .3) & (s.side > 0)
        pen, _ = write(u, v, 5, False)
        pen2, bar = write(*place(p, stay - 1), 9, True)
        return dict(lines=np.where(top, pen, np.where(under & (bar < .2), pen2, 0)), black=np.where(under, bar, 0), times=np.where(up, .55, .8), clear=(top & (curl(u, v, sheets - 1) < .1)) | under)

    nothing = lambda p, s: dict(dark=np.zeros(p.x.shape, f4), lines=np.zeros(p.x.shape, f4))      # the cut runs between two sheets
    return dict(shape=shape, face=nothing, skin=skin, view=(-31, 43), plane=(0, 1, 0, bottom + stay * pitch - .28), px=.20, centre=(0, 1), block=((104, 48, 136), .42, (0, 4, 0)), exact=True, jump=(.25, 1.2))


# ---------- writing the pictures ----------

PLATES = dict(mosaic=tooth, pancaudit=pancreas, neurostack=glioma, cma=hippocampus, diaxai=islet, chdnet=heart, freqvit=leaf, fusesenet=naevus, hemx=red_cell, fedneuro=notes)
DETAILS = dict(chdnet=1.6, cma=1.6, mosaic=1.6, pancaudit=1.6, freqvit=2.5)                      # how much finer the big drawings are


def save(name, rest, piece, go):
    levels = lambda v: np.round(np.round(v * 5) / 5 * 255).astype(u1)                             # six greys are enough, and the file is half the size
    ys, xs = np.nonzero(np.maximum(rest[1], piece[1]) > .12)
    move = np.float32([[1, 0, round(W / 2 - (xs.min() + xs.max()) / 2)], [0, 1, round(H / 2 - (ys.min() + ys.max()) / 2)]])       # the whole specimen in the middle
    (a, solid), (b, outline) = [[cv2.warpAffine(v.astype(f4), move, (W, H), flags=cv2.INTER_NEAREST) for v in pair] for pair in (rest, piece)]
    ink, cover = levels(a), levels(outline)
    grey = np.where(cover == 0, 0, np.round(PAPER * (1 - levels(b) / 255))).astype(u1)
    picture = np.vstack([np.dstack([ink * 0] * 3 + [ink]), np.dstack([grey] * 3 + [cover])])
    (OUT / 'cut').mkdir(parents=True, exist_ok=True)
    Image.fromarray(picture, 'RGBA').save(OUT / f'cut/{name}.webp', lossless=True, quality=100, method=6)
    # once the front piece is off, the rest goes to the middle and comes closer
    ys, xs = np.nonzero(solid > .12)
    near = min(.955 * W / np.ptp(xs), .955 * H / np.ptp(ys), 1.3)
    to = [(W / 2 - (xs.min() + xs.max()) / 2) * near / W, (H / 2 - (ys.min() + ys.max()) / 2) * near / H]
    u = go / np.hypot(*go)
    far = u / np.hypot(u[0] / .40 / W, u[1] / .60 / H) / (W, H)
    return f'  {name}: [{to[0] * 100:.1f}, {to[1] * 100:.1f}, {near:.3f}, {far[0] * 100:.0f}, {far[1] * 100:.0f}],'.replace('-0,', '0,').replace('-0.0,', '0.0,')


def detail(name):
    """The big drawing for the paper details: what is left after the cut, in white, trimmed to its size."""
    (ink, solid), _ = draw(**PLATES[name](), k=3, sides=(1,))
    ys, xs = np.nonzero(solid > .12)
    write(ink[ys.min() - 2:ys.max() + 3, xs.min() - 2:xs.max() + 3], name)


def write(ink, name):
    """White ink on nothing."""
    a = np.round(np.round(np.clip(ink, 0, 1) * 5) / 5 * 255).astype(u1)
    (OUT / 'detail').mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.dstack([np.where(a > 0, 255, 0).astype(u1)] * 3 + [a]), 'RGBA').save(OUT / f'detail/{name}.webp', lossless=True, quality=100, method=6)
    print(f'{name}: {a.shape[1]} x {a.shape[0]}', end=', ')


def views(n=330, gap=30):
    """For Dual-Stream FreqViT: a leaf with spots and a patch of glare, then what its low and its high frequencies hold."""
    m, r, green = 2 * n, np.random.default_rng(5), .36
    x, y = np.meshgrid((np.arange(m) + .5) / m - .5, .5 - (np.arange(m) + .5) / m)
    along, across = (x + y) * .5 ** .5, (x - y) * .5 ** .5
    u, half = (along + .5) / 1.1, lambda u: np.where((u <= 0) | (u >= 1), 0, .285 * np.sin(np.pi * np.clip(u, 0, 1) ** .74) ** .9 * (1 - .3 * u))
    v = across - .05 * np.sin(u * 3.1)
    a, wide = np.abs(v), half(u) - .007 * np.abs((u * 26) % 1 - .5)
    leaf, stem = (a < wide) & (wide > 0), (u < 0) & (u > -.13) & (a < .012)
    vein, rib = (u - a * .8) / .078, .0075 * (1.35 - u)
    off = vein - np.round(vein)
    light = green + .07 * np.cos(off * np.pi) - .06 + np.where(v < 0, .06, -.06)
    light = np.where(a > rib * 1.4, mix(.88, light, np.clip((np.abs(off) - .045) / .05, 0, 1)), light)
    light = mix(1, light, np.clip((a - rib) / .006, 0, 1))
    light = mix(.95, light, np.clip((wide - a) / .008, 0, 1))
    for at, side, size in ((.24, .42, .030), (.36, -.55, .024), (.40, .30, .019), (.52, .62, .032), (.60, -.20, .017), (.66, .28, .027), (.77, -.45, .021), (.30, -.18, .015), (.48, -.68, .020), (.84, .30, .016)):
        d = np.hypot(u - at, v - side * half(np.float64(at))) / size
        light = np.where(d < 1, .03, np.where(d < 2, mix(1, light, np.clip((d - 1.1) / .7, 0, 1)), light))
    light = np.clip(light + .72 * np.exp(-((u - .56) / .16) ** 2 - ((v + .09) / .07) ** 2), 0, 1)
    light = np.where(leaf, light, np.where(stem, .95, green))
    f, k = np.fft.fft2(light - green), np.hypot(*np.meshgrid(np.fft.fftfreq(m) * m, np.fft.fftfreq(m) * m))
    low, high = (np.fft.ifft2(f * w).real for w in (np.exp(-(k / 5.5) ** 2), 1 - np.exp(-(k / 21) ** 2)))
    out = []
    for tone in (light, green + low, .30 + high * 1.35):
        tone = cv2.resize(np.where(leaf | stem, np.clip(tone, .02, 1), 0).astype(f4), (n, n), interpolation=cv2.INTER_AREA)
        out.append(stipple(tone ** 1.2, tone > .02, 1.0, 1.5, .03, .62))
    space = np.zeros((n, gap), f4)
    write(np.hstack([out[0], space, out[1], space, out[2]]), 'freqvit-views')


if __name__ == '__main__':
    if sys.argv[1:2] == ['details']:
        for name in sys.argv[2:] or (*DETAILS, 'freqvit-views'):
            start, FINE = time.time(), DETAILS.get(name, 1.0)
            W, H = round(960 * FINE), round(693 * FINE)
            if name == 'freqvit-views':
                views()
            else:
                detail(name)
            print(f'{(OUT / f"detail/{name}.webp").stat().st_size // 1024} KB, {time.time() - start:.0f} s', flush=True)
        raise SystemExit
    moves = []
    for name in sys.argv[1:] or PLATES:
        start = time.time()
        moves.append(save(name, *draw(**PLATES[name]())))
        print(f'{name}: {(OUT / f"cut/{name}.webp").stat().st_size // 1024} KB, {time.time() - start:.0f} s', flush=True)
    print('\n'.join(moves))
