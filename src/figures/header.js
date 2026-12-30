// The top bar: it shows my name once the big one has scrolled away, and marks the section you are in.
import { whileSeen } from '../lib/ticker.js'

export function mountHeader(bar) {
  const links = [...bar.querySelectorAll('nav a[href^="#"]')], sections = links.map((a) => [a, document.querySelector(a.getAttribute('href'))])
  const name = document.querySelector('h1')
  let here = null
  return whileSeen(document.body, () => {
    bar.classList.toggle('named', name.getBoundingClientRect().bottom < bar.offsetHeight)
    let at = null, top = -Infinity
    for (const [a, s] of sections) { const t = s.getBoundingClientRect().top; if (t < innerHeight * 0.45 && t > top) { at = a; top = t } }
    if (at !== here) { here?.removeAttribute('aria-current'); at?.setAttribute('aria-current', 'true'); here = at }
  })
}
