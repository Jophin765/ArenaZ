# ArenaZ - CSS and Design System Guide

Every value below is taken from the real CSS files.

---

## 1. The six stylesheets

`templates/base.html` loads them in this order:

```html
<link rel="stylesheet" href="{% static 'css/fonts.css' %}">
<link rel="stylesheet" href="{% static 'css/base.css' %}">
<link rel="stylesheet" href="{% static 'css/layout.css' %}">
<link rel="stylesheet" href="{% static 'css/components.css' %}">
<link rel="stylesheet" href="{% static 'css/pages.css' %}">
<link rel="stylesheet" href="{% static 'css/responsive.css' %}">
```

| File | Responsibility |
|---|---|
| `fonts.css` | declares the two font families |
| `base.css` | variables, resets, body, headings, links, inputs, notices, status tags |
| `layout.css` | header, nav, footer, page and section frames, stat grid |
| `components.css` | buttons, panels, cards, tables, bracket, podium, champion, scoreboard |
| `pages.css` | hero, game hero, event hero, auth panel, pagination |
| `responsive.css` | media queries for narrow screens |

Order matters. If two rules have the same weight, the later one wins. `responsive.css` is last so it can override desktop widths.

---

## 2. CSS variables: the palette

All colours live in `:root` in `base.css`:

```css
:root {
  --bg: #0a0806;
  --bg-deep: #050403;
  --bg-raise: #120e0a;
  --surface: #17120d;
  --surface-2: #1e1711;
  --surface-3: #271e15;
  --ink: #f7f0e3;
  --ink-soft: #d8cbb8;
  --muted: #b3a28b;
  --faint: #8d7d68;
  --line: rgba(255, 183, 60, 0.14);
  --line-strong: rgba(255, 183, 60, 0.34);
  --gold: #ffc400;
  --amber: #ff9f1a;
  --orange: #ff6b00;
  --red: #e0281c;
  --red-deep: #9e1a13;
  --green: #63d68a;
}
```

How to read it:

- **Backgrounds** go from `--bg` (page) to `--surface-3` (raised card).
- **Text** goes from `--ink` (brightest) to `--faint` (lowest contrast, for small notes).
- **Lines** are warm gold at low opacity, so borders look like thin metal, not grey boxes.
- **Brand colour** is a fire gradient: red → orange → gold.
- **`--green`** means success, and only success.

Other variables:

| Variable | Value | Used for |
|---|---|---|
| `--font-display` | `"Chakra Petch", "Bahnschrift", "Arial Narrow", sans-serif` | headings, buttons, labels |
| `--font-body` | `"Inter Tight", "Segoe UI", sans-serif` | paragraphs and body text |
| `--shadow` | `0 24px 60px rgba(0, 0, 0, 0.55)` | floating panels |
| `--radius` | `2px` | almost square corners |
| `--cut` | `polygon(14px 0, 100% 0, 100% calc(100% - 14px), calc(100% - 14px) 100%, 0 100%, 0 14px)` | the corner cut |
| `--cut-sm` | same with 8px | small cut |
| `--ease` | `cubic-bezier(0.22, 0.61, 0.36, 1)` | motion curve |

### The cut corner

Cards and buttons are cut, not rounded:

```css
clip-path: var(--cut);
```

`polygon()` defines a shape by points. The top-left and bottom-right corners are sliced off. That is a large part of the ArenaZ identity.

To change the cut size, edit the two `14px` values in `--cut`. Every card follows.

---

## 3. Typography

`fonts.css` declares:

- **Chakra Petch** in 500, 600, 700 and 700 italic.
- **Inter Tight** as a variable font from 400 to 700.

`font-display: swap` shows a fallback font first and swaps when the file arrives. The text is never invisible.

Base rules in `base.css`:

```css
body {
  font-family: var(--font-body);
  font-size: 1rem;
  line-height: 1.6;
}

h1, h2, h3, h4 {
  font-family: var(--font-display);
  font-weight: 700;
  line-height: 1.04;
  letter-spacing: -0.01em;
  text-transform: uppercase;
}
```

So: headings are condensed, uppercase and tight. Body text is normal case and roomy.

Heading sizes use `clamp()`:

```css
.page-head__title { font-size: clamp(2.4rem, 5vw, 4.2rem); }
.hero__title      { font-size: clamp(3.4rem, 8.6vw, 7.2rem); }
.section__title   { font-size: clamp(1.9rem, 3.4vw, 2.9rem); }
```

`clamp(minimum, preferred, maximum)` scales with the viewport but never goes below the minimum or above the maximum. It replaces most heading media queries.

