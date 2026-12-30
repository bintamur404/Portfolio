import { contact, links, person } from '../content.js'
import { asset } from '../lib/page.js'
import Brain from './Brain.jsx'
import CopyButton from './CopyButton.jsx'

// The end undoes the beginning: the brain closes again
const CLOSING = { rest: 88, seconds: 2.4, enter: (t) => 118 * t - 30 }

export default function Contact() {
  const [user, host] = person.email.split('@')
  return (
    <footer className="contact" id="contact" aria-labelledby="contact-title">
      <div>
        <h2 id="contact-title">{contact.title}</h2>
        <p className="lead">{contact.text}</p>
        <p className="mail"><a href={`mailto:${person.email}`}>{user}<wbr />@{host}</a></p>
        <p className="go"><CopyButton text={person.email} done="Address copied">Copy the address</CopyButton><a href={asset(person.cv)}>Download CV (PDF)</a></p>
        <ul className="links">
          {links.map((l) => <li key={l.href}><a href={l.href}>{l.label}</a></li>)}
          <li><a href={`tel:${person.phone.replace(/\s/g, '')}`}>{person.phone}</a></li>
        </ul>
      </div>
      <Brain picture="whole" size={[1044, 972]} move={CLOSING} />
      <p className="soft small">{person.name.join(' ')}, {person.place}. The brain is built from the ICBM 152 template, © 1993–2009 Louis Collins, McConnell Brain Imaging Centre, Montreal Neurological Institute, McGill University. <a href={asset('LICENSES.txt')}>Licences</a></p>
    </footer>
  )
}
