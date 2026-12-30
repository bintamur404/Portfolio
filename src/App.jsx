import Header from './components/Header.jsx'
import Hero from './components/Hero.jsx'
import About from './components/About.jsx'
import Papers from './components/Papers.jsx'
import Details from './components/Details.jsx'
import Path from './components/Path.jsx'
import Projects from './components/Projects.jsx'
import Proof from './components/Proof.jsx'
import Contact from './components/Contact.jsx'

export default function App() {
  return (
    <>
      <Header />
      <main>
        <Hero />
        <div className="paper"><About /><Papers /></div>
        <Details />
        <div className="paper"><Path /></div>
        <Projects />
        <div className="paper"><Proof /></div>
      </main>
      <Contact />
    </>
  )
}
