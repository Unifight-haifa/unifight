# Redesign handoff: direction F, "Komanda" (Команда)

This folder is the design reference for moving unifight-haifa.com to a new visual
direction. The club owner reviewed six directions and approved this one. It was
designed on a separate design canvas; this folder is the copy that lives with the code.

- **What to do:** restyle the existing Astro site to match the reference pages, one page per PR.
- **What not to do:** change content, data, routes, languages or behaviour. This is a
  re-skin plus layout work, not a rewrite.
- **Source canvas:** private to the owner. Everything needed to build is in this folder.

## 1. What is in this folder

| Path | What it is |
|---|---|
| `HANDOFF.md` | This file: rules, tokens, components, page map |
| `pages/*.html` | 20 standalone reference pages, Russian, desktop width. Open them in a browser straight from a checkout |
| `images.md` | Which repository file each picture in the reference pages is |

The reference pages are plain HTML with inline styles and one `<style>` block in the
head. They load their pictures from the repository itself (`../../../src/assets/...`,
`../../../public/...`), so they only render correctly from inside a checkout. Fonts
come from Google Fonts.

To look at one: `npx serve .` from the repository root, then open
`/docs/redesign/pages/home.html`. Or take screenshots with Playwright at 1440 px wide.

They are **reference, not production code**. Do not copy the inline styles into the
site. Read them for layout, sizes, colours and motion, then build the same thing with
the site's own structure (`src/styles/*.css`, Astro components, `content/` data).

## 2. Rules that must hold

### From the owner (each one came from direct feedback)

1. **Nothing is lost.** Schedules, venues, coaches, news, tournaments, belts, techniques,
   gallery, video, legal pages, the lead form, the coach panel: all keep working with
   the same data.
2. **Never crop a photo.** Show the whole frame: set the box `aspect-ratio` to the
   file's own ratio. No `object-fit: cover` on a box of a different shape.
3. **No underlined text links.** Actions are buttons or pills. In running legal text,
   links use the yellow marker highlight (class `.mk` in `pages/privacy.html`).
4. **No "big number with a grey caption" stat rows** and no boxy coin or dot cards.
   Numbers live on coloured tilted tiles (`pages/achievements.html`) or inside a sentence.
5. **Do not put the lack of an own hall on display.** The owner asked to remove a line
   that said it. The news article of 2026-12-25 has a section about it; the reference
   `article.html` leaves that section out. Whether to change the published article is
   the owner's call, not a styling decision: ask before touching it.
6. **Green is not a brand colour.** It appears only as a judo belt colour.
7. **Tone:** young, confident, "you want to be part of this". Not corporate, not a
   kids' club flyer.

### From this repository (already enforced, keep them passing)

- `content/` and `src/content/news/` are the source of truth. The reference pages were
  generated from them. Do not hard-code text that already exists as data.
- Only entries with `confidence` of `confirmed` or `owner` are published
  (`src/lib/club-check.mjs`). The reference pages follow the same filter, which is why
  History shows 14 dates and the tournament archive shows two events.
- Photo rules in `content/site.json` → `photos.rules` (identifiable minors, other
  clubs' branding, never caption a photo with a coach's name, never name minors).
- "Nivheret" is the club's own squad: no national-team wording (`BANNED` list).
- Three languages (he, ru, en) with RTL for Hebrew. News is written by n8n in the
  format of `docs/news-format.md`; do not change that contract.
- The accessibility statement (`content/legal/accessibility.*.md`) makes promises:
  contrast 4.5:1 (3:1 for large text), visible keyboard focus, skip link, Esc closes
  overlays, 400 % zoom without horizontal scroll, reduced motion respected, a pause
  control for looping decoration. The new design must keep every one of them.
- Every change to `main` goes through a PR (`docs/updating-the-landing.md`).

## 3. Design tokens

Replace the values in `src/styles/tokens.css`; keep the variable names where they exist.

### Colour

