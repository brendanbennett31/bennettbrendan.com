# bennettbrendan.com

Portfolio site for Brendan Bennett, producer and writer. It's plain HTML, CSS and a little vanilla JS, hosted free on GitHub Pages. Nothing needs to be built or installed for the site to work. The HTML files in this repo *are* the site.

## Layout

```
content/projects.json   all the words, credits, links and image paths
tools/build.py          regenerates every page from projects.json
assets/css/site.css     the one stylesheet (cream/olive colours and Alice/Work Sans fonts are variables at the top)
assets/js/site.js       mobile menu + click-to-play videos
assets/js/contact.js    contact form (Formspree ID goes here)
assets/img/<slug>/      images for each project
index.html, producing/, about/, 404.html   generated pages (About includes the contact form)
writing-/, writing/, contact/, landing/, editing/   redirect pages (don't delete)
CNAME, .nojekyll, robots.txt, sitemap.xml
```

## Editing content

1. Edit `content/projects.json`. Projects are listed in the order they appear on the site.
2. Run `python3 tools/build.py`. This rewrites all the HTML pages and `sitemap.xml`. It only needs Python 3, no extra packages.
3. Preview locally with `python3 -m http.server 8000` and open http://localhost:8000.
4. Commit and push. GitHub Pages publishes the change within a minute or two.

Don't edit the generated HTML by hand, because the next build will overwrite it. Change the JSON (or the templates in `tools/build.py`) instead.

### Adding a project

Copy an existing entry in `"projects"` and change it. The build checks everything before writing any file. If something's wrong it names the project and field, and leaves the site untouched.

**Writing is switched off for now.** The site presents Brendan as a producer. `"writing"` in `projects.json` is an empty list, so there's no Writing page, nav link or home button. The old script entries (text only) are kept in `content/writing-archive.json`. To switch writing back on:
1. Copy entries into `"writing"`, each with an `"image"`.
2. Add a `"writing_banner"`.
3. Remove the `writing…` lines from `legacy_redirects`.
4. Rebuild.

The nav, home buttons and sitemap pick it up automatically. About and Contact are one page; the contact form is at `/about/#contact`.

| | Projects (`"projects"`) | Writing (`"writing"`) |
|---|---|---|
| **Required** | `slug`, `title`, `year`, `thumb`, `hero` | `slug`, `title`, `year`, `image` |
| **Optional** | `page_title`, `feature`, `tag`, `status`, `credits`, `notes`, `logline`, `videos`, `laurels`, `partners`, `links` | `page_title`, `subtitle`, `length`, `credits`, `accolades`, `logline`, `availability`, `links` |

Every image (`thumb`, `hero`, `image`, each laurel, `partners`) is `{"src": "/assets/img/...", "alt": "description"}`, and the file must exist. `year` can be a number or text. In a video, `provider` and `id` are required; `label` defaults to "Video" and `poster` defaults to the project's grid image. `start` (seconds) is optional.

- `slug` becomes the URL: `/producing/<slug>/`.
- `title` is shown on the grid (over the image when you hover, or as a caption on phones) and in the previous/next links. The optional `page_title` is shown on the project page if it should be different.
- `status` is the line shown on the project page (e.g. `"In Post Production."`). `tag` is kept for reference only; grid tiles no longer show it.
- `feature` marks a feature film: it gets a poster-shaped tile in the **Features** row (three across) at the top of the Producing page. Add `"position"` (e.g. `"36% 50%"`) to choose which part of the still shows, using this image (`{"src": ..., "alt": ...}`; make it with `--kind hero`). Projects without `feature` go in **Shorts & More** below.
- `credits` is a list of `["Role", "Names"]` pairs. `notes` holds extra lines (company, location, etc.).
- `videos`: `{"label": "Trailer", "provider": "youtube" | "vimeo", "id": "...", "start": 49, "poster": "/assets/img/..."}`.
- `laurels`: shown as-is on the cream background, so black or colour artwork on a transparent background both work. Add `"small": true` for a logo that should sit smaller (like the AGBO logo).
- `links`: `{"label": "Press", "url": "https://..."}`. A link whose label starts with "Watch" becomes the outlined button; the rest are plain underlined links.
- The home page is a full-screen splash only (photo, name, Producing / About buttons), like the original site. Change its photo with `home.hero`.
- Film grain covers the whole site: photos and the cream background, but never text. `assets/js/site.js` makes 16 fine noise frames (one speck per screen pixel) and repaints a random one on a fixed canvas every other screen refresh (30 fps on a 60 Hz screen), so the grain never slides. With reduced motion it shows one still frame. Without JavaScript, `assets/img/site/grain.png` stands in. To change the strength, edit the `opacity` on `.grain` near the end of `site.css`. Text blocks are lifted above the grain by the `:where(...)` rule just below it. If you add a new kind of text block, add its class there.
- Any image can take an optional `"position"` (e.g. `"50% 80%"`) to choose which part shows when it's cropped. The page banners (`producing_banner`, `about.banner`, and `writing_banner` if writing is switched back on) use this.
- `site.tagline` is the line under the name on the home page ("Producer - Writer").

