# Team log: bennettbrendan.com

**Project:** Rebuild bennettbrendan.com (Squarespace) as a free GitHub Pages site with the same domain, plus a design refresh.

## Approved plan
- Plain HTML/CSS/JS, no build step needed to serve. `tools/build.py` regenerates pages from `content/projects.json`.
- Pages: Home, Producing (14 projects), Writing (3), About, Contact (new, Formspree with mailto fallback), 404.
- Old URLs are preserved: `/producing/*` is unchanged; `/writing-/*`, `/landing` and `/editing/*` redirect.
- The Editing section (Squarespace placeholder text) is dropped and redirects to /producing/.

## Status
- Milestones 1–5 (scrape, layout, home/grid, project pages, about/contact) are built, tested, and pushed to branch `claude/gallant-carson-1d3fi5`.
- Restyle to the original look is done (session 2).
- Milestone 6 (go live) is on hold until Brendan finishes reviewing; then it waits on him to: enable Pages, DNS, Formspree ID. Steps are in README.md.

## Session 2 (2026-11-29): restyle to match the original
- Brendan asked for a look closer to the original: cream #F4F3E8, olive #4C5938, Alice + Work Sans.
- Restyled to match:
  - full-screen splash on Home
  - transparent header on inner pages (nav left, logo center, socials right)
  - 2-column hover grid
  - two-column project pages
  - "— Brendan Bennett —" footer
- Kept from the rebuild: Contact page, click-to-load trailers, redirects, accessibility fixes, and the sections below the splash (Now / Selected work / Press / Get in touch).
- Mobile grid tiles show a small caption, because there's no hover on phones.
- Tested: build up to date, 0 broken links, no overflow at 320–1440, redirects OK, Lighthouse mobile 100s.
- Still NOT merged or live. Brendan wants to keep iterating before merging and cancelling Squarespace.

## Session 3 (2026-11-30)
- Home page now shows all producing work and all writing (replaces "Now" and "Selected work"), per Brendan.
- Years: AWS keynote 2021, a reason to 2023, Nothing But Empty Road 2022.
- Added The Rooster Prince (2026):
  - Brendan is Co-Producer; writer/director Josh Penn Soskin; starring Shia LaBeouf, Jackson White, Melissa Leo.
  - Info and still come from Variety (July 2026); Brendan confirmed the still is OK to use.
- Rooster Prince credits:
  - Producers (in this order): Lije Sarki, Cameron Fuller, Graham Patrick Martin, Evan Silverberg.
  - Production companies: 1993, Entertainment 360, Buckwild, Tricky Knot.
  - Press link labelled "Variety".
- Bio updated and approved by Brendan:
  - adds the Rooster Prince co-producer credit
  - "in post-production" line removed
  - two grammar fixes
- Preview: https://claude.ai/artifact/Vm2RNttmudmcGRkt4vmhFi (private).
- Still not merged or live.

## Session 4 (2026-11-30)
- Home is now the full-screen splash only (no sections, no footer). The header stays for About/Contact.
- Film grain over the whole site: a fixed noise layer at opacity .16, which flickers unless reduced motion is on.
- Grid tiles no longer show "In Post" / "Coming Soon".
- Producing page:
  - **Features** on top: The Rooster Prince, Dog Years and Nadhi, as wide 2:1 tiles.
  - **Shorts & More** below in the 2-column grid.
- Lighthouse mobile: home 100/100/100/100; producing 96/100/100/100.

## Session 5 (2026-11-30)
- Brendan said the grain looked like a pattern sliding around. Rebuilt it:
  - JS draws 12 independent soft two-octave noise frames during idle time.
  - Frames swap at 24 fps with random offsets, using an overlay blend at opacity .3.
  - Reduced motion shows a static frame; no-JS shows a static PNG.
- Lighthouse mobile: home and Kodama 100/100/100/100, TBT 0 ms.
- Search description now: "Brendan Bennett is a producer and writer. Recent work includes the features Dog Years, Nadhi and The Rooster Prince."

## Session 6 (2026-11-30)
- Brendan asked for subtler grain that matches the live Squarespace home: fine and sharp.
- The live site uses Squarespace's filmGrain effect (speed 100, intensity 56, shadow 15).
- Grain is now unblurred single-device-pixel noise at opacity .24. Squarespace's measures about .3 on the same sky patch, so ours is about 25% lighter.
- Lighthouse: home and Kodama 100s, TBT 0 ms.