| Role | Value | Now in tokens.css |
|---|---|---|
| Page background, ink | `#0a0a0c` | `--ink` |
| Card on dark | `#14141a` | `--ink-2` |
| Raised card on dark | `#1b1b23`, `#262631` | `--ink-3` |
| Light section, text on dark | `#f6f4ee` (bone) | `--paper` |
| Secondary text on dark | `#cfcdc7` | `--paper-2` |
| Muted text on dark | `#a9a9b4` | `--mute` |
| Accent 1, main action | `#ffe14a` (yellow) | replaces `--gold` |
| Accent 2 | `#2f55ff` (blue) | replaces `--red` |
| Hairline on dark | `rgba(255,255,255,.10)` to `.22` | `--line` |

Sections alternate between four full-width backgrounds: ink, bone, blue, yellow. Text
on yellow and on bone is ink; text on blue is white. Red and gold from the current
palette are gone. Belt colours stay as defined in `content/belts.json`.

### Type

| Role | Font | Use |
|---|---|---|
| Display | Unbounded 900, uppercase, `letter-spacing:-.02em` | h1, h2, big numbers, sticker words |
| Body, UI | Onest 400 to 800 | everything else |
| Handwritten note | Caveat 700 | one short aside per section at most, rotated 2 to 4 degrees |

Sizes: h1 `clamp(34px,4.6vw,66px)` on inner pages and up to `clamp(44px,9vw,128px)` on
the home page; h2 `clamp(30px,3.9vw,56px)`, line-height 1.02; body 17 to 19 px,
line-height 1.5; eyebrow sticker 13 px, weight 800, `letter-spacing:.1em`, uppercase.

**Open question, needs a decision before the Hebrew pass:** none of the three fonts
has Hebrew glyphs. The site now uses Secular One (display) and Rubik (body) for Hebrew.
Either keep those for `html[lang=he]` or pick heavier Hebrew faces (for example Rubik
900 for display). The handwritten notes also need a Hebrew stand-in or can be dropped
in Hebrew. Latin and Cyrillic are covered.

### Shape and depth

- Radius: 10 to 16 px for chips and buttons, 22 to 28 px for cards, 32 to 36 px for
  large panels. Nothing is square.
- Photos: 7 px bone border, radius 22 px, shadow `0 22px 44px rgba(0,0,0,.4)`, tilted
  1 to 3 degrees, straightening on hover.
- Hard offset shadow for emphasis: `10px 10px 0 #2f55ff` (lead form card), and
  `0 14px 0 -6px #2f55ff` under buttons on hover.
- Page gutter `clamp(20px,4.5vw,64px)`, content width 1312 px, section padding 84 to
  110 px top and bottom.

## 4. Components

Each is defined once in the reference page named here; the rest reuse it.

| Component | Where to read it | Notes |
|---|---|---|
| Glass header | every page | Sticky pill, blur, 64 px high. Logo, nav, language switch, yellow CTA |
| Scroll progress bar | every page | 4 px yellow bar at the top |
| Eyebrow sticker | every page | Small tilted label above each heading |
| Page hero | `news.html`, `camps.html`, `contact.html` | Sticker, h1, lead, handwritten note, optional tilted photo. Background varies per page |
| Home hero | `home.html` | Photo collage with parallax, spinning "№1" badge, outline word marquee |
| Stories row | `home.html` | Round thumbnails, link into gallery sections |
| Polaroid marquee | `home.html` | Camps strip, pauses on hover; needs a visible pause control |
| Results list with image swap | `home.html` | Hover or focus a row, the photo changes |
| Coach card | `home.html`, `coaches.html` | Photo, tag, name, role, bio |
| News card, featured news card | `home.html`, `news.html` | Featured one is yellow with a rank badge |
| Schedule finder | `home.html`, `venue.html` | Venue pills with counts, day blocks, time slots, coach pill, three actions |
| Venue list and schematic map | `venue.html`, `contact.html` | Numbered markers with a legend |
| Video card | `home.html`, `video.html` | 16:9 and 9:16 (Shorts), play button, duration |
| First-training steps | `home.html`, `parents.html` | Four dark cards on yellow |
| Timeline row | `history.html` | Year in display type, dot on a rail, optional photo |
| Stat tile | `achievements.html` | Coloured tilted tile, number plus a full phrase |
| Achievement card | `achievements.html` | Year chip, title, detail, optional photo. Olympic ones are large and yellow |
| Tournament row and facts | `tournaments.html`, `tournament.html` | Year, discipline chip, venue, participants sticker |
| Belt bar and ladder | `belts.html` | 13 steps, "federation" versus "club" marks |
| Technique card and group filter | `techniques.html` | Kanji, romaji, name, description, tags, play button |
| Masonry gallery | `gallery.html` | CSS columns, every photo at its own ratio |
| Lead form | `contact.html` | Same fields as today's form |
| Legal article with contents | `privacy.html`, `accessibility.html` | Bone background, sticky contents box, marker links |
| Closing CTA band and footer | every page | "Ты с нами?" band, then full sitemap |
| Buttons | every page | Primary yellow, dark on yellow, ghost with a hairline. 48 to 72 px high |

