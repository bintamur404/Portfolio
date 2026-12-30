// Pictures made of dots, on an ordinary canvas. The brain and the red blood cell are both drawn with this.
import { random } from './ticker.js'

export class Dots {
  constructor(canvas) { Object.assign(this, { canvas, w: 0, h: 0, out: canvas.getContext('2d') }) }

  /** Match the canvas to its box. Returns true when it changed and the picture must lay itself out again. */
  fit() {
    const w = this.canvas.clientWidth, h = this.canvas.clientHeight, dpr = Math.min(window.devicePixelRatio || 1, 2)
    if (!w || !h || (w === this.w && h === this.h && dpr === this.dpr)) return false
    Object.assign(this, { w, h, dpr, stamps: new Map() })
    this.canvas.width = this.pw = Math.round(w * dpr); this.canvas.height = this.ph = Math.round(h * dpr)
    this.image = this.out.createImageData(this.pw, this.ph)
    this.words = new Uint32Array(this.image.data.buffer)
    return true
  }

  clear() { this.words.fill(0) }

  /** The pixels of a round dot of a given width: how far each is from the middle, and how much of it is covered. u and v move it
   *  by quarters of a pixel. */
  stamp(size, u = 0, v = 0) {
    const wide = Math.max(1, Math.round(size * this.dpr * 4)), key = wide * 16 + v * 4 + u
    let s = this.stamps.get(key)
    if (!s) {
      const r = wide / 8, reach = Math.ceil(r + (u || v ? 1.25 : 0.5)), list = []
      for (let y = -reach; y <= reach; y++) for (let x = -reach; x <= reach; x++) { const a = Math.min(1, Math.max(0, r + 0.5 - Math.hypot(x - u / 4, y - v / 4))); if (a > 0.04) list.push(x, y, a * 255) }
      this.stamps.set(key, s = new Float32Array(list))
    }
    return s
  }

  /** One white dot. The place is in CSS pixels, light runs from 0 to 1. */
  dot(x, y, stamp, light) {
    const X = Math.round(x * this.dpr), Y = Math.round(y * this.dpr), { pw, ph, words } = this
    for (let i = 0; i < stamp.length; i += 3) {
      const px = X + stamp[i], py = Y + stamp[i + 1]
      if (px < 0 || py < 0 || px >= pw || py >= ph) continue
      const o = py * pw + px, a = (stamp[i + 2] * light) | 0
      if (a > words[o] >>> 24) words[o] = (a << 24) | 0xffffff
    }
  }

  /** The same to a quarter of a pixel, so that slow movement stays smooth. Dots on top of each other add up. */
  slide(x, y, size, light) {
    const X = Math.round(x * this.dpr * 4), Y = Math.round(y * this.dpr * 4), stamp = this.stamp(size, X & 3, Y & 3), { pw, ph, words } = this
    for (let i = 0; i < stamp.length; i += 3) {
      const px = (X >> 2) + stamp[i], py = (Y >> 2) + stamp[i + 1]
      if (px < 0 || py < 0 || px >= pw || py >= ph) continue
      const o = py * pw + px, a = stamp[i + 2] * light, b = words[o] >>> 24
      words[o] = ((a + b - (a * b) / 255) << 24) | 0xffffff
    }
  }

  present() { this.out.putImageData(this.image, 0, 0) }
}

export const pause = () => new Promise((go) => setTimeout(go))

export const RANKS = 4096
let tile

/**
 * A square tile of points for dot drawings. Any first part of the list is spread evenly over the tile, so a grey of 30% is
 * simply the first 30% of the points. The tile repeats without a seam. Gives [x, y, ...] from 0 to 1. It is made once, in
 * small steps, so that the page stays quick meanwhile.
 */
export function evenTile() {
  return tile ??= (async () => {
    const rnd = random(5), side = Math.floor(Math.sqrt(RANKS / 3)), grid = Array.from({ length: side * side }, () => []), out = new Float32Array(RANKS * 2)
    for (let i = 0; i < RANKS; i++) {
      if (i % 700 === 0) await pause()
      let bx = 0, by = 0, best = -1
      const reach = Math.max(1, Math.ceil(side / Math.sqrt(i + 1)))
      for (let t = 0; t < 14; t++) {
        const x = rnd(), y = rnd(), gx = Math.floor(x * side), gy = Math.floor(y * side)
        let near = 9
        const look = (j) => { let dx = Math.abs(out[j * 2] - x), dy = Math.abs(out[j * 2 + 1] - y); if (dx > 0.5) dx = 1 - dx; if (dy > 0.5) dy = 1 - dy; const d = dx * dx + dy * dy; if (d < near) near = d }
        if (reach * 2 + 1 >= side) for (let j = 0; j < i; j++) look(j)
        else for (let q = -reach; q <= reach; q++) for (let p = -reach; p <= reach; p++) grid[((gy + q + side) % side) * side + ((gx + p + side) % side)].forEach(look)
        if (near > best) { best = near; bx = x; by = y }
      }
      out[i * 2] = bx; out[i * 2 + 1] = by
      grid[Math.min(side - 1, Math.floor(by * side)) * side + Math.min(side - 1, Math.floor(bx * side))].push(i)
    }
    return out
  })()
}
