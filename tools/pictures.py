"""Prepares pictures for the site.

    pip install pillow numpy
    python tools/pictures.py certificate scan.png icra-2027     (then add icra-2027 to `certificates` in src/content.js)
    python tools/pictures.py portrait me.png
    python tools/pictures.py photo drone.jpg drone

A certificate from a PDF first has to become a picture: pdftoppm -r 150 -png certificate.pdf page
"""
import argparse
import pathlib

import numpy as np
from PIL import Image, ImageOps

PUBLIC = pathlib.Path(__file__).resolve().parent.parent / 'public'
PAPER = 242                                                  # the grey of the paper, #f2f2f2 in src/styles.css


def ranks(rows=64, cols=64, seed=3):
    """The numbers 0 to 1 laid out so that all values below any limit are spread evenly (void and cluster)."""
    r, near = np.random.default_rng(seed), lambda n: np.minimum(np.arange(n), n - np.arange(n)) ** 2
    bump = np.exp(-(near(rows)[:, None] + near(cols)[None]) / (2 * 1.6 ** 2))
    energy, out = r.random((rows, cols)) * 1e-3, np.zeros((rows, cols))
    for i in range(rows * cols):
        y, x = np.unravel_index(np.argmin(energy), energy.shape)
        out[y, x] = i / (rows * cols)
        energy += np.roll(bump, (y, x), (0, 1)); energy[y, x] = 1e9
    return out


def edge(name='edge', wide=278, high=58, step=7.2, size=1.55):
    """The strip where paper turns into black: paper-coloured dots that thin out. It repeats sideways without a seam."""
    r, rank = np.random.default_rng(4), ranks(high, wide)
    w, h = round(wide * step), round(high * step * .866)
    j, i = np.mgrid[0:high, 0:wide]
    x, y = (i + .5 * (j % 2) + .5 + r.uniform(-.24, .24, i.shape)) * step, (j + .5 + r.uniform(-.24, .24, i.shape)) * step * .866
    d = (y / h) ** 2.1
    on = d > rank + .003
    x, y, radius = x[on], y[on], size * (.7 + 1.5 * d[on] ** 1.5)
    ink = np.zeros((h, w), np.float32)
    for b in range(-6, 7):
        for a in range(-6, 7):
            px, py = np.floor(x).astype(int) + a, np.floor(y).astype(int) + b
            cover = np.clip(radius + .5 - np.hypot(px + .5 - x, py + .5 - y), 0, 1); good = (py >= 0) & (py < h) & (cover > 0)
            np.maximum.at(ink, (py[good], px[good] % w), cover[good])
    ink = Image.fromarray(np.where(ink > .5, 255, 0).astype(np.uint8))
    Image.merge('RGBA', [Image.new('L', (w, h), PAPER)] * 3 + [ink]).save(PUBLIC / f'img/{name}.webp', lossless=True, quality=100, method=6)
    print(f'{name}.webp {w} x {h}')


def trim(img):
    """Cuts away a plain white page margin."""
    ys, xs = np.where(np.asarray(img.convert('L')) < 246)
    return img.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)) if len(xs) else img


def certificate(img, name):
    img = trim(img)
    img.thumbnail((1500, 1500), Image.LANCZOS)
    img.save(PUBLIC / f'certificates/{name}.webp', quality=80, method=6)


def portrait(img, profile):
    """The photo as it is, in its own colours. It is only cropped to 3:4, and made smaller if it is larger than the page can show."""
    w, h = img.size
    tall = min(h, round(w * 4 / 3))
    img = img.crop((0, 0, round(tall * 3 / 4), tall))
    if img.width > 1200:
        img = img.resize((1200, 1600), Image.LANCZOS)
    img.save(PUBLIC / 'img/portrait.webp', quality=92, method=6, icc_profile=profile)
    print(f'portrait.webp {img.width} x {img.height}')


def photo(img, name):
    img.thumbnail((1280, 1280), Image.LANCZOS)
    img.save(PUBLIC / f'img/{name}.webp', quality=78, method=6)


if __name__ == '__main__':
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument('kind', choices=['certificate', 'portrait', 'photo', 'edge'])
    ask.add_argument('picture', type=pathlib.Path, nargs='?')
    ask.add_argument('name', nargs='?', help='file name for the result, without an ending')
    a = ask.parse_args()
    if a.kind == 'edge':
        edge()
        raise SystemExit
    if not a.picture:
        ask.error('which picture?')
    if a.kind != 'portrait' and not a.name:
        ask.error('give the picture a name, for example icra-2027')
    source = ImageOps.exif_transpose(Image.open(a.picture))
    profile = source.info.get('icc_profile')
    if source.mode == 'RGBA':                                # a cut-out goes on white
        source = Image.alpha_composite(Image.new('RGBA', source.size, 'white'), source)
    source = source.convert('RGB')
    if a.kind == 'certificate':
        certificate(source, a.name)
    elif a.kind == 'portrait':
        portrait(source, profile)
    else:
        photo(source, a.name)
    print('done:', a.name or 'portrait')
