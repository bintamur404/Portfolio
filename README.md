# Portfolio of Abdullah Ibne Tayeb Tamur

https://bintamur404.github.io/Portfolio/

React 19 and Vite, and nothing else. The brain, the red blood cell and the drone are drawn as dots on an ordinary canvas, so they need no graphics card, and nothing is drawn while nothing moves. All other figures are still pictures.

## Change something

Every word, date, number and link is in [`src/content.js`](src/content.js), including the About section: position, research interests, education, skills, English and service. Edit it, commit, push to `main`, and the site updates itself in about a minute.

**A new paper.** Copy an entry in `papers` and change it. The totals ("Ten papers", "Three published") and the filters are counted from that list. Its drawing is `public/img/cut/<id>.webp`; to use a drawing that is already there, add `picture: 'cma'` to the entry, with the id of the paper that has it. When a paper moves from accepted to published, change `status` to `published` and `stage` to `Published`, and add its `doi`.

**A new step on the path.** Add an entry to `path`. It gets its own heartbeat.

**A new CV.** Replace `public/Abdullah_Tamur_CV_2027.pdf` and keep the file name, so links people already have still work.

**A new certificate.** Turn it into a picture, run the line below, then add an entry to `certificates` in `src/content.js`.

    python tools/pictures.py certificate scan.png icra-2027

**A new portrait.** This crops the photo to 3:4 and makes it the right size. Its colours stay as they are.

    python tools/pictures.py portrait me.png

**The details of a paper.** The six papers with a big drawing are in `details`: the text, the small table, and `tags`, the names beside the drawing. A tag has the words, the side they stand on, and the place the line points at, counted in % of the drawing from its upper left corner.

**A different drawing.** Every drawing is a small 3D model in `tools/plates.py`. Change the model, then make the picture for the list of papers and the big one for the details:

    python tools/plates.py chdnet
    python tools/plates.py details chdnet

The first line prints numbers that belong in `MOVES` in `src/components/Papers.jsx`.

## Run it on your computer

You need Node 20.19 or newer.

    npm install
    npm run dev        # work on it, with live reload
    npm run build      # make the finished site in dist/

`dist/index.html` also opens with a double click.

## Put it online

`.github/workflows/deploy.yml` builds the site and publishes it on GitHub Pages after every push to `main`. The repository has to be set to Settings, Pages, Source: GitHub Actions.

If this replaces an older version of the site:

1. Delete everything in the repository folder except the hidden `.git` folder. Otherwise the old pictures and the old CVs stay public.
2. Copy in everything from this folder, with the hidden `.github` folder and `.gitignore`. On a Mac, Cmd + Shift + . shows hidden files.
3. Commit and push to `main`.

## Where things are

| Folder | What is in it |
| --- | --- |
| `src/content.js` | all the text |
| `src/components` | the sections of the page |
| `src/figures` | what moves: the brain, the red cell, the drone, the certificate rail and the top bar |
| `src/lib` | small helpers: `dots.js` draws dots on a canvas, `ticker.js` is the one animation loop, `arrival.js` says when something comes on screen for the first time |
| `src/styles.css` | the look |
| `public/volumes` | the brain scan and the drone |
| `public/img/brain` | still pictures of the brain, shown until the scan has loaded |
| `scripts/prerender.mjs` | writes the finished text into `dist/index.html`, so search engines and slow phones get it at once |
| `public/img/cut` | the ink drawings in the list of papers |
| `public/img/detail` | the big drawings, and still pictures of the red cell and the drone, shown until they move |
| `tools` | Python scripts: `brain.py` made the brain, `drone.py` the drone, `plates.py` the ink drawings, `pictures.py` the rest |

The brain is the ICBM 152 template, an average of 152 people. The other specimens are modelled in `tools/plates.py` and are not anyone's scan. The drone is modelled in `tools/drone.py` after the one in `public/img/drone.webp`. The licences of the template, the typefaces and React are in `public/LICENSES.txt`. Please keep that file.
