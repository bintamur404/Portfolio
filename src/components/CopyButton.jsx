import { useEffect, useState } from 'react'
import { copy } from '../lib/page.js'

export default function CopyButton({ text, children, done = 'Copied' }) {
  const [state, setState] = useState('')
  useEffect(() => {
    if (!state) return undefined
    const t = setTimeout(() => setState(''), 2200)
    return () => clearTimeout(t)
  }, [state])
  return (
    <button type="button" className="text" onClick={async () => setState((await copy(text)) ? done : 'Could not copy')}>
      <span aria-live="polite">{state || children}</span>
    </button>
  )
}
