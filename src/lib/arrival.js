import { useEffect, useRef } from 'react'
import { calm } from './ticker.js'
import { onFirstScroll } from './page.js'

const STEPS = Array.from({ length: 21 }, (_, i) => i / 20)

/**
 * For something that comes in once, when you first get to it: gives the element the class `waiting` while it is further down,
 * and takes it away when enough of it is in the window and its pictures are ready. What the class does is up to the styles.
 * `share` is the part that has to be visible. For something taller than the window it is the part of the window it has to fill.
 */
export function useArrival(share = 0.1) {
  const box = useRef(null)
  useEffect(() => {
    if (calm()) return undefined
    const el = box.current, show = () => el.classList.remove('waiting')
    let eye
    const off = onFirstScroll(() => {
      if (el.getBoundingClientRect().top < innerHeight) return
      el.classList.add('waiting')
      eye = new IntersectionObserver((seen) => {
        if (!seen.some((e) => e.intersectionRatio >= share || e.intersectionRect.height >= innerHeight * share)) return
        eye.disconnect()
        Promise.all([el, ...el.querySelectorAll('img')].map((i) => i.decode?.())).then(show, show)
      }, { threshold: STEPS })
      eye.observe(el)
    })
    return () => { off(); eye?.disconnect(); show() }
  }, [share])
  return box
}
