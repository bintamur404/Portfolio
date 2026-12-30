import { about, links, person } from '../content.js'
import { asset } from '../lib/page.js'

/** One row of the record: its name on the left, the facts on the right. */
const Row = ({ title, children }) => <div><h3>{title}</h3><div>{children}</div></div>

/** A first line that counts, and quieter ones below it. */
const Entry = ({ lines: [first, ...rest] }) => <><p><b>{first}</b></p>{rest.map((t) => <p className="soft" key={t}>{t}</p>)}</>

export default function About() {
  const [user, host] = person.email.split('@')
  return (
    <section className="about" id="about" aria-labelledby="about-title">
      <header>
        <div>
          <h2 id="about-title">{about.title}</h2>
          <p className="lead">{about.lead}</p>
          <dl>
            <div><dt>Position</dt><dd>{about.position}</dd></div>
            <div><dt>Looking for</dt><dd>{about.seeking}</dd></div>
            <div><dt>Email</dt><dd><a href={`mailto:${person.email}`}>{user}<wbr />@{host}</a></dd></div>
            <div><dt>Profiles</dt><dd className="links">{links.map((l) => <a key={l.href} href={l.href}>{l.label}</a>)}</dd></div>
            <div><dt>CV</dt><dd><a href={asset(person.cv)}>Download (PDF)</a></dd></div>
          </dl>
        </div>
        <img className="portrait" src={asset('img/portrait.webp')} width="1086" height="1448" alt={about.photo} />
      </header>
      <div className="record">
        <Row title="Research question">
          <p className="noun">{about.question}</p>
          <div className="halves">{about.answer.map((t) => <p key={t}>{t}</p>)}</div>
        </Row>
        <Row title="Interests"><ul className="thirds">{about.interests.map((t) => <li key={t}>{t}</li>)}</ul></Row>
        <Row title="Education"><Entry lines={about.education} /></Row>
        <Row title="Skills">
          <div className="thirds">{about.skills.map(([name, items]) => <div key={name}><h4>{name}</h4><ul>{items.map((t) => <li key={t}>{t}</li>)}</ul></div>)}</div>
        </Row>
        <Row title="English"><Entry lines={about.english} /></Row>
        <Row title="Service"><Entry lines={about.service} /></Row>
      </div>
    </section>
  )
}