## Session 7 (2026-11-30)
- The grain looked jittery: 24 fps on a 60 Hz screen made frames alternate between 2 and 3 refreshes, and swapping images could stall on decoding.
  - Now one canvas repaints a random pattern at a random offset on every refresh, capped at 60 fps. Measured 16.4–16.8 ms between frames.
- Grain is now on the cream background too, with text kept above it:
  - Stacking order: cream and photos, then grain, then lifted text blocks.
  - Blend changed to hard-light at .15 so the grain reads equally on cream and on photos.
- Features are three across in poster (3:4) tiles; Dog Years is positioned 36% 50%. They stack on phones.
- Lighthouse: home 100s, producing 98/100/100/100, TBT 0 ms.

## Session 8 (2026-12-02)
- Grain flickered at 60 fps on cream, so it now repaints every other refresh (steady 33 ms).
- Decision (Brendan): present as **producer only** for now; writing returns once there are more credits.
  - The Writing page, nav item and AI-looking writing images are removed.
  - Script text is archived in `content/writing-archive.json`.
  - Tagline "Producer". Bio says "producer" (two words changed).
  - `/writing/*` and `/writing-/*` redirect to /about/.
- About and Contact are merged: bio, headshot and press, then the contact form at `/about/#contact`. `/contact/` redirects there.
- Nav: Home, Producing, About. Splash buttons: Producing, About.

## Session 9 (2026-12-02)
- From Brendan's phone video, the flicker was hard-light grain sparkling in dark areas.
  - Grain is now two layers: overlay .2 over the photos, and a "paper" layer with hard-light .15 under the photos, so it only shows on cream.
  - Dark-area frame-to-frame change went from 8.0 to 1.3.
- Contact: form, contact.js and Formspree removed. About now has Contact (email and socials) beside Press, with `#contact` on that block.
- "Producing" is renamed **Work** in the nav, page title and splash; the URL stays /producing/.
- The splash pill buttons are replaced with title-card links: WORK | ABOUT in spaced small caps, with a hairline that stretches on hover.
- Bio changes: Brendan approved them, and they were applied in session 10.

## Session 10 (2026-12-02)
- Bio approved and applied:
  - "premiered at SXSW in 2023 and was acquired by the Russo brothers' AGBO"
  - "He has also produced short-form work with Amazon Studios, …"
- Brendan confirmed the flicker is gone.
- The landing has no header or nav. It now shows the logo, then name and "Producer", then the links, then the social icons below.
- The splash uses its own crop of the Dog Years still (assets/img/site/splash.jpg):
  - Cropped from the 2238px original, 7% punch-in, centred on the pair (who sat at 52%).
  - Now 50% on every screen shape. The Dog Years project page keeps the original crop.
- Button mock-ups sent: A framed boxes, B Alice serif words, C viewfinder corners. Waiting on Brendan's pick; the title-card links stay until then.

## Session 11 (2026-12-04)
- Brendan picked button option B: "Work · About" in Alice.
- Animation: each word always has a full-width underline at 50% opacity. On hover or focus it goes to 100% and lifts 3px; the line is never partial, per Brendan.

## Test results
- Tessa: 0 Blockers, 0 Majors. All 8 Minors fixed and re-tested.
- Lighthouse mobile: 99–100 on Performance, Accessibility and SEO; 96 on Best Practices, only because the sandbox blocked the font certificate.

## Decisions made by Brendan
- Content: scrape the live site.
- Repo: new repo `brendanbennett31/bennettbrendan.com`.
- Revamp: same structure, better design.
- Features: contact form + trailer embeds.
- Stack: plain HTML.

## Open content questions for Brendan
- Nothing But Empty Road: listed as 2022 but marked "Coming Soon". Which is right?
- a reason to: listed as 2026, but its laurels are dated 2023.
- AWS keynote: SIGGRAPH 2021, but listed as (2022).
- Cutioner.exe: sits under Producing, but Brendan is Writer/Director on it.
- TLOU card: uses an HBO promo still (rights risk).
- Swap in local originals from Documents/BBP-Website where the scraped image is low-res. Milk Teeth and Cutioner stills are small files.

## Next
1. Enable GitHub Pages and set the custom domain.
2. DNS cutover.
3. Formspree ID.
4. Only then cancel the Squarespace plan, and keep the domain registration.
