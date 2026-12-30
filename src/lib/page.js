// Small helpers that have to do with the page itself: addresses of files, the clipboard, and your place in the page.

// Files in /public sit next to index.html, whatever folder the site is served from. Full addresses are left alone.
export const asset = (file) => (/^https?:/.test(file) ? file : `./${file}`)

/** Puts text on the clipboard. Falls back to a hidden text box where the clipboard API is blocked. */
export async function copy(text) {
  try {
    await navigator.clipboard.writeText(text)
    return true
  } catch {
    const box = document.createElement('textarea')
    box.value = text
    box.setAttribute('readonly', '')
    box.style.cssText = 'position:fixed;top:0;left:0;opacity:0'
    document.body.append(box)
    box.select()
    let ok = false
    try { ok = document.execCommand('copy') } catch { ok = false }
    box.remove()
    return ok
  }
}

/** Opening an address such as /#about: fonts and pictures can still move the page, so go there once more when they are in. */
export function keepPlace() {
  const el = location.hash.length > 1 && document.getElementById(decodeURIComponent(location.hash.slice(1)))
  if (!el) return
  let left = false
  for (const type of ['wheel', 'touchstart', 'keydown', 'pointerdown']) window.addEventListener(type, () => { left = true }, { once: true, passive: true })
  const loaded = new Promise((done) => { if (document.readyState === 'complete') done(); else window.addEventListener('load', done, { once: true }) })
  Promise.all([loaded, document.fonts.ready]).then(() => setTimeout(() => {
    if (!left) el.scrollIntoView({ behavior: 'instant' })
  }, 60))
}

let moved = false
/**
 * Runs `start` as soon as the page is scrolled for the first time, or at once if that has happened. Until then everything is
 * shown finished, so that a picture taken of the whole page has nothing missing. Returns a function that calls it off.
 */
export function onFirstScroll(start) {
  if (moved) { start(); return () => {} }
  const go = () => { moved = true; start() }
  window.addEventListener('scroll', go, { once: true, passive: true })
  return () => window.removeEventListener('scroll', go)
}

/** On a computer, fetches the pictures further down once the page itself is there, so that none is missing when you get to it. */
export function fetchAhead() {
  const fetch_ = () => { if (innerWidth >= 900 && !navigator.connection?.saveData) for (const img of document.querySelectorAll('img[loading=lazy]')) img.loading = 'eager' }
  const later = () => (window.requestIdleCallback ?? setTimeout)(fetch_)
  if (document.readyState === 'complete') later(); else window.addEventListener('load', later, { once: true })
}
