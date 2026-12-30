// HemX. Exactly 13,823 dots, one for every blood count the model was evaluated on. They make up a red blood cell, the same
// cell cut in half (the dots of the missing half move onto the cut), or the number itself. The pointer pushes them about.
import { Dots, RANKS, evenTile } from '../lib/dots.js'
import { whileSeen, wake, random, calm } from '../lib/ticker.js'

const N = 13823, DOT = 1.9

// Half the thickness of a red blood cell at a distance r from its middle, as Evans and Fung measured it
const thick = (r) => 0.5 * Math.sqrt(Math.max(0, 1 - r * r)) * (0.207 + 2.003 * r * r - 1.123 * r ** 4) * 1.08

export function mountGrains(box) {
  const canvas = box.querySelector('canvas'), pic = new Dots(canvas), still = calm(), rnd = random(13)
  const make = () => new Float32Array(N), x = make(), y = make(), vx = make(), vy = make(), gx = make(), gy = make(), pull = make(), size = make()
  const px = make(), py = make(), pz = make(), nr = make(), nz = make(), cy = make(), cz = make()          // places on the cell, the way they face, and places on the cut
  let shape = 'cell', known = false, started = false, idle = false, gone = false, turn = 0.6, mouse = null

  // each side of the cell gets half of the dots, evenly spread over the disc: the points of a tile closest to its middle
  const side = (tile, count) => {
    const s = Math.sqrt((RANKS * Math.PI) / count), all = []
    for (let q = -2; q < 2; q++) for (let p = -2; p < 2; p++) for (let i = 0; i < RANKS; i++) { const a = (p + tile[i * 2]) * s, b = (q + tile[i * 2 + 1]) * s, d = Math.hypot(a, b); if (d < 1.04) all.push([a, b, d]) }
    all.sort((a, b) => a[2] - b[2])
    const k = 0.9995 / all[count - 1][2]
    return all.slice(0, count).map(([a, b]) => [a * k, b * k])
  }
  evenTile().then((tile) => {
    if (gone) return
    const front = side(tile, Math.ceil(N / 2)), back = side(Float32Array.from(tile, (_, i) => (i % 2 ? 1 - tile[i - 1] : tile[i + 1])), Math.floor(N / 2))
    for (let i = 0; i < N; i++) {
      const [a, b] = i % 2 ? back[i >> 1] : front[i >> 1], r = Math.hypot(a, b), up = i % 2 ? -1 : 1, slope = (thick(Math.min(1, r + 0.004)) - thick(Math.max(0, r - 0.004))) / 0.008, l = Math.hypot(slope, 1)
      px[i] = a; py[i] = b; pz[i] = thick(r) * up
      nr[i] = -slope / l; nz[i] = up / l
      pull[i] = 26 + rnd() * 46
      do { cy[i] = rnd() * 2 - 1; cz[i] = (rnd() * 2 - 1) * 0.31 } while (Math.abs(cz[i]) > thick(Math.abs(cy[i])))
    }
    known = true
    wake()
  })

  function number() {
    const W = Math.ceil(pic.w), H = Math.ceil(pic.h), c = document.createElement('canvas')
    c.width = W; c.height = H
    const g = c.getContext('2d', { willReadFrequently: true }), rows = ['13,', '823'], em = 200
    g.font = `400 ${em}px "Gothic Condensed", "Arial Narrow", sans-serif`
    const widest = Math.max(...rows.map((t) => g.measureText(t).width)), cap = 0.72, k = Math.min((W * 0.9) / widest, (H * 0.94) / (em * (cap * 2 + 0.2))), step = em * k * (cap + 0.2), top = (H - step - em * k * cap) / 2 + em * k * cap
    g.fillStyle = '#fff'
    rows.forEach((t, i) => { g.setTransform(k, 0, 0, k, (W - widest * k) / 2, top + step * i); g.fillText(t, 0, 0) })
    const d = g.getImageData(0, 0, W, H).data
    let area = 0
    for (let i = 3; i < d.length; i += 4) if (d[i] > 127) area++
    // walk through evenly spread points until every grain has one inside a figure
    const cell = Math.sqrt(area / N), spots = [], nx = Math.floor(W / cell), ny = Math.floor(H / (cell * 0.866)) + 1
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const X = (i + (j % 2) / 2 + 0.25) * cell, Y = (j + 0.5) * cell * 0.866; if (X < W && Y < H && d[(Math.floor(Y) * W + Math.floor(X)) * 4 + 3] > 127) spots.push([X, Y]) }
    for (let i = spots.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [spots[i], spots[j]] = [spots[j], spots[i]] }
    for (let i = 0; i < N; i++) { const s = spots[i % spots.length], off = i < spots.length ? 0 : cell * 0.5; gx[i] = s[0] + off; gy[i] = s[1] + off; size[i] = 0.95 }
  }

  function cell() {
    const half = shape === 'half', { w, h } = pic, R = Math.min(w * 0.47, h * 0.52), tilt = half ? 1.12 + 0.05 * Math.sin(turn * 0.8) : 0.92 + 0.2 * Math.sin(turn * 0.9), az = half ? -1.5708 + 0.32 * Math.sin(turn * 0.7) : turn * 0.55 + 0.7
    const st = Math.sin(tilt), ct = Math.cos(tilt), ca = Math.cos(az), sa = Math.sin(az), e3 = half ? [0, -st, ct] : [st * ca, st * sa, ct], e1 = half ? [Math.sin(az + 1.5708), ct * Math.cos(az + 1.5708), st * Math.cos(az + 1.5708)] : [-sa, ca, 0]
    const e2 = [e3[1] * e1[2] - e3[2] * e1[1], e3[2] * e1[0] - e3[0] * e1[2], e3[0] * e1[1] - e3[1] * e1[0]]
    for (let i = 0; i < N; i++) {
      const r = Math.hypot(px[i], py[i]) || 1, onCut = half && px[i] > 0
      const a = onCut ? 0 : px[i], b = onCut ? cy[i] : py[i], c = onCut ? cz[i] : pz[i], u = onCut ? 1 : (px[i] / r) * nr[i], v = onCut ? 0 : (py[i] / r) * nr[i], q = onCut ? 0 : nz[i]
      gx[i] = w / 2 + (a * e1[0] + b * e2[0] + c * e3[0]) * R
      gy[i] = h / 2 + (a * e1[1] + b * e2[1] + c * e3[1]) * R
      const X = u * e1[0] + v * e2[0] + q * e3[0], Y = u * e1[1] + v * e2[1] + q * e3[1], Z = u * e1[2] + v * e2[2] + q * e3[2]
      const light = onCut ? 0.72 : 0.95 * Math.max(0, -0.6 * X - 0.62 * Y + 0.5 * Z) ** 1.6 + 0.3 * Math.max(0, Z) ** 2 + 0.25 * (1 - Math.max(0, Z)) ** 3
      size[i] = Z < 0 ? 0.3 : 0.42 + light                       // the far side stays faint, so that no dot is missing
    }
  }
  const aim = () => (shape === 'number' ? number() : cell())

  const stop = whileSeen(box, (dt) => {
    if (!known) return false
    if (pic.fit()) {
      aim()
      if (!started) for (let i = 0; i < N; i++) { x[i] = pic.w * (0.5 + (rnd() + rnd() + rnd() - 1.5) * 0.7); y[i] = pic.h * (1.05 + rnd() * 0.2) }                 // they come in from below
      started = true; idle = false
    }
    if (!pic.w) return false
    if (still) { x.set(gx); y.set(gy) } else if (shape !== 'number') { turn += dt * 0.42; cell() }
    else if (idle && !mouse) return false
    const reach = Math.min(pic.w, pic.h) * 0.15, reach2 = reach * reach, drag = Math.exp(-dt * 7.5)
    let far = 0
    pic.clear()
    for (let i = 0; i < N; i++) {
      if (!still) {
        const ax = gx[i] - x[i], ay = gy[i] - y[i], k = pull[i] * dt
        vx[i] = vx[i] * drag + ax * k; vy[i] = vy[i] * drag + ay * k
        if (mouse) {
          const dx = x[i] - mouse[0], dy = y[i] - mouse[1], d2 = dx * dx + dy * dy
          if (d2 < reach2 && d2 > 0.01) { const d = Math.sqrt(d2), f = ((reach - d) / d) * 16 * dt * (0.5 + pull[i] / 50); vx[i] += dx * f; vy[i] += dy * f }
        }
        x[i] += vx[i] * dt * 1.6; y[i] += vy[i] * dt * 1.6
        far = Math.max(far, Math.abs(ax) + Math.abs(ay))
      }
      pic.dot(x[i], y[i], pic.stamp(DOT * Math.max(0.5, size[i])), Math.min(1, 0.05 + size[i]))
    }
    pic.present()
    box.classList.add('live')
    idle = far < 0.5
    return !still && !(shape === 'number' && idle)
  }, { margin: '-10% 0px' })

  const move = (e) => { const b = canvas.getBoundingClientRect(); mouse = [e.clientX - b.left, e.clientY - b.top]; idle = false }
  const leave = () => { mouse = null; idle = false; wake() }
  if (!still) { box.addEventListener('pointermove', move); for (const type of ['pointerleave', 'pointerup', 'pointercancel']) box.addEventListener(type, leave) }
  const ready = document.fonts.load('400 100px "Gothic Condensed"', '13,823').catch(() => {})
  return {
    set(next) { shape = next; ready.then(() => { if (!pic.w) return; aim(); idle = false; wake() }) },
    destroy() { gone = true; stop() },
  }
}
