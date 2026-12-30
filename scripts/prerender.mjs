// Last step of the build. Writes the finished page into dist/index.html, so that search engines, link previews and
// visitors on slow connections get every word before any script has run. React then takes over the same markup.
import { readFile, writeFile, rm } from 'node:fs/promises'
import { pathToFileURL } from 'node:url'
import { resolve } from 'node:path'

const page = resolve('dist/index.html')
const { render, person, links, papers, contact, about } = await import(pathToFileURL(resolve('.ssr/entry-server.js')))

const name = person.name.join(' '), home = person.site
const me = {
  '@type': 'Person', '@id': `${home}#me`, name, url: home, image: `${home}img/portrait.webp`, email: `mailto:${person.email}`,
  jobTitle: person.job.title, worksFor: { '@type': 'Organization', name: person.job.at },
  alumniOf: { '@type': 'CollegeOrUniversity', name: 'International Islamic University Chittagong' },
  address: { '@type': 'PostalAddress', addressLocality: 'Chattogram', addressCountry: 'BD' },
  description: contact.text, knowsAbout: about.interests,
  sameAs: links.map((l) => l.href),
}
const articles = papers.filter((p) => p.doi).map((p) => ({
  '@type': 'ScholarlyArticle', name: p.title, headline: p.title, url: `https://doi.org/${p.doi}`, datePublished: String(p.bib.year),
  isPartOf: { '@type': 'PublicationVolume', name: p.bib.booktitle.replace('\\&', '&') },
  author: p.bib.author.split(' and ').map((a) => { const n = a.split(', ').reverse().join(' '); return n === name ? { '@id': `${home}#me` } : { '@type': 'Person', name: n } }),
}))
const data = { '@context': 'https://schema.org', '@graph': [{ '@type': 'ProfilePage', url: home, name: `${name}, medical AI researcher`, mainEntity: { '@id': `${home}#me` } }, me, ...articles] }

const swap = (html, from, to) => {
  if (!(from instanceof RegExp ? from.test(html) : html.includes(from))) throw new Error(`prerender: ${from} is not in dist/index.html`)
  return html.replace(from, () => to)
}
let html = await readFile(page, 'utf8')
const [, script] = html.match(/<script type="module"[^>]*src="([^"]+)"[^>]*><\/script>/) ?? []
if (!script) throw new Error('prerender: the script is not in dist/index.html')
html = swap(html, /\s*<script type="module"[^>]*><\/script>/, '')
html = swap(html, /<link rel="stylesheet" crossorigin /, '<link rel="stylesheet" ')
html = swap(html, '</head>', `  <script type="application/ld+json">${JSON.stringify(data).replace(/</g, '\\u003c')}</script>\n    <script defer src="${script}" onerror="plain()"></script>\n  </head>`)
html = swap(html, '<div id="root"></div>', `<div id="root">${render()}</div>`)
await writeFile(page, html)
await rm('.ssr', { recursive: true, force: true })
console.log(`dist/index.html is ready: ${Math.round(html.length / 1024)} KB, ${papers.length} papers`)
