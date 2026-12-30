// One animation loop for the whole page. A figure is only asked to draw while it is on screen, and the loop stops as soon as
// nothing moves. Scrolling, resizing or moving the mouse starts it again.

const jobs = new Set()
let running = false, last = 0, listening = false

function loop(now) {
  const dt = last ? Math.min((now - last) / 1000, 0.05) : 1 / 60
  let more = false
  last = now
  running = false                                            // so that one failure cannot stop everything for good
  for (const job of jobs) if (job.seen && job.frame(dt)) more = true
  if (more && !running) { running = true; requestAnimationFrame(loop) }
}

export function wake() {
  if (running) return
  running = true
  last = 0
  requestAnimationFrame(loop)
}

/** Calls frame(seconds since the last one) while `el` is within `margin` of the screen, and again for as long as it returns true. */
export function whileSeen(el, frame, { margin = '0px' } = {}) {
  const job = { seen: false, frame }
  const watch = new IntersectionObserver((entries) => {
    job.seen = entries[entries.length - 1].isIntersecting
    if (job.seen) wake()
  }, { rootMargin: margin })
  watch.observe(el)
  jobs.add(job)
  if (!listening) {
    listening = true
    for (const type of ['scroll', 'resize', 'pointermove']) window.addEventListener(type, wake, { passive: true })
    document.fonts?.ready.then(wake)
  }
  return () => { watch.disconnect(); jobs.delete(job) }
}

export const clamp = (v, lo = 0, hi = 1) => Math.min(hi, Math.max(lo, v))
export const calm = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches

/** Small repeatable random generator, so a drawing looks the same on every visit. */
export function random(seed) {
  let s = seed >>> 0
  return () => {
    s = (s + 0x6d2b79f5) >>> 0
    let t = Math.imul(s ^ (s >>> 15), 1 | s)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}