## 5. Motion

All of it is CSS; see the `<style>` block in any reference page.

- Headline lines slide up on load (`.ln`), other hero items fade and rise (`.rise`).
- Sections reveal on scroll with `animation-timeline: view()` (`.sr`), inside
  `@supports`, so browsers without it simply show the content.
- Scroll progress bar uses `animation-timeline: scroll(root)`.
- Hover: buttons lift and tilt 1.5 degrees, photos straighten and scale, cards lift.
- Content swaps (schedule venue, results photo, technique group) fade in over .55 s.
- Marquees loop; hero collage follows the pointer slightly.
- `prefers-reduced-motion: reduce` turns all animation and transitions off. Keep that,
  and keep the existing pause button for looping decoration.

## 6. Page map

| Reference page | Route | Astro source | Data |
|---|---|---|---|
| `home.html` | `/[lang]/` | `src/pages/[lang]/index.astro`, `src/styles/landing.css` | `content/site.json`, `content/site/*.json`, schedules, news |
| `news.html` | `/[lang]/news/` | `src/pages/[lang]/news/index.astro`, `NewsCards.astro` | `src/content/news/` |
| `article.html` | `/[lang]/news/[slug]/` | `src/pages/[lang]/news/[slug].astro`, `NewsHero`, `NewsResults`, `NewsStats`, `NewsGallery` | one news entry |
| `coaches.html` | `/[lang]/about/` | `src/pages/[lang]/about/index.astro` | `content/coaches/*.json`, `content/history.json` → `about` |
| `venue.html` | `/[lang]/venues/[venue]/` | `src/pages/[lang]/venues/[venue].astro`, `VenueMap.astro` | `content/schedule/*.json`, `content/venues.json`, `venues-geo.json` |
| `parents.html` | section of the home page today | `index.astro` | `content/site.json` → `kids`, `success_triangle` |
| `camps.html` | section of the home page today | `index.astro` | `content/site.json` → `camps` |
| `history.html` | `/[lang]/history/` | `src/pages/[lang]/history/index.astro` | `content/history.json` + `site.json` → `history` |
| `achievements.html` | `/[lang]/achievements/` | `src/pages/[lang]/achievements/index.astro` | `content/achievements.json` + `site.json` → `achievements` |
| `tournaments.html` | `/[lang]/tournaments/` | `src/pages/[lang]/tournaments/index.astro` | `content/tournaments/*.json`, `site.json` → `tournaments` |
| `tournament.html` | `/[lang]/tournaments/[slug]/` | `src/pages/[lang]/tournaments/[slug]/index.astro` | one tournament |
| `nivheret.html` | `/[lang]/nivheret/` | `src/pages/[lang]/nivheret/index.astro` | `content/nivheret.json`, `content/schedule/natanel-zhurovel.json` |
| `belts.html` | `/[lang]/belts/` | `src/pages/[lang]/belts/index.astro`, `Belt.astro` | `content/belts.json` |
| `techniques.html` | `/[lang]/techniques/` | `src/pages/[lang]/techniques/index.astro`, `techniques.css` | `content/techniques.json` |
| `gallery.html` | `/[lang]/gallery/` | `src/pages/[lang]/gallery/index.astro`, `Lightbox.astro`, `gallery.css` | `content/gallery.json` |
| `video.html` | `/[lang]/video/` | `src/pages/[lang]/video/index.astro`, `VideoLink`, `VideoModal`, `video.css` | `content/videos.json` |
| `contact.html` | `/[lang]/contact/`, `/[lang]/map/` | `src/pages/[lang]/contact/index.astro`, `map.astro` | `content/site/contact.json`, venues |
| `privacy.html`, `accessibility.html` | `/[lang]/[legal]/` | `src/pages/[lang]/[legal].astro` | `content/legal/*.md` |
| `404.html` | `/404` | `src/pages/404.astro` | `src/i18n/ui.ts` |

