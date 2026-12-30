import { useEffect, useRef } from 'react'
import { projects } from '../content.js'
import { asset } from '../lib/page.js'
import { mountDrone } from '../figures/drone.js'

export default function Projects() {
  const root = useRef(null)
  useEffect(() => mountDrone(root.current), [])
  return (
    <section className="projects" id="projects" aria-labelledby="projects-title" ref={root}>
      <div className="words">
        <h2 id="projects-title">Things I’ve built</h2>
        <ul>
          {projects.map((p) => (
            <li key={p.name}>
              <h3>{p.name}</h3>
              <p className="soft">{p.state}. {p.built}.</p>
              <p>{p.text}</p>
              {p.links && <p className="go">{p.links.map((l) => <a href={l.href} key={l.href}>{l.label}</a>)}</p>}
              {p.note && <p className="soft small">{p.note}</p>}
              {p.photo && <img className="bench" src={asset(`img/${p.photo.src}.webp`)} width="784" height="1024" alt={p.photo.alt} loading="lazy" />}
            </li>
          ))}
        </ul>
      </div>
      <div className="sky">
        <img src={asset('img/detail/drone.webp')} width="1256" height="760" alt="Drawing of a drone with four arms, a battery below and a GPS receiver on a mast" loading="lazy" />
        <canvas aria-hidden="true" />
      </div>
    </section>
  )
}
