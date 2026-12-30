// The FPV drone, modelled on the one in the photo and drawn as dots. It hovers beside the list of projects, leans into the
// scrolling, and at its own entry it comes down and opens: circuit boards on top, four cells in the battery below.
// tools/drone.py has put the dots in place. What stands in front of what, and what the light reaches, changes with every
// movement, so that is worked out here, for a quarter of the dots at a time. It takes a few milliseconds on any computer.
import { Dots, RANKS, evenTile } from '../lib/dots.js'
import { loadVolume, slices } from '../lib/volume.js'
import { whileSeen, wake, clamp, calm, random } from '../lib/ticker.js'

const HUBS = [45, 135, 225, 315].map((d) => { const a = (d * Math.PI) / 180; return [Math.cos(a) * 100, Math.sin(a) * 100] })
const REACH = 57, HIGH = 25, RINGS = [1, 0.93, 0.8, 0.66, 0.5, 0.34], ROUND = 64, ALONG = 26           // the propellers: mm, height, blur, dots in a ring and on half a blade
const WIDE = 314, TALL = 190, CLOSED = 99, OPEN = 13                                                   // the room it needs, and the height of the cut, in mm

const lerp = (a, b, t) => a + (b - a) * t
/** 0 at a, 1 at b, eased at both ends */
const ramp = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t) }
const unit = (v) => { const l = Math.hypot(...v); return v.map((x) => x / l) }

async function load() {
  await loadVolume('drone')
  const v = window.DRONE, shape = await slices(v.shape, v.n, v.cols), scan = await slices(v.scan, v.n, v.cols), room = await slices(v.rooms.picture, v.rooms.n, v.rooms.cols), tile = await evenTile()
  const raw = atob(v.dots), n = raw.length / 8, make = () => new Float32Array(n), luck = random(11)
  const dots = { x: make(), y: make(), z: make(), nx: make(), ny: make(), nz: make(), open: make(), luck: make(), other: make() }
  for (let i = 0; i < n; i++) {
    const b = (k) => raw.charCodeAt(i * 8 + k), way = (b(5) / 128) * Math.PI, up = b(6) / 127.5 - 1, flat = Math.sqrt(1 - up * up)
    dots.x[i] = (((b(0) << 4) | (b(1) >> 4)) - 2048) / 16
    dots.y[i] = ((((b(1) & 15) << 8) | b(2)) - 2048) / 16
    dots.z[i] = (((b(3) << 4) | (b(4) >> 4)) - 2048) / 16
    dots.nx[i] = Math.cos(way) * flat; dots.ny[i] = Math.sin(way) * flat; dots.nz[i] = up
    dots.open[i] = (b(7) / 255) * 1.15
    dots.luck[i] = luck(); dots.other[i] = luck()
  }
  return { ...v, shape, scan, room, tile, dots }
}