"Parents" and "Camps" are drawn as full pages. Today they are home-page sections. Making
them separate routes is optional; if you do, add them to the sitemap and navigation in
all three languages. Otherwise use the drawings as the section design.

## 7. What in the reference pages is not real

Check these against the data before building; do not ship them as they are.

- **Headlines and handwritten notes** were written by the designer in Russian, for
  example "Это не кружок. Это команда.", "Пока ты думаешь, они уже там", "Ты с нами?",
  "Свежее с татами", "Зал рядом с домом уже есть". They need Hebrew and English
  versions and the owner's approval, then a home in `content/site/*.json`.
- **Filter chips** on News, Achievements and Gallery, the **search field and tag
  filters** on Techniques, and the **lead form** are drawn but static. Wire them to the
  logic the site already has (techniques search and filters, schedule filters, the
  form of `docs/lead-form-setup.ru.md`).
- **Gallery** shows a selection per section with a "more" button; the site shows all
  photos. Keep showing all.
- **Venue map** is a schematic from the coordinates. The site loads OpenStreetMap on
  request; keep that.
- **Tournament page** explains in a dashed box which buttons appear for a future
  event. That box is a note to the reader, not a component.
- **North Championship 2025** ("1,000+") has `confidence: likely`. It is on the home
  page today; follow whatever the site already does with it.
- **Photo choices** are suggestions. Follow `photos.rules`; where a rule and the
  drawing disagree, the rule wins.
- Cookie consent, lightbox, video modal and language picker were not drawn. Restyle
  them with the tokens and button styles above; keep their behaviour.

## 8. Not designed yet

- **Phone and tablet layouts.** The reference pages use fluid sizes and wrapping flex
  rows, but they were only checked at 1440 px. Each page needs a mobile pass, with a
  menu for the header.
- **Hebrew (RTL) and English.** Only Russian was drawn. Check long words in the
  display font, mirrored layouts and the tilted elements in RTL.
- **Coach admin panel** (`/admin/`).
- Contrast of every colour pair has not been measured. Yellow on ink and ink on yellow
  are safe; check white on blue for small text and muted grey on the dark cards.

## 9. Suggested order

1. Tokens, fonts, buttons, header, footer and closing band in `tokens.css`,
   `global.css` and `Base.astro`. One PR; every page changes colour at once.
2. Home page, section by section.
3. News list and article (keep n8n output rendering correctly).
4. Schedule and venue pages.
5. About and coaches, history, achievements.
6. Tournaments, squad, belts, techniques.
7. Gallery, video, contact, legal, 404.
8. Mobile pass, then Hebrew and English pass, then the accessibility re-check that the
   statement describes (axe-core, Lighthouse, keyboard, 400 % zoom).

Run the existing test suite on every PR. If a reference page and the live data
disagree, the data is right and the page is an illustration.
