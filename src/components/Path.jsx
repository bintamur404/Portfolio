import { path } from '../content.js'
import { useArrival } from '../lib/arrival.js'
import { ACROSS, DOWN } from '../lib/trace.js'

/** A strip of chart paper with one heartbeat for each step. The trace draws itself once, from one step to the next. */
export default function Path() {
  return (
    <section className="path" id="path" aria-labelledby="path-title">
      <h2 id="path-title">Path</h2>
      <ol ref={useArrival(0.35)}>
        {path.map((p, i) => (
          <li key={p.when + p.what} style={{ '--i': i }}>
            <svg className="across" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path d={ACROSS} vectorEffect="non-scaling-stroke" /></svg>
            <svg className="down" aria-hidden="true"><path d={DOWN} /></svg>
            <p className="soft">{p.when}</p>
            <h3>{p.what}</h3>
            <p>{p.text}</p>
          </li>
        ))}
      </ol>
    </section>
  )
}
