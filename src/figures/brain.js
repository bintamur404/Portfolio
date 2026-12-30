// The brain. Its outside is a set of dots seen from one side, worked out beforehand by tools/brain.py: each one knows from which
// height of the cut on something stands in front of it. The face of the cut is read from the scan at that height. Drawing it
// takes a few milliseconds on any computer, and nothing is drawn while nothing moves.
import { Dots, RANKS, evenTile, pause } from '../lib/dots.js'
import { loadVolume, slices } from '../lib/volume.js'
import { whileSeen, wake, clamp, calm } from '../lib/ticker.js'

const SPACING = 2.7, ABOVE = { right: [1, 0, 0], up: [0, 1, 0] }
let loaded

const load = () => loaded ??= loadVolume('brain').then(unpack)

/** All in small steps, so that the page stays quick meanwhile. */
async function unpack() {
  const v = window.BRAIN, [nx, ny, nz] = v.n, layer = nx * ny
  const scan = await slices(v.scan, v.n, v.cols), shape = await slices(v.shape, v.n, v.cols), tile = await evenTile(), raw = atob(v.dots), n = raw.length / 6
  const make = () => new Float32Array(n), dots = { x: make(), y: make(), z: make(), hidden: make(), light: make() }
  for (let i = 0, o = 0; i < n; i++, o += 6) {
    const a = raw.charCodeAt(o), b = raw.charCodeAt(o + 1), c = raw.charCodeAt(o + 2), h = raw.charCodeAt(o + 4)
    dots.x[i] = (((a << 4) | (b >> 4)) - 2048) / 16
    dots.y[i] = ((((b & 15) << 8) | c) - 2048) / 16
    dots.z[i] = (raw.charCodeAt(o + 3) - 1) / 1.75 + v.low
    dots.hidden[i] = h === 255 ? Infinity : (h - 1) / 1.75 + v.low
    dots.light[i] = raw.charCodeAt(o + 5) / 255
  }
  const ever = shape.slice(0, layer)                         // the places that are inside at any height
  for (let k = 1, o = layer; k < nz; k++) for (let i = 0; i < layer; i++, o++) if (shape[o] < ever[i]) ever[i] = shape[o]
  await pause()
  return { ...v, scan, shape, ever, tile, dots }
}

/** Draws the brain on a canvas, cut at any height. top: seen from straight above, only the slice itself. */
class Drawing {
  constructor(canvas, brain, top) {
    Object.assign(this, { brain, pic: new Dots(canvas), top, view: top ? ABOVE : brain })
    this.box = top ? [148, 188, 1.8, -15] : [174, 162, 13.2, -6.7]                                 // width, height and middle of the whole brain in this view, in mm
  }

  /** Lays everything out again when the size has changed. */
  fit() {
    const { pic, brain, view: { right, up }, box } = this
    if (!pic.fit()) return false
    const s = this.scale = Math.min(pic.w / box[0], pic.h / box[1]), big = 2 * clamp(s / 2.9, 0.92, 1.4), gap = SPACING * big * 0.5
    this.x = pic.w / 2 - box[2] * s; this.y = pic.h / 2 + box[3] * s
    // every place of the cut face where a dot may light up: the corner of the scan it lies next to, how far from it, its rank, its place on the canvas
    const { n: [nx, ny], step, origin, ever, tile } = brain, side = (Math.sqrt(RANKS * 0.87) * gap) / s, at = [], spots = []
    for (let q = 0; q * side < ny * step; q++) for (let p = 0; p * side < nx * step; p++) for (let i = 0; i < RANKS; i++) {
      const u = (p + tile[i * 2]) * side, w = (q + tile[i * 2 + 1]) * side, fx = u / step - 0.5, fy = w / step - 0.5, a = Math.floor(fx), b = Math.floor(fy), o = b * nx + a
      if (a < 0 || b < 0 || a > nx - 2 || b > ny - 2 || Math.min(ever[o], ever[o + 1], ever[o + nx], ever[o + nx + 1]) > 140) continue
      const x = origin[0] + u, y = origin[1] + w
      at.push(o); spots.push(fx - a, fy - b, ((i + 0.5) / RANKS) * 255, this.x + (x * right[0] + y * right[1]) * s, this.y - (x * up[0] + y * up[1]) * s)
    }
    this.at = Int32Array.from(at); this.spots = Float32Array.from(spots)
    // for every tone from 0 to 255: how many of the dots light up, and how they look
    this.tones = Array.from({ length: 256 }, (_, i) => { const t = i / 255; return { full: (0.1 + t ** 1.25 * 0.92) * 255, stamp: pic.stamp(big * (0.7 + 0.28 * t)), light: Math.min(1, 0.5 + 0.55 * t) } })
    // the outside: as many dots as keep an even distance at this size
    const { steps, dots: { x, y, light } } = brain, count = this.top ? 0 : steps.reduce((last, [far, all]) => (far * s > gap * 0.93 ? all : last), steps[0][1])
    this.outside = Array.from({ length: count }, (_, i) => ({ x: this.x + x[i] * s, y: this.y - y[i] * s, stamp: pic.stamp(big * (0.6 + 0.66 * Math.sqrt(light[i]))), light: Math.min(1, 0.22 + light[i] * 1.12) }))
    this.trace = pic.stamp(big * 0.7)
    return true
  }

