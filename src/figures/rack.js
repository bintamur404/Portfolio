// The certificates hang side by side on a rail. It is an ordinary sideways scroller, so touch, trackpads, arrow keys and buttons
// all work on it. The one in the middle is in colour and has its name below.
import { clamp, calm } from '../lib/ticker.js'

export function mountRack(rail, start = 0) {
  const items = [...rail.children], still = calm()
  let front = start, asked = 0

  const middle = (i) => items[i].offsetLeft + items[i].offsetWidth / 2 - rail.clientWidth / 2
  const show = (i, behavior = still ? 'instant' : 'smooth') => rail.scrollTo({ left: middle(clamp(i, 0, items.length - 1)), behavior })
  function mark() {
    asked = 0
    front = items.reduce((best, _, i) => (Math.abs(middle(i) - rail.scrollLeft) < Math.abs(middle(best) - rail.scrollLeft) ? i : best), 0)
    items.forEach((li, i) => li.classList.toggle('front', i === front))
  }
  const scroll = () => { asked ||= requestAnimationFrame(mark) }
  const key = (e) => {
    if (e.target !== rail || (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft')) return
    e.preventDefault(); show(front + (e.key === 'ArrowRight' ? 1 : -1))
  }

  const size = new ResizeObserver(() => { show(front, 'instant'); mark() })
  size.observe(rail)
  rail.addEventListener('scroll', scroll, { passive: true }); rail.addEventListener('keydown', key)
  return {
    move: (d) => show(front + d),
    destroy() { cancelAnimationFrame(asked); size.disconnect(); rail.removeEventListener('scroll', scroll); rail.removeEventListener('keydown', key) },
  }
}
