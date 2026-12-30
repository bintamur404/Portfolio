import { useState } from 'react'
import { details, papers } from '../content.js'
import { asset } from '../lib/page.js'
import { useArrival } from '../lib/arrival.js'
import CopyButton from './CopyButton.jsx'

export const doi = (d) => `https://doi.org/${d}`

// How each drawing opens: where the cut part goes and how much closer it comes, then the way the front piece slides (all in % of the frame).
// Written by tools/plates.py.
const MOVES = {
  mosaic: [2.7, 0.1, 1.044, 36, 25],
  pancaudit: [0.1, 0.2, 1.075, 29, 41],
  neurostack: [0, -4.6, 1.263, 0, -60],
  cma: [5.3, 0.1, 1.157, 38, 18],
  diaxai: [0.5, 0.5, 1.098, 34, 30],
  chdnet: [0.1, 1.5, 1.073, 32, 36],
  freqvit: [1.2, 20.3, 1.3, 28, 43],
  fusesenet: [5.8, 6.3, 1.127, 32, 35],
  hemx: [-0.1, 6.1, 1.122, 30, 40],
  fedneuro: [0.1, -4.1, 1.242, 0, -60],
}

const FILTERS = [
  ['all', 'All', () => true],
  ['first', 'First author', (p) => p.role.startsWith('First')],
  ['published', 'Published', (p) => p.status === 'published'],
  ['accepted', 'Accepted', (p) => p.status === 'accepted'],
  ['review', 'Under review', (p) => p.status === 'review'],
]
export const NUMBERS = ['No', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten', 'Eleven', 'Twelve']
const count = (s) => papers.filter((p) => p.status === s).length

export function bibtex(p) {
  const { type, key, ...fields } = p.bib
  const rows = Object.entries({ title: `{${p.title.replace(/’/g, "'")}}`, ...fields, ...(p.doi ? { doi: p.doi } : {}) })
  return `@${type}{${key},\n${rows.map(([k, v]) => `  ${k} = {${v}}`).join(',\n')}\n}`
}

export const Status = ({ paper }) => (
  <span className="status">
    <svg viewBox="0 0 14 14" width="11" height="11" aria-hidden="true"><circle cx="7" cy="7" r="5.6" />{paper.status !== 'review' && <path d={paper.status === 'published' ? 'M7 1.4a5.6 5.6 0 1 0 .01 0Z' : 'M7 1.4a5.6 5.6 0 0 1 0 11.2Z'} />}</svg>
    {paper.stage}
  </span>
)

/** One picture holds both parts: above, what is left after the cut; below, the piece that comes off. The specimen is whole while
 *  it waits further down the page. When you get to it, its front piece slides off, and it stays open. */
function Specimen({ id }) {
  const [x, y, s, dx, dy] = MOVES[id] ?? [0, 0, 1, 30, 12]
  return (
    <span className="spec" ref={useArrival(0.9)} style={{ '--x': x, '--y': y, '--s': s, '--dx': dx, '--dy': dy }}>
      <span>{['rest', 'piece'].map((k) => <img key={k} className={k} src={asset(`img/cut/${id}.webp`)} width="960" height="1386" alt="" loading="lazy" draggable="false" />)}</span>
    </span>
  )
}

function Authors({ paper }) {
  return paper.authors.map((a, i) => (
    <span key={a}>{i === paper.me ? <b>{a}</b> : a}{i < paper.authors.length - 1 ? (paper.authors[i + 1] === 'et al.' ? ' ' : ', ') : ''}</span>
  ))
}

export default function Papers() {
  const [filter, setFilter] = useState('all')
  const shown = papers.filter(FILTERS.find(([key]) => key === filter)[2])
  return (
    <section className="list" id="papers" aria-labelledby="list-title">
      <header>
        <h2 id="list-title">{NUMBERS[papers.length]} papers</h2>
        <div>
          <p>{NUMBERS[count('published')]} published, {NUMBERS[count('accepted')].toLowerCase()} accepted, {NUMBERS[count('review')].toLowerCase()} under review. My name is in bold. {NUMBERS[details.length]} of them are explained in <a href="#details">more detail</a> below the list.</p>
          <div className="choice" role="group" aria-label="Show">
            {FILTERS.map(([key, text, test]) => <button type="button" key={key} aria-pressed={filter === key} onClick={() => setFilter(key)}>{text} <small>{papers.filter(test).length}</small></button>)}
          </div>
        </div>
      </header>
      <ol>
        {shown.map((p) => (
          <li key={p.id}>
            <details>
              <summary>
                <Specimen id={p.picture ?? p.id} />
                <span className="what"><span className="noun">{p.noun}</span><strong>{p.title}</strong><span className="who"><Authors paper={p} /></span></span>
                <span className="where"><span>{p.venue}</span><Status paper={p} /><span className="text">Summary</span></span>
              </summary>
              <div className="more">
                <p>{p.text}</p>
                <p className="soft">{p.role}{p.award ? `. ${p.award} at ${p.venue}` : ''}. {p.when}.</p>
                <p className="go">
                  {details.some((d) => d.paper === p.id) && <a href={`#paper-${p.id}`}>More about this paper</a>}
                  {p.doi && <a href={doi(p.doi)}>Read it on IEEE Xplore</a>}
                  {p.bib && <CopyButton text={bibtex(p)} done="Citation copied">Copy BibTeX</CopyButton>}
                </p>
              </div>
            </details>
          </li>
        ))}
      </ol>
      <p className="soft small">In every drawing, the solid black part is what the paper is about. The specimens are modelled in code. Only the brain comes from real scans, averaged over 152 people. None of this is patient data.</p>
    </section>
  )
}