/** Answers questions about the shape. */
function solid({ shape, scan, room, rooms: { n: [mx, my] }, n: [nx, ny, nz], step, origin: [ox, oy, oz] }) {
  const layer = nx * ny, wide = (step * nx) / mx, hx = ox + nx * step, hy = oy + ny * step, hz = oz + nz * step, edge = step * 0.51
  const read = (list, x, y, z) => {
    const fx = (x - ox) / step - 0.5, fy = (y - oy) / step - 0.5, fz = (z - oz) / step - 0.5, i = fx | 0, j = fy | 0, k = fz | 0, a = fx - i, b = fy - j, c = fz - k
    const o = k * layer + j * nx + i, e = o + layer, w = 1 - a, v = 1 - b
    return ((list[o] * w + list[o + 1] * a) * v + (list[o + nx] * w + list[o + nx + 1] * a) * b) * (1 - c) + ((list[e] * w + list[e + 1] * a) * v + (list[e + nx] * w + list[e + nx + 1] * a) * b) * c
  }
  /** Distance to the surface in mm, below 0 inside. It is only known close to it. */
  const away = (x, y, z) => (read(shape, x, y, z) - 128) / 20
  const free = (x, y, z) => room[(((z - oz) / wide) | 0) * mx * my + (((y - oy) / wide) | 0) * mx + (((x - ox) / wide) | 0)]
  return {
    away, free, tone: (x, y, z) => read(scan, x, y, z),
    /** How open the way is from a point in a direction, from 0 to 1. It is less when something comes close to it. */
    way(x, y, z, [dx, dy, dz], t, far, cut, base, gain, least) {
      const ax = (ox + edge - x) / dx, bx = (hx - edge - x) / dx, ay = (oy + edge - y) / dy, by = (hy - edge - y) / dy, az = (oz + edge - z) / dz, bz = (hz - edge - z) / dz
      const end = dz > 0 ? Math.min(far, (cut - z) / dz) : far, last = Math.min(end, Math.max(ax, bx), Math.max(ay, by), Math.max(az, bz))
      let open = 1
      for (t = Math.max(t, Math.min(ax, bx), Math.min(ay, by), Math.min(az, bz)); t < last;) {
        const X = x + dx * t, Y = y + dy * t, Z = z + dz * t, r = free(X, Y, Z)
        if (r > 6) { t += r; continue }
        const d = away(X, Y, Z)
        open = Math.min(open, base + (gain * d) / t)
        if (open < 0.04) return 0
        t += Math.max(d * 0.9, least)
      }
      return Math.min(open, base + (gain * 6.3) / Math.min(end, 122))                                  // the far side of the drone gets a little less light
    },
  }
}

class Drawing {
  constructor(canvas, drone) {
    Object.assign(this, { drone, pic: new Dots(canvas), ask: solid(drone), light: new Float32Array(drone.dots.x.length), turn: 0, face: { cut: null }, known: false })
  }

