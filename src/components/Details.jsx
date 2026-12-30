// Six papers in detail. Five have a still drawing with the names of its parts, the last one has the live cell.
import { useEffect, useRef, useState } from 'react'
import { details, papers } from '../content.js'
import { asset } from '../lib/page.js'
import { useArrival } from '../lib/arrival.js'
import { mountGrains } from '../figures/grains.js'
import CopyButton from './CopyButton.jsx'
import { NUMBERS, Status, bibtex, doi } from './Papers.jsx'

/** The big drawing. Every name has a line that ends on its part. */
function Plate({ paper, size: [w, h], alt, tags }) {
  return (
    <figure className={w > h ? 'plate wide fade' : 'plate fade'} ref={useArrival()} style={{ '--shape': w / h }}>
      <img src={asset(`img/detail/${paper}.webp`)} width={w} height={h} alt={alt} loading="lazy" />
      <figcaption>{tags.map(([text, side, x, y, key]) => <span className={`tag ${side}${key ? ' key' : ''}`} key={text} style={{ '--x': x / 100, '--y': y / 100 }}><span>{text}</span><i /></span>)}</figcaption>
    </figure>
  )
}

const SHAPES = [['cell', 'The cell'], ['half', 'Cut in half'], ['number', 'The number']]

function Cell({ alt }) {
  const box = useRef(null), api = useRef(null), [shape, setShape] = useState('cell')
  useEffect(() => { const cell = mountGrains(box.current); api.current = cell; return cell.destroy }, [])
  return (
    <figure className="live">
      <div className="cell" ref={box}><img src={asset('img/detail/hemx.webp')} width="1200" height="920" alt={alt} loading="lazy" /><canvas aria-hidden="true" /></div>
      <figcaption>
        <div className="choice" role="group" aria-label="Shape of the dots">
          {SHAPES.map(([key, text]) => <button type="button" key={key} aria-pressed={shape === key} onClick={() => { setShape(key); api.current.set(key) }}>{text}</button>)}
        </div>
        <p className="soft">Move across the dots to push them around. All 13,823 are there.</p>
      </figcaption>
    </figure>
  )
}

// ---------- small drawings inside the tables ----------

/** Ten people with three scans each. The ones in the test set are filled, and a person who is in both sets gets a line. */
function Split({ test }) {
  const has = (who, n) => test.some(([a, b]) => a === who && b === n)
  return (
    <svg className="split" viewBox="0 0 216 48" aria-hidden="true">
      {Array.from({ length: 10 }, (_, who) => {
        const count = [0, 1, 2].filter((n) => has(who, n)).length
        return (
          <g key={who} transform={`translate(${9 + who * 22} 0)`}>
            {count > 0 && count < 3 && <path d="M0 8V40" />}
            {[0, 1, 2].map((n) => <circle key={n} cy={8 + n * 16} r="5" className={has(who, n) ? 'on' : undefined} />)}
          </g>
        )
      })}
    </svg>
  )
}

/** The tooth's box, dashed, and the detector's box over it. */
function Boxes({ at: [x, y, w, h] }) {
  return (
    <svg className="boxes" viewBox="0 0 56 44" aria-hidden="true">
      <rect x="17" y="9" width="22" height="26" strokeDasharray="2.6 2.4" />
      <rect x={28 + x * 22 - w * 11} y={22 + y * 26 - h * 13} width={w * 22} height={h * 26} className="guess" />
    </svg>
  )
}

const Range = ({ from, to, most }) => <span className="range"><i style={{ left: `${(from / most) * 100}%`, width: `${((to - from) / most) * 100}%` }} /></span>

const CELLS = {
  cma: ([split, test, both]) => [split, <Split test={test} />, both],
  mosaic: ([kind, name, share, box]) => [<span className="kind"><Boxes at={box} />{kind}</span>, name, share],
  pancaudit: ([name, from, to]) => [name, <span className="scale"><Range from={from} to={to} most={130} />{from.toFixed(1)} to {to.toFixed(1)}</span>],
}

function Table({ paper, title, table: { head, rows, note } }) {
  const cells = CELLS[paper] ?? ((row) => row)
  return (
    <div className={`table ${paper}`}>
      <table aria-label={title}>
        <thead><tr>{head.map((t) => <th scope="col" key={t}>{t}</th>)}</tr></thead>
        <tbody>{rows.map((row) => { const [first, ...rest] = cells(row); return <tr key={row[0]}><th scope="row">{first}</th>{rest.map((c, i) => <td key={i}>{c}</td>)}</tr> })}</tbody>
      </table>
      {note && <p className="soft small">{note}</p>}
    </div>
  )
}

const Views = ({ views: { names, note } }) => (
  <figure className="views">
    <img src={asset('img/detail/freqvit-views.webp')} width="1050" height="330" alt="" loading="lazy" />
    <figcaption><ol>{names.map((t) => <li key={t}>{t}</li>)}</ol><p className="soft small">{note}</p></figcaption>
  </figure>
)

function Detail({ item }) {
  const p = papers.find((q) => q.id === item.paper)
  return (
    <article className="detail" id={`paper-${p.id}`} tabIndex={-1} aria-labelledby={`${p.id}-title`}>
      {item.live ? <Cell alt={item.alt} /> : <Plate {...item} />}
      <div className="words">
        <p className="noun" aria-hidden="true">{p.noun}</p>
        <h3 id={`${p.id}-title`}>{p.title}</h3>
        <p className="meta"><Status paper={p} /><span className="soft">{p.venue}</span><span className="soft">{p.role}</span>{p.award && <span>{p.award}</span>}</p>
        <p>{item.text}</p>
        {item.table && <Table paper={p.id} title={p.short} table={item.table} />}
        {item.views && <Views views={item.views} />}
        {(p.doi || p.bib) && <p className="go">{p.doi && <a href={doi(p.doi)}>Read it on IEEE Xplore</a>}{p.bib && <CopyButton text={bibtex(p)} done="Citation copied">Copy BibTeX</CopyButton>}</p>}
      </div>
    </article>
  )
}

export default function Details() {
  return (
    <section className="details" id="details" aria-labelledby="details-title">
      <header>
        <h2 id="details-title">{NUMBERS[details.length]} papers in detail</h2>
        <p className="soft">In every drawing, the solid part is what the paper is about.</p>
      </header>
      {details.map((d) => <Detail item={d} key={d.paper} />)}
    </section>
  )
}