Small labels use a shared pattern:

```css
letter-spacing: 0.12em;
text-transform: uppercase;
font-size: 0.7rem;
```

This is the "eyebrow" style: `.eyebrow`, `.stat__label`, `.field__label`, `.bracket__round-name`.

---

## 4. Layout system

### Container

```css
.container { width: min(100% - 3rem, 1220px); margin-inline: auto; }
.container--narrow { width: min(100% - 3rem, 760px); }
```

`min()` picks the smaller value: the screen minus margins, or 1220px. `margin-inline: auto` centres it.

### Page and section frames

- `.page` gives top and bottom padding.
- `.page--tight` gives less padding for dashboard-style pages.
- `.section` spaces homepage blocks.
- `.section--flush` removes the top space inside a page.

### Grids

| Selector | Columns | Used by |
|---|---|---|
| `.game-grid` | 4 | game cards |
| `.team-grid` | 2 | team cards |
| `.team-grid--wide` | 3 | team list page |
| `.tour-grid` | 3 | tournament cards |
| `.tour-grid--list` | 2 | tournament list page |
| `.trophy-grid` | 3 | champions |
| `.stat-grid` | 5 | dashboards |
| `.detail-grid` | `1fr 320px` | content plus side column |
| `.score-form` | 2 | two score fields |
| `.scoreboard` | `1fr auto 1fr` | team A, VS, team B |

Every grid uses `minmax(0, 1fr)` rather than `1fr`. This stops long team names from forcing the column wider than the screen.

### Flexbox

Flexbox handles one-line arrangements:

- header bar: logo, menu button, nav;
- button rows: `.btn-row`, `.form__actions`, `.page-head__aside`;
- team cards: badge, name, arrow;
- hero stats: three equal items.

`.nav__links` uses `margin-left: auto` to push itself to the right inside the flex bar.

### Sticky elements

```css
.site-header { position: sticky; top: 0; z-index: 100; }
.detail-side { position: sticky; top: 100px; }
```

The header stays on screen while scrolling. The side column follows the reader, then stops.

`z-index` values in use:

| Value | Element |
|---|---|
| 0 | background grid layer |
| 1 | `.site` and page content |
| 2 | hero image overlays |
| 3 | hero text |
| 100 | header |
| 101 | open mobile nav |
| 200 | skip link |

Higher numbers sit on top. The header must stay above content but below the skip link.

---

## 5. The background

`body` paints three layers:

```css
background-image:
  radial-gradient(ellipse 70% 45% at 8% -4%, rgba(255, 159, 26, 0.16), transparent 62%),
  radial-gradient(ellipse 55% 40% at 100% 4%, rgba(224, 40, 28, 0.14), transparent 66%),
  linear-gradient(180deg, #0c0907 0%, #0a0806 46%, #080605 100%);
```

A warm glow top-left, a red glow top-right, and a dark vertical fall.

`body::before` adds a faint technical grid with `background-size: 96px 96px` and a `mask-image` that fades it out lower down. It uses `pointer-events: none`, so it never blocks a click.

---

## 6. Components in detail

### Buttons

```css
.btn {
  padding: 0.8rem 1.35rem;
  border: 1px solid var(--line-strong);
  font-family: var(--font-display);
  font-size: 0.82rem;
  font-weight: 700;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  clip-path: var(--cut-sm);
  transition: transform 0.2s var(--ease), ...;
}
.btn:hover { transform: translateY(-2px); }
```

Variants:

- `.btn--primary` - fire gradient, dark text.
- `.btn--ghost` - transparent with a gold border.
- `.btn--danger` - red border and red text.
- `.btn--sm`, `.btn--lg`, `.btn--block` - size and width.

### Panels

`.panel` is the standard content box. The small gold bar on its left edge is a pseudo-element:

```css
.panel::before {
  content: "";
  position: absolute;
  left: -1px;
  top: 1.4rem;
  width: 2px;
  height: 34px;
  background: linear-gradient(180deg, var(--gold), transparent);
}
```

`::before` creates a decorative element with no HTML. `content: ""` is needed to make it appear.

### Status tags

```css
.status { ... text-transform: uppercase; white-space: nowrap; }
.status::before { content: ""; width: 5px; height: 5px; transform: rotate(45deg); }
.status--registration_open { color: var(--green); ... }
.status--ongoing { color: #ff8a3d; }
.status--completed { color: var(--gold); }
```

The template writes `status--{{ tournament.status }}`, so the CSS class comes straight from the database value. Add a new status and you must add a matching CSS class, or the tag falls back to the default gold look.

### Team badge