  /** One picture. at: { turn, tilt (degrees), cut (mm), x, y, scale }. whole: work everything out at once. */
  draw({ turn, tilt, cut, x, y, scale }, { time, spin, props, dot, spacing, whole }) {
    const { pic, ask, light, drone } = this, d = drone.dots, a = (turn * Math.PI) / 180, b = (tilt * Math.PI) / 180, size = dot * 0.8
    const right = [-Math.cos(a), Math.sin(a), 0], back = [Math.sin(a) * Math.cos(b), Math.cos(a) * Math.cos(b), Math.sin(b)], up = [-back[2] * right[1], back[2] * right[0], back[0] * right[1] - back[1] * right[0]]
    const mix = (p, q, r) => unit(right.map((v, i) => v * p + up[i] * q + back[i] * r)), lamp = mix(-0.52, 0.6, 0.6), soft = mix(-0.1, -0.35, 0.9), [bx, by, bz] = back
    const X = (p, q) => x + (p * right[0] + q * right[1]) * scale, Y = (p, q, r) => y - (p * up[0] + q * up[1] + (r - drone.middle) * up[2]) * scale
    const count = drone.steps.reduce((last, [far, all]) => (far * scale > 2.1 ? all : last), drone.steps[0][1])
    pic.clear()

    // how bright each dot is: 0 when it is turned away, or something stands in front of it
    const every = whole || !this.known ? 1 : 4
    this.turn = (this.turn + 1) % every
    for (let i = this.turn; i < count; i += every) {
      const nx = d.nx[i], ny = d.ny[i], nz = d.nz[i], px = d.x[i], py = d.y[i], pz = d.z[i], facing = nx * bx + ny * by + nz * bz
      light[i] = 0
      if (facing < 0.02 || pz > cut) continue
      const seen = ask.way(px + nx * 0.7, py + ny * 0.7, pz + nz * 0.7, back, 1.2, 210, cut, 0.5, 6, 0.9)
      if (!seen) continue
      const sun = nx * lamp[0] + ny * lamp[1] + nz * lamp[2], fill = Math.max(0, nx * soft[0] + ny * soft[1] + nz * soft[2])
      const lit = sun > 0 ? 0.98 * sun ** 1.35 * Math.min(1, ask.way(px + nx * 0.8, py + ny * 0.8, pz + nz * 0.8, lamp, 1.5, 60, cut, 0.55, 5, 1.2)) : 0
      const s = seen * d.open[i] * (0.06 + lit + 0.5 * fill * fill + 0.3 * (1 - facing) ** 3) * ramp(0, 0.22, facing)
      if (s > 0.05 + d.luck[i] * 0.13) light[i] = Math.min(1, s)
    }
    this.known = true
    for (let i = 0; i < count; i++) {
      const s = light[i], over = d.z[i] - cut
      if (s && over <= 0) pic.slide(X(d.x[i], d.y[i]), Y(d.x[i], d.y[i], d.z[i]), size * (0.6 + 0.66 * Math.sqrt(s)), Math.min(1, 0.22 + s * 1.12))
      else if (over > 0) {                                                                             // cut away: a few dots linger and drift upwards
        const keep = 0.7 * Math.exp(-over / 46), facing = d.nx[i] * bx + d.ny[i] * by + d.nz[i] * bz
        if (d.luck[i] > keep * 0.4 || facing < -0.15) continue
        const drift = (time * 0.03 * (0.5 + d.other[i]) + d.luck[i] * 7) % 1, out = 1 + drift * 0.05
        pic.slide(X(d.x[i] * out, d.y[i] * out), Y(d.x[i] * out, d.y[i] * out, d.z[i] + drift * 16), size * 0.8, (0.16 + 0.5 * (1 - Math.abs(facing))) * Math.sin(drift * Math.PI) * ramp(0, 0.05, keep))
      }
    }

    // the face of the cut. Which dots light up only changes with its height
    if (cut < 60) {
      if (this.face.cut !== cut || this.face.scale !== scale) this.face = { cut, scale, list: this.section(cut, (Math.sqrt(RANKS * 0.87) * spacing) / scale) }
      const { list } = this.face
      for (let i = 0; i < list.length; i += 3) pic.slide(X(list[i], list[i + 1]), Y(list[i], list[i + 1], cut), size * 0.94 * (0.74 + 0.3 * list[i + 2]), Math.min(1, 0.5 + 0.55 * list[i + 2]))
    }

    // the propellers: two blades, and the blur they leave
    const total = HUBS.length * (RINGS.length * ROUND + 2 * ALONG), most = Math.round(total * props)
    let n = 0
    const put = (px, py, wide, bright) => { if (n++ < most) { const seen = ask.way(px + bx * 0.35, py + by * 0.35, HIGH + bz * 0.35, back, 1.2, 210, cut, 0.5, 6, 0.9); if (seen) pic.slide(X(px, py), Y(px, py, HIGH), size * wide, Math.min(1, bright * seen)) } }
    HUBS.forEach(([hx, hy], i) => {
      const angle = spin * (i % 2 ? 1 : -1) + i, c = Math.cos(angle), s = Math.sin(angle)
      RINGS.forEach((r, q) => {
        for (let j = 0; j < ROUND; j++) {
          const w = (j / ROUND) * 6.2832 + q * 0.7 + angle * 0.13, near = Math.abs(Math.cos(w - angle)) ** 26
          put(hx + Math.cos(w) * REACH * r, hy + Math.sin(w) * REACH * r, (q ? 0.5 : 0.62) + near * 0.5, (q ? 0.16 : 0.5) + near * 0.6)
        }
      })
      for (const side of [REACH, -REACH]) for (let j = 0; j < ALONG; j++) {
        const r = 0.06 + (j / (ALONG - 1)) * 0.94, w = 2.6 * Math.sin(Math.min(1, r * 1.3) * 2.2) * (j % 2 ? 1 : -1)
        put(hx + c * r * side - s * w, hy + s * r * side + c * w, 1, 0.95)
      }
    })
    pic.present()
  }