Then add the images. This needs Pillow (`pip install pillow`):

```
python3 tools/build.py image ~/Desktop/still.png   assets/img/my-film/hero.jpg  --kind hero
python3 tools/build.py image ~/Desktop/grid.jpg    assets/img/my-film/thumb.jpg --kind thumb
python3 tools/build.py image ~/Desktop/laurels.png assets/img/my-film/laurels.png --kind png
python3 tools/build.py
```

`hero` makes 2000/1400/800px JPEGs, `thumb` makes 900/480px JPEGs and `png` makes a 1000px PNG that keeps its transparency. The pages pick the right size automatically.

## Contact form (Formspree)

Until a Formspree ID is set, the form opens the visitor's email app with the message already filled in, addressed to brendanbennett31@gmail.com.

To have messages sent straight to your inbox instead:

1. Sign up at https://formspree.io and create a form. Its endpoint looks like `https://formspree.io/f/abcdwxyz`.
2. In `assets/js/contact.js`, set `var FORMSPREE_ID = "abcdwxyz";`.
3. Commit and push. In Formspree's settings, add `www.bennettbrendan.com` as an allowed domain.

The form has a hidden honeypot field (`_gotcha`) to catch spam bots.

## GitHub Pages and domain setup (one time)

1. Push this repo to GitHub, e.g. `brendanbennett31/bennettbrendan.com`.
2. Go to repo **Settings → Pages**. Set **Source** to "Deploy from a branch", then pick the `main` branch and the `/ (root)` folder.
3. **Custom domain** should read `www.bennettbrendan.com` (the `CNAME` file sets this). Save.
4. At your domain registrar (after disconnecting the domain from Squarespace), set these DNS records:

   | Type  | Host | Value |
   |-------|------|-------|
   | A     | @    | 185.199.108.153 |
   | A     | @    | 185.199.109.153 |
   | A     | @    | 185.199.110.153 |
   | A     | @    | 185.199.111.153 |
   | AAAA  | @    | 2606:50c0:8000::153 |
   | AAAA  | @    | 2606:50c0:8001::153 |
   | AAAA  | @    | 2606:50c0:8002::153 |
   | AAAA  | @    | 2606:50c0:8003::153 |
   | CNAME | www  | brendanbennett31.github.io |

   Delete any old Squarespace A, AAAA or CNAME records for `@` and `www`.
5. Once DNS has propagated (from minutes up to 24 hours), the DNS check in Settings → Pages goes green. Then tick **Enforce HTTPS**.
6. Optional: verify the domain under your GitHub account's **Settings → Pages** so nobody else can claim it.

The bare `bennettbrendan.com` redirects to `www.bennettbrendan.com` automatically.

## Old URLs

The Squarespace URLs `/writing-/…`, `/landing` and `/editing/…`, plus `/writing/…` and `/contact/` from earlier versions of this site, are small redirect pages that send visitors to the new location. Each one points search engines at the new URL with `rel=canonical`. Their list is in `legacy_redirects` in `projects.json`.