```css
.team-card__badge {
  display: grid;
  place-items: center;
  flex: 0 0 44px;
  width: 44px; height: 44px;
  clip-path: var(--cut-sm);
}
```

`place-items: center` centres the two letters both ways. `flex: 0 0 44px` stops the badge from shrinking.

### Bracket

```css
.bracket-scroll { overflow-x: auto; }
.bracket { display: flex; gap: 1.5rem; min-width: max-content; }
.bracket__round { display: flex; flex-direction: column; width: 250px; }
.bracket__matches { display: flex; flex-direction: column; justify-content: space-around; flex: 1; }
```

Rounds sit side by side. Each round column is 250px. `min-width: max-content` lets the bracket grow wider than the screen, and the parent scrolls.

`justify-content: space-around` spreads matches down the column, which roughly aligns each round with the next.

### Podium

```css
.podium { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); align-items: end; }
.podium__item--1 { border-color: rgba(255, 196, 0, 0.55); padding-top: 2.2rem; }
.podium__item--2 { border-color: rgba(230, 230, 230, 0.3); }
.podium__item--3 { border-color: rgba(255, 137, 80, 0.35); }
```

Gold, silver and bronze borders. `align-items: end` makes the three boxes bottom-aligned.

### Champion band

```css
.champion {
  display: grid;
  grid-template-columns: 180px minmax(0, 1fr) minmax(180px, 260px);
  clip-path: var(--cut);
}
.champion__trophy img { object-fit: contain; }
```

Trophy, name, roster. `object-fit: contain` shows the whole trophy with no cropping.

### Tables

```css
.data-table { width: 100%; border-collapse: collapse; }
.data-table th { color: var(--amber); text-transform: uppercase; letter-spacing: 0.12em; }
.data-table tbody tr:hover { background: rgba(255, 159, 26, 0.05); }
```

`border-collapse: collapse` stops double borders. The row hover is a 5% orange wash.

---

## 7. Images and object-fit

| Rule | Effect |
|---|---|
| `.game-card__media img { object-fit: cover; }` | fills the card, crops the edges |
| `.hero__image { object-fit: cover; object-position: 70% 40%; }` | keeps the action on the right of the hero |
| `.champion__trophy img { object-fit: contain; }` | shows the whole trophy |
| `.event-hero__bg img { opacity: 0.32; }` | art behind the event title |
| `filter: saturate(0.92) brightness(0.88)` | tones the game art to fit the dark page |

`object-fit` decides how an image fills its box. `cover` crops, `contain` fits without cropping.

---

## 8. Motion

Transitions are short and always use `--ease`:

```css
transition: transform 0.25s var(--ease), border-color 0.25s var(--ease);
```

Real effects:

- buttons lift 2px on hover;
- tournament and game cards lift 5 to 6px;
- team cards slide 4px to the right;
- game art zooms to 1.07 inside a fixed box;
- nav underline slides in with `transform: scaleX(0)` to `scaleX(1)`;
- hero content rises once with `@keyframes hero-rise`.

`hero-rise` runs once on page load with staggered delays (`0.06s`, `0.12s`, `0.18s`, `0.24s`, `0.3s`). It is a one-time entrance, not a loop.

