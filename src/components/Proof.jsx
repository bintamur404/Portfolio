import { useEffect, useRef, useState } from 'react'
import { awards, certificates } from '../content.js'
import { asset } from '../lib/page.js'
import { mountRack } from '../figures/rack.js'

const label = (c) => [c.from, c.when].filter(Boolean).join('. ')

function Viewer({ index, onClose, onMove }) {
  const box = useRef(null), c = certificates[index]
  useEffect(() => {
    const d = box.current, shown = d.hasAttribute('open')                    // browsers from before 2022 have no dialogs: there it is only shown and hidden
    if (index === null) { if (shown) { if (d.close) d.close(); else d.removeAttribute('open') } } else if (!shown) { if (d.showModal) d.showModal(); else d.setAttribute('open', '') }
  }, [index])
  return (
    <dialog className="viewer" ref={box} aria-label={c?.title} onClose={onClose} onClick={(e) => e.target === box.current && onClose()}
      onKeyDown={(e) => { if (e.key === 'ArrowRight') onMove(1); if (e.key === 'ArrowLeft') onMove(-1) }}>
      {c && (
        <div>
          <img src={asset(`certificates/${c.file}.webp`)} alt={`Certificate: ${c.title}. ${label(c)}.`} />
          <p><b>{c.title}</b><br />{label(c)}</p>
          <p className="go">
            <button type="button" className="text" onClick={() => onMove(-1)}>Previous</button>
            <button type="button" className="text" onClick={() => onMove(1)}>Next</button>
            <button type="button" className="text" onClick={onClose}>Close</button>
          </p>
        </div>
      )}
    </dialog>
  )
}

export default function Proof() {
  const rack = useRef(null), move = useRef(null), [open, setOpen] = useState(null)
  useEffect(() => { const r = mountRack(rack.current, certificates.findIndex((c) => c.first)); move.current = r.move; return r.destroy }, [])
  return (
    <section className="proof" id="certificates" aria-labelledby="proof-title">
      <h2 id="proof-title">Awards and certificates</h2>
      <ul className="awards">{awards.map((a) => <li key={a.what}><span className="year">{a.year}</span><div><h3>{a.what}</h3><p className="soft">{a.where}</p></div></li>)}</ul>
      <ul className="rack" ref={rack} tabIndex={0} aria-label="Certificates. Scroll sideways to see them all">
        {certificates.map((c, i) => (
          <li key={c.file}>
            <button type="button" onClick={() => setOpen(i)} aria-label={`Open ${c.title}`}>
              <img src={asset(`certificates/${c.file}.webp`)} width="1500" height="1080" alt="" loading="lazy" />
            </button>
            <p><b>{c.title}</b><br />{c.from}{c.when && <><br />{c.when}</>}</p>
          </li>
        ))}
      </ul>
      <p className="go">
        <button type="button" className="text" onClick={() => move.current?.(-1)}>Back</button>
        <button type="button" className="text" onClick={() => move.current?.(1)}>Forward</button>
        <span className="soft">{certificates.length} certificates. Open one to read it.</span>
      </p>
      <Viewer index={open} onClose={() => setOpen(null)} onMove={(d) => setOpen((i) => (i + d + certificates.length) % certificates.length)} />
    </section>
  )
}
