import { useEffect, useRef, useState } from 'react'
import { person } from '../content.js'
import { asset } from '../lib/page.js'
import { mountHeader } from '../figures/header.js'

const NAV = [['#about', 'About'], ['#papers', 'Papers'], ['#path', 'Path'], ['#projects', 'Projects'], ['#certificates', 'Certificates'], ['#contact', 'Contact']]

export default function Header() {
  const root = useRef(null), [open, setOpen] = useState(false), [inverted, setInverted] = useState(false)
  useEffect(() => mountHeader(root.current), [])
  useEffect(() => { document.documentElement.classList.toggle('inverted', inverted) }, [inverted])
  useEffect(() => {
    if (!open) return undefined
    const key = (e) => { if (e.key === 'Escape') { setOpen(false); root.current.querySelector('.menu').focus() } }
    const wide = window.matchMedia('(min-width: 900px)'), grow = () => wide.matches && setOpen(false)
    document.addEventListener('keydown', key); wide.addEventListener('change', grow)
    document.documentElement.classList.add('locked')
    return () => { document.removeEventListener('keydown', key); wide.removeEventListener('change', grow); document.documentElement.classList.remove('locked') }
  }, [open])
  return (
    <header className={open ? 'top open' : 'top'} ref={root}>
      <a className="skip" href="#papers">Skip to the papers</a>
      <a className="name" href="#top" onClick={() => setOpen(false)}><span className="own">{person.short}</span> <span className="trade">{person.trade}</span></a>
      <button type="button" className="menu" aria-expanded={open} aria-controls="nav" onClick={() => setOpen(!open)}>{open ? 'Close' : 'Menu'}</button>
      <nav id="nav" aria-label="Main">
        {NAV.map(([href, text]) => <a href={href} key={href} onClick={() => setOpen(false)}>{text}</a>)}
        <a href={asset(person.cv)}>CV</a>
        <button type="button" className="invert" aria-pressed={inverted} title="Swap black and white, as on an X-ray viewer" onClick={() => setInverted(!inverted)}>Invert</button>
      </nav>
    </header>
  )
}