Motion is reduced on request:

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.001ms !important;
    transition-duration: 0.001ms !important;
  }
}
```

This respects the operating-system setting. It is an accessibility feature.

---

## 9. Breakpoints

| Breakpoint | Main changes |
|---|---|
| `max-width: 1120px` | tournament and game grids go to 2 columns; champion band loses the third column |
| `max-width: 1024px` | container narrows; CTA stacks |
| `max-width: 960px` | mobile menu appears; nav becomes a dropdown; hero shortens |
| `max-width: 900px` | game hero stacks vertically (in `pages.css`) |
| `max-width: 760px` | all card grids go to one column; tables become stacked rows; podium stacks |
| `max-width: 520px` | logo shrinks; menu text hides; buttons go full width; scoreboard stacks |

### How the mobile menu works without JavaScript

```html
<input class="nav-check" type="checkbox" id="nav-toggle" aria-label="Open navigation menu">
<label class="nav-toggle" for="nav-toggle"> ... three bars ... </label>
<nav class="nav"> ... links ... </nav>
```

```css
.nav-check { position: absolute; width: 1px; height: 1px; opacity: 0; }
@media (max-width: 960px) {
  .nav-toggle { display: inline-flex; }
  .nav { display: none; ... }
  .nav-check:checked ~ .nav { display: flex; }
}
```

The label clicks the hidden checkbox. The `:checked` state shows the nav through the sibling selector `~`. The three bars also turn into an X:

```css
.nav-check:checked ~ .nav-toggle .nav-toggle__bar:nth-child(1) { transform: translateY(7px) rotate(45deg); }
.nav-check:checked ~ .nav-toggle .nav-toggle__bar:nth-child(2) { opacity: 0; }
.nav-check:checked ~ .nav-toggle .nav-toggle__bar:nth-child(3) { transform: translateY(-7px) rotate(-45deg); }
```

### How tables stack on phones

```css
@media (max-width: 760px) {
  .data-table thead { display: none; }
  .data-table td { display: flex; justify-content: space-between; text-align: right; }
  .data-table td::before {
    content: attr(data-label);
    ...
  }
}
```

Each cell prints its own label from `data-label`. That is why every `<td>` in ArenaZ has a `data-label`.

---

## 10. Hover, focus and accessibility styling

| Rule | Effect |
|---|---|
| `a:hover { color: #ffe066; }` | links brighten |
| `:focus-visible { outline: 2px solid var(--gold); outline-offset: 3px; }` | a clear keyboard ring |
| `.nav-check:focus-visible ~ .nav-toggle` | the menu button shows a ring |
| `.skip-link:focus { top: 1rem; }` | the skip link appears |
| `::selection { background: var(--orange); }` | selected text matches the theme |
| `.data-table__team:hover { color: var(--gold); }` | table links respond |

`focus-visible` shows the ring for keyboard users but not for mouse clicks. It is the modern way to keep focus states without annoying mouse users.

---

## 11. What is **not** in the CSS

To stay accurate:

- No CSS frameworks.
- No CSS `@supports` queries.
- No CSS `@container` queries.
- No CSS animations other than `hero-rise`.
- No dark/light theme switch. The site is dark only.
- No CSS `@layer`.
- No inline `<style>` blocks in templates.

---

## 12. How to change things safely

| Goal | File | What to edit |
|---|---|---|
| Change the gold colour | `base.css` | `--gold` in `:root` |
| Change the whole warm palette | `base.css` | the `--red`, `--orange`, `--amber`, `--gold` values |
| Change heading font | `fonts.css` and `base.css` | `@font-face` plus `--font-display` |
| Make cards less sharp | `base.css` | replace `--cut` with a `border-radius` and remove `clip-path` uses |
| Change the header height | `layout.css` | `.header-bar { min-height: ... }` |
| Change a button size | `components.css` | `.btn` padding, `.btn--sm` font-size |
| Change card hover lift | `components.css` | `.tour-card:hover`, `.game-card:hover` |
| Change the hero image | `templates/home.html` | the `src` of `.hero__image` |
| Change the hero overlay darkness | `pages.css` | `.hero__backdrop::before` gradient |
| Change small-screen columns | `responsive.css` | the matching `@media` block |
| Change the table look | `components.css` | `.data-table`, `.data-table th`, `.data-table td` |

Rules for safe edits:

1. Change one value at a time and reload.
2. If a rule does not apply, check the load order and the selector weight.
3. Do not add `!important` unless a media query truly needs it.
4. Test at 1920px, 1366px, 1024px and 390px wide.
5. Keep `prefers-reduced-motion` working if you add motion.

---

## Concept clinic: the box model

### 1. Topic name

The box model: content, padding, border, margin.

### 2. What it means

Every element is a rectangle with four layers. The browser uses them to decide size and spacing.

### 3. Why it exists

Without a single model for size, layouts would be unpredictable. The box model makes every gap and edge measurable.

### 4. Beginner explanation

A framed picture: the picture is the content, the mat is padding, the frame is the border, and the space to the next frame is the margin.

### 5. Syntax

```css
.card {
  padding: 1.25rem;
  border: 1px solid var(--line);
  margin: 0 0 1rem;
  box-sizing: border-box;
}
```

### 6. Each part

| Part | Space |
|---|---|
| content | the text or image |
| `padding` | inside the border |
| `border` | the visible edge |
| `margin` | outside, between elements |
| `box-sizing: border-box` | width includes padding and border |

`base.css` sets `box-sizing: border-box` on every element with the `*, *::before, *::after` rule. That single rule is why `width: 100%` never overflows in ArenaZ.

### 7. Small independent example

Additional example, not from ArenaZ:

```css
.box { width: 200px; padding: 20px; border: 5px solid #000; }
```

Without `border-box` the rendered width is 250px. With it, the width stays 200px and the content area shrinks.

### 8. The ArenaZ example

`.container` in `layout.css` centres the page content with a maximum width and side padding. `.panel` in `components.css` adds padding and a border for content blocks.

### 9. Line by line

1. `max-width` stops the line length growing on wide screens.
2. `margin: 0 auto` centres the container.
3. `padding` keeps text off the edge on small screens.

### 10. Expected behaviour

At 1920px the content is centred with wide empty margins. At 390px the padding is the only thing keeping text from touching the screen edge.

### 11. Where it is used in ArenaZ

`layout.css` (`.container`, `.section`, `.header-bar`), `components.css` (`.panel`, `.tour-card`, `.data-table`), `responsive.css` (padding reductions at 760px and 520px).

### 12. Common mistakes

| Mistake | Effect |
|---|---|
| mixing `rem` and `px` without a plan | uneven scaling |
| margin collapse between vertical siblings | unexpected gaps |
| width + padding + border added by hand | overflow |
| `height: 100%` on a parent without height | no effect |

### 13. Related concepts

Flexbox for one dimension, grid for two, `gap` instead of margins between items, `clamp()` for fluid type.

### 14. Revision points

- Four layers, inside to outside.
- `border-box` removes size surprises.
- `margin: 0 auto` centres a fixed-width block.
- `gap` is better than margins inside a grid.

### 15. Practice

1. Which layer is outside the border?
2. What does `box-sizing: border-box` change?
3. Why is `margin: 0 auto` not enough to centre an element without a width?

### 16. Answers

1. Margin.
2. Width and height include padding and border.
3. The auto margins need leftover space to share; a block element with no width fills its parent, so there is none.

---

## Concept clinic: flexbox and grid

### 1. Topic name

Layout with `display: flex` and `display: grid`.

### 2. What it means

Flexbox arranges items in one direction (a row or a column) and distributes space. Grid arranges items in rows and columns at once.

### 3. Why it exists

Before them, layouts used floats and tables, which were fragile. Flex and grid express intent directly.

### 4. Beginner explanation

Flexbox is a row of cards that stretch and wrap. Grid is a chessboard where each cell is defined by the board.

### 5. Syntax

```css
.game-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 1rem;
}
```

### 6. Each part

| Part | Meaning |
|---|---|
| `display: grid` | turns the element into a grid container |
| `grid-template-columns` | how many columns and how wide |
| `repeat(auto-fill, ...)` | as many columns as fit |
| `minmax(220px, 1fr)` | at least 220px, at most one share of the space |
| `gap` | space between cells |

Flexbox equivalents: `display: flex`, `flex-wrap: wrap`, `justify-content`, `align-items`, `gap`.

### 7. Small independent example

Additional example, not from ArenaZ:

```css
.row { display: flex; align-items: center; justify-content: space-between; gap: 1rem; }
```

### 8. The ArenaZ example

`layout.css` and `components.css` use both: `.header-bar` is a flex row with space between brand and nav; `.tour-grid`, `.game-grid`, `.team-grid` and `.trophy-grid` are grid containers that reflow by available width.

### 9. Line by line

1. `auto-fill` keeps empty tracks so the grid does not stretch two cards across a wide screen.
2. `minmax` sets the smallest usable card width, which is what makes the layout responsive without a media query.
3. `gap` replaces margins between cards, so no card has an extra edge gap.

### 10. Expected behaviour

Wide screen: four game cards per row. Tablet: two. Phone: one. None of that needs a media query, because the columns are width-driven.

### 11. Where it is used in ArenaZ

`layout.css` (`.container`, `.header-bar`, `.nav__links`, `.stat-grid`), `components.css` (`.tour-grid`, `.game-grid`, `.team-grid`, `.trophy-grid`, `.bracket`), `responsive.css` (overrides at 960px and 760px).

### 12. Common mistakes

| Mistake | Effect |
|---|---|
| `flex: 1` on every item | all items equal, ignoring content |
| fixed `grid-template-columns: 25% 25% 25% 25%` | never reflows |
| forgetting `min-width: 0` on a flex child | long text overflows |
| using grid for one dimension | more code than needed |

### 13. Related concepts

`align-items` (cross axis) vs `justify-content` (main axis), `flex-wrap`, `order`, `grid-area`, container queries.

### 14. Revision points

- Flex = one axis; grid = two.
- `minmax` plus `auto-fill` gives responsive columns with no media query.
- `gap` beats margins between items.
- `align-items` centres vertically in a row.

### 15. Practice

1. Which property makes cards wrap onto new rows?
2. What does `1fr` mean?
3. Why does `.header-bar` use `justify-content: space-between`?

### 16. Answers

1. `flex-wrap: wrap` for flex; `auto-fill` for grid.
2. One fraction of the remaining free space.
3. To push the brand left and the navigation right with a single rule.