  /** The dots of the cut at a height: [x, y, tone, ...] in mm. */
  section(cut, side) {
    const { ask, drone: { tile, n: [nx, ny], step, origin: [ox, oy] } } = this, out = [], wide = nx * step, deep = ny * step, edge = step * 0.51
    for (let q = 0; q * side < deep; q++) for (let p = 0; p * side < wide; p++) for (let i = 0; i < RANKS; i++) {
      const u = (p + tile[i * 2]) * side, w = (q + tile[i * 2 + 1]) * side
      if (u < edge || w < edge || u > wide - edge || w > deep - edge) continue
      const x = ox + u, y = oy + w
      if (ask.free(x, y, cut) > 1) continue
      const d = ask.away(x, y, cut)
      if (d > 0.3) continue
      const tone = Math.max(0.1 + (ask.tone(x, y, cut) / 255) ** 1.25 * 0.92, 1 - ramp(0.1, 0.5, Math.abs(d + 0.25)))                   // the rim of the cut is drawn as a line
      if ((i + 0.5) / RANKS < tone) out.push(x, y, tone)
    }
    return out
  }
}

/** Lets the drone fly beside the list. Until it can, or if anything goes wrong, its still picture stays. */
export function mountDrone(root) {
  if (calm()) return () => {}
  const sky = root.querySelector('.sky'), [img, canvas] = sky.children, own = root.querySelector('ul').lastElementChild
  let drawing, time = 0, spin = 0, lean = 0, x = 0, tx = 0, before = null, gone = false

  const stop = whileSeen(root, (dt) => {
    if (!drawing) return false
    const { pic } = drawing, H = window.innerHeight, box = img.getBoundingClientRect(), place = canvas.getBoundingClientRect(), { top, bottom } = root.getBoundingClientRect()
    if (pic.fit()) drawing.face.cut = null
    const speed = before === null ? 0 : (top - before) / dt / H
    before = top
    if (!pic.w || top > H - 1 || bottom < 1 || place.top > H - 1 || place.bottom < 1) return false      // out of sight. On a phone it stays above the list
    const free = getComputedStyle(canvas).position === 'fixed', k = 1 - Math.exp(-dt * 4)
    time += dt; spin += dt * 9
    lean += (clamp(speed * 26, -22, 22) - lean) * k; x += (tx - x) * k
    const land = free ? ramp(H * 0.95, H * 0.45, own.getBoundingClientRect().top) : 0, hover = (1 - land) * (Math.sin(time * 1.6) * 5 + Math.sin(time * 2.7) * 2)
    const small = Math.min(window.innerWidth, H) < 600, scale = Math.min(box.width / WIDE, box.height / TALL), big = clamp(scale / 2.7, 1, 1.7), far = free ? x : 0
    drawing.draw({
      turn: lerp(206 + far * 16 + Math.sin(time * 0.3) * 8, 214, land), tilt: lerp(27 + lean, 36, land), cut: lerp(CLOSED, OPEN, ramp(0.5, 1, land)),
      x: box.left - place.left + box.width / 2 + far * 14, y: box.top - place.top + box.height / 2 + hover + land * H * 0.05, scale,
    }, { time, spin, props: 1 - ramp(0.6, 0.95, land), dot: (small ? 1.7 : 2) * big, spacing: (small ? 2.4 : 2.9) * big })
    sky.classList.add('live')
    return true
  })
  // it hovers in the window only while you are here. Otherwise its still picture stands in the page, where a picture of the whole page finds it
  const here = new IntersectionObserver((seen) => {
    const on = seen[seen.length - 1].isIntersecting && window.innerHeight < 2600
    sky.classList.toggle('hovers', on)
    if (!on) sky.classList.remove('live')
  })
  here.observe(root)
  const move = (e) => { if (e.pointerType !== 'touch') tx = (e.clientX / innerWidth) * 2 - 1 }
  window.addEventListener('pointermove', move, { passive: true })
  const near = new IntersectionObserver((seen) => {                                                    // its data is only fetched once you come close
    if (!seen.some((e) => e.isIntersecting)) return
    near.disconnect()
    load().then((drone) => { if (!gone) { drawing = new Drawing(canvas, { ...drone, middle: drone.origin[2] + (drone.n[2] * drone.step) / 2 }); wake() } }, () => {})
  }, { rootMargin: '150% 0px' })
  near.observe(root)
  return () => { gone = true; stop(); here.disconnect(); near.disconnect(); window.removeEventListener('pointermove', move) }
}