  /** The height on the canvas of the plane that cuts at `mm`. */
  level(mm) { return this.y - mm * this.view.up[2] * this.scale }

  draw(cut) {
    const { pic, brain, at, spots, tones, outside } = this, { scan, shape, dots: { z, hidden, light }, n: [nx, ny, nz], step, origin } = brain, layer = nx * ny
    pic.clear()
    for (let i = 0; i < outside.length; i++) {
      const d = outside[i]
      if (z[i] <= cut) { if (cut < hidden[i]) pic.dot(d.x, d.y, d.stamp, d.light) }
      else if (hidden[i] === Infinity && (i * 0.618034) % 1 < 0.34 * Math.exp((cut - z[i]) / 60)) pic.dot(d.x, d.y, this.trace, 0.2 + 0.34 * light[i])             // a trace of what has been taken off
    }
    const h = (cut - origin[2]) / step - 0.5, k = Math.floor(h), c = h - k
    if (k >= 0 && k < nz - 1) {
      const lift = Math.round(cut * this.view.up[2] * this.scale * pic.dpr) / pic.dpr              // whole pixels, so that the dots keep their distance
      for (let i = 0, j = 0; i < at.length; i++, j += 5) {
        const o = k * layer + at[i], e = o + layer, a = spots[j], b = spots[j + 1], w = 1 - a, v = 1 - b, p = w * v, q = a * v, r = w * b, s = a * b
        const deep = (shape[o] * p + shape[o + 1] * q + shape[o + nx] * r + shape[o + nx + 1] * s) * (1 - c) + (shape[e] * p + shape[e + 1] * q + shape[e + nx] * r + shape[e + nx + 1] * s) * c
        if (deep > 140) continue
        const tone = tones[((scan[o] * p + scan[o + 1] * q + scan[o + nx] * r + scan[o + nx + 1] * s) * (1 - c) + (scan[e] * p + scan[e + 1] * q + scan[e + nx] * r + scan[e + nx + 1] * s) * c) | 0]
        const edge = 319 - Math.abs(deep - 118) * 16, rank = spots[j + 2]                                         // the rim of the cut is drawn as a line
        if (rank < tone.full || rank < edge) { const look = edge > tone.full ? tones[Math.min(255, Math.max(0, edge | 0))] : tone; pic.dot(spots[j + 3], spots[j + 4] - lift, look.stamp, look.light) }
      }
    }
    pic.present()
  }
}

const smooth = (t) => t * t * (3 - 2 * t)

/**
 * Brings the brain of a figure to life. Until then, or if anything goes wrong, its still picture stays.
 * rest: the height of the cut when nothing happens, in mm. enter(t): the height while it comes in, for t from 0 to 1.
 * seconds: how long that takes. follow: the mouse moves the cut. top: seen from above. tell(figure, cut, height of the plane on the
 * canvas): what else has to change with it.
 */
export function mountBrain(figure, { rest, enter, seconds = 2, follow = false, top = false, tell }) {
  const canvas = figure.querySelector('canvas'), still = calm()
  let drawing, cut = rest, goal = rest, t = still || !enter ? 1 : 0, going = false, drawn = null, gone = false
  const show = () => { drawing.draw(cut); drawn = cut; tell?.(figure, cut, drawing.level(cut)); figure.classList.add('live') }

  const stop = whileSeen(figure, (dt) => {
    if (!drawing) return false
    if (drawing.fit()) drawn = null
    if (!drawing.pic.w) return false
    if (t < 1) {
      going ||= figure.getBoundingClientRect().top < innerHeight * 0.7
      if (going) t = Math.min(1, t + dt / seconds)
      cut = enter(smooth(t))
    } else cut = Math.abs(goal - cut) < 0.05 ? goal : cut + (goal - cut) * (1 - Math.exp(-dt * 7))
    if (cut !== drawn) show()
    return t < 1 ? going : cut !== goal
  })
  const move = (e) => {
    if (e.pointerType === 'touch' || !drawing?.scale) return
    t = 1
    goal = clamp((drawing.y - (e.clientY - canvas.getBoundingClientRect().top)) / (drawing.view.up[2] * drawing.scale), -44, 88)
  }
  const leave = () => { goal = rest; wake() }
  if (follow && !still) { figure.addEventListener('pointermove', move); figure.addEventListener('pointerleave', leave) }
  load().then((brain) => {
    if (gone) return
    drawing = new Drawing(canvas, brain, top)
    const r = figure.getBoundingClientRect()
    if (enter && Math.abs(enter(0) - rest) > 1 && r.top < innerHeight && r.bottom > 0) t = 1        // you are already looking at the picture: leave it as it is
    wake()
  }, () => {})
  return () => { gone = true; stop(); figure.removeEventListener('pointermove', move); figure.removeEventListener('pointerleave', leave) }
}
