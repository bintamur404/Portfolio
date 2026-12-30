import { person, slice } from '../content.js'
import { asset } from '../lib/page.js'
import Brain from './Brain.jsx'

const mm = (v) => `${v < -0.5 ? '−' : ''}${Math.abs(Math.round(v))} mm`

// The opening: the cut goes up and comes back once, and after that it follows the mouse
const OPENING = {
  rest: 12, seconds: 3.2, follow: true,
  enter: (t) => 12 + 36 * Math.sin(Math.PI * t) ** 2,
  tell(figure, cut, y) {
    const plane = figure.querySelector('.plane')
    plane.style.transform = `translateY(${y.toFixed(1)}px)`
    plane.firstChild.textContent = `Slice at ${mm(cut)}`
  },
}
// Below it, seen from above: slice after slice, down to the hippocampus
const DOWN = {
  rest: -16, seconds: 2.4, top: true,
  enter: (t) => 60 - 76 * t,
  tell(figure, cut) {
    figure.querySelector('output').textContent = mm(cut)
    figure.classList.toggle('there', cut <= -16)
  },
}

export default function Hero() {
  return (
    <section className="hero" id="top">
      <div className="cover">
        <h1>{person.name.join(' ')}</h1>
        <div className="say">
          <p className="lead">{person.lead}</p>
          <p>{person.what}</p>
          <p className="soft">{person.now}</p>
          <p className="go"><a href="#papers">See the papers</a><a href={asset(person.cv)}>Download CV (PDF)</a></p>
        </div>
        <Brain picture="cut" size={[1044, 972]} move={OPENING}><div className="plane" aria-hidden="true"><span>Slice at 12 mm</span></div></Brain>
      </div>
      <div className="inside">
        <Brain picture="slice" size={[888, 1128]} alt={slice.alt} move={DOWN}>
          <svg viewBox="-73 -92 146 184" aria-hidden="true">
            {[-27, 27].map((x) => <path key={x} d="M-12 3C-15 -9 -5 -18 5 -17C15 -15 17 -2 13 9C9 19 -5 19 -11 10C-13 6 -13 3 -12 3Z" transform={`translate(${x - 1.8} 4)${x > 0 ? ' scale(-1 1)' : ''}`} />)}
          </svg>
          <p className="soft small">Slice at <output>−16 mm</output>, seen from above</p>
        </Brain>
        <div>
          <h2>{slice.title}</h2>
          <p>{slice.text}</p>
          <p className="go"><a href="#paper-cma">Read about CMA-Fusion</a></p>
          <p className="soft small">{slice.credit}</p>
        </div>
      </div>
    </section>
  )
}
