import { useEffect, useRef } from 'react'
import { asset } from '../lib/page.js'
import { mountBrain } from '../figures/brain.js'

/** The brain as dots. The picture is there from the start; the canvas takes over once the scan has arrived. */
export default function Brain({ picture, size, alt = '', move, children }) {
  const box = useRef(null)
  useEffect(() => mountBrain(box.current, move), [move])
  return (
    <div className="brain" ref={box}>
      <img src={asset(`img/brain/${picture}.webp`)} width={size[0]} height={size[1]} alt={alt} />
      <canvas aria-hidden="true" />
      {children}
    </div>
  )
}
