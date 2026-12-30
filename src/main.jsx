import { hydrateRoot, createRoot } from 'react-dom/client'
import App from './App.jsx'
import { fetchAhead, keepPlace } from './lib/page.js'
import './styles.css'

// index.html switches to the plain version of the page if this file never arrives; being here, switch it back
window.siteReady = true
document.documentElement.className = 'js'

const root = document.getElementById('root')
if (root.firstElementChild) hydrateRoot(root, <App />)
else createRoot(root).render(<App />)
keepPlace()
fetchAhead()
