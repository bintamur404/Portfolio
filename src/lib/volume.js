// Stacks of slices. They come inside a script file, so that the site also works straight from disk.
import { asset } from './page.js'
import { pause } from './dots.js'

/** Runs volumes/<name>.js, which puts its data on the window. */
export function loadVolume(name) {
  return new Promise((done, fail) => {
    const s = document.createElement('script')
    s.src = asset(`volumes/${name}.js`)
    s.onload = done
    s.onerror = () => fail(new Error(`${name}.js did not load`))
    document.head.append(s)
  })
}

/** All slices, one after the other. They lie side by side in one picture, which is read in small steps, so that the page stays quick. */
export async function slices(src, [nx, ny, nz], cols) {
  const img = new Image(), out = new Uint8Array(nx * ny * nz)
  img.src = src
  await img.decode()
  const c = document.createElement('canvas')
  c.width = img.width; c.height = img.height
  const g = c.getContext('2d', { willReadFrequently: true })
  g.drawImage(img, 0, 0)
  for (let k = 0, o = 0; k < nz; k++) {
    if (k % 26 === 0) await pause()
    const px = g.getImageData((k % cols) * nx, Math.floor(k / cols) * ny, nx, ny).data
    for (let p = 0; p < px.length; p += 4) out[o++] = px[p]
  }
  return out
}
