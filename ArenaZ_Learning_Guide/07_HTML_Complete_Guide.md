# ArenaZ - HTML and Template Guide

This file explains the real templates. Every example comes from the project.

---

## 1. The shape of an HTML document

`templates/base.html` is the only full document. It has:

```html
{% load static %}<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#0b0806">
  <meta name="description" content="ArenaZ is an esports tournament platform ...">
  <title>{% block title %}ArenaZ | Esports Tournaments{% endblock %}</title>
  ...
</head>
<body class="{% block body_class %}{% endblock %}">
  ...
</body>
</html>
```

Part by part:

| Part | Purpose |
|---|---|
| `{% load static %}` | makes the `{% static %}` tag available |
| `<!DOCTYPE html>` | tells the browser this is HTML5 |
| `<html lang="en">` | language for screen readers and search engines |
| `<meta charset="utf-8">` | supports every normal character |
| `<meta name="viewport" ...>` | makes the page fit a phone screen |
| `theme-color` | colours the browser bar on mobile |
| `description` | short page summary |
| `<title>` | the browser tab text, replaceable by child pages |
| `<link rel="icon">` | the tab icon, taken from the logo |
| six `<link rel="stylesheet">` | the CSS files in load order |

The `<title>` is a **block** with default text. A child template replaces it:

```html
{% block title %}Games | ArenaZ{% endblock %}
```

---

## 2. Template inheritance

Every page starts with:

```html
{% extends 'base.html' %}
```

`extends` must be the first tag. It means: use `base.html` as the frame, and let this file fill its blocks.

`base.html` defines one content block:

```html
<main id="main">
{% block content %}{% endblock %}
</main>
```

So a child page writes only its own middle:

```html
{% extends 'base.html' %}
{% block content %}
<div class="page">...</div>
{% endblock %}
```

Why it matters: the header, nav, messages and footer are written once. A change to the nav reaches every page.

There are four blocks in `base.html`:

| Block | Used for |
|---|---|
| `title` | tab title |
| `head` | extra `<head>` content (no page uses it now) |
| `body_class` | extra body class (no page uses it now) |
| `content` | the page body |

---

## 3. Includes

`{% include %}` copies another template into this page.

Three real uses:

```html
{% include 'partials/nav.html' %}
{% include 'partials/footer.html' %}
```

Both sit in `base.html`.

```html
{% include 'partials/form_fields.html' %}
```

This one sits in every form page: signup, login, team form, player form, tournament form, register, and (partly) the score page.

`form_fields.html` loops over the form object:

```html
{% for field in form %}
<div class="field{% if field.errors %} field--error{% endif %}">
  <label class="field__label" for="{{ field.id_for_label }}">
    {{ field.label }}{% if field.field.required %} <span class="field__req">required</span>{% endif %}
  </label>
  {{ field }}
  {% if field.help_text %}<p class="field__help">{{ field.help_text }}</p>{% endif %}
  {% for error in field.errors %}<p class="field__error">{{ error }}</p>{% endfor %}
</div>
{% endfor %}
```

This is why no page writes `<input>` tags by hand. Django's form object draws them with the right type, name and id.

---

## 4. Template variables

`{{ value }}` prints a value.

Real examples:

| Template | Variable | Comes from |
|---|---|---|
| `home.html` | `{{ open_total }}` | `home()` context |
| `home.html` | `{{ game.team_total }}` | `annotate` in `home()` |
| `tournament_detail.html` | `{{ tournament.get_status_display }}` | Django's choices helper |
| `bracket.html` | `{{ match.team_a.name }}` | the related Team row |
| `standings.html` | `{{ row.points }}` | `compute_standings()` |
| `champion_archive.html` | `{{ page_obj.number }}` | the Paginator |

Django uses a dot for attributes, dictionary keys and method calls. `{{ tournament.game.name }}` walks Tournament → Game → name.

A missing value prints as an empty string. It does not crash the page.

---

## 5. Template tags you will meet

| Tag | Real example | Job |
|---|---|---|
| `{% extends %}` | `{% extends 'base.html' %}` | inherit a parent |
| `{% block %}` | `{% block content %}` | fill or define an area |
| `{% include %}` | `{% include 'partials/nav.html' %}` | copy a template in |
| `{% load %}` | `{% load static %}` | load a tag library |
| `{% static %}` | `{% static 'css/base.css' %}` | build a static file URL |
| `{% url %}` | `{% url 'team_detail' team.pk %}` | build a page URL from its name |
| `{% csrf_token %}` | inside every POST form | add the security token |
| `{% if %}` / `{% elif %}` / `{% else %}` | status panels | choose markup |
| `{% for %}` | `{% for game in games %}` | repeat markup |
| `{% empty %}` | champion roster | markup when a loop is empty |
| `{% widthratio %}` | capacity bar | percentage width |
| `{% with %}` | not used | - |

### `{% url %}`

```html
<a href="{% url 'tournament_detail' tournament.pk %}">View event</a>
```

It looks up the route named `tournament_detail` and fills `<int:pk>`.

Two reasons to use it:

1. a path change in `urls.py` does not break the link;
2. Django raises an error at render time if the name is wrong, so mistakes surface early.

### `{% static %}`

```html
<img src="{% static 'images/branding/logo.png' %}" alt="ArenaZ">
<img src="{% static game.art %}" alt="{{ game.name }} artwork" loading="lazy">
```

The second line uses a **variable**. `game.art` is a property that returns a path like `images/games/valorant.jpg`.

### `{% widthratio %}`

```html
<span style="width: {% widthratio tournament.approved_count tournament.maximum_teams 100 %}%"></span>
```

It computes `approved_count / maximum_teams * 100` and prints a whole number. The CSS then uses that number as a width.

---

## 6. If statements

Real examples:

```html
{% if tournament.champion %}
  <span>Champion: {{ tournament.champion.name }}</span>
{% elif tournament.has_bracket %}
  <span>Bracket live</span>
{% else %}
  <span>View event</span>
{% endif %}
```

```html
<div class="status {% if team.player_total == team.game.team_size %}status--approved{% else %}status--pending{% endif %}">
```

```html
{% if tournament.status == 'completed' and tournament.champion %}
```

Facts to remember:

- `and`, `or`, `not` work.
- A method with no arguments can be used without brackets: `tournament.has_bracket`.
- Comparisions use `==`, `!=`, `>`, `<`.
- There is no `{% elif %}` limit; the code uses one level in most places.

---

## 7. For loops

```html
{% for game in games %}
<a class="game-card" href="{% url 'game_detail' game.pk %}">...</a>
{% endfor %}
```

Loop helpers used in ArenaZ:

| Helper | Where |
|---|---|
| `forloop.first` | `team_detail.html`, marks the first roster row as Captain |
| `forloop.counter` | not used |
| `{% empty %}` | champion roster in `tournament_detail.html` and `bracket.html` |

The `empty` form:

```html
{% for player in tournament.champion.players.all %}
  <span class="champion__player">{{ player.in_game_name }}</span>
{% empty %}
  <span class="champion__player">Roster not listed</span>
{% endfor %}
```

---

## 8. Filters

A filter changes a value for display. ArenaZ uses only five.

| Filter | Real example | Result |
|---|---|---|
| `date` | `{{ tournament.created_at|date:"d M Y" }}` | `12 Dec 2026` |
| `slice` | `{{ team.name|slice:":2" }}` | first two letters, for the badge |
| `pluralize` | `{{ games|length }}` with `Tournament{{ n|pluralize }}` | adds `s` when the number is not 1 |
| `default` | `{{ message.tags|default:'info' }}` | fallback text |
| `length` | `{{ teams|length }}` | number of items |

`{{ team.name|slice:":2" }}` is a Python-style slice written in template syntax. `{{ value|date:"d M Y H:i" }}` appears in `registrations.html`.

No custom template tags or filters exist. There is no `templatetags/` folder.

---

## 9. Forms and CSRF

Every form that writes data is a POST form:

```html
<form class="form" method="post" novalidate>
{% csrf_token %}
{% include 'partials/form_fields.html' %}
<div class="form__actions">
  <button class="btn btn--primary" type="submit">Create team</button>
</div>
</form>
```

Points to notice:

- `method="post"` - data goes in the body, not the URL.
- `{% csrf_token %}` - required, or Django rejects the POST with 403.
- `novalidate` - turns off the browser's own checks so Django's messages show in the page design.
- `type="submit"` - makes the button send the form.

Small action forms also exist, for buttons that change state:

```html
<form method="post" action="{% url 'close_registration' tournament.pk %}">
  {% csrf_token %}
  <button class="btn btn--ghost btn--sm btn--block" type="submit">Close registration</button>
</form>
```

A link cannot do this safely, because a link is a GET and anyone could trigger it from another site.

---

## 10. Tables

The standings table is the best example:

```html
<table class="data-table standings-table">
<thead>
<tr>
  <th scope="col">Rank</th>
  <th scope="col">Team</th>
  <th scope="col">Points</th>
  <th scope="col">Played</th>
  <th scope="col">Wins</th>
  <th scope="col">Losses</th>
  <th scope="col">Placement</th>
</tr>
</thead>
<tbody>
{% for row in standings %}
<tr>
  <td data-label="Rank"><span class="data-table__rank">{{ row.rank }}</span></td>
  <td data-label="Team"><a class="data-table__team" href="{% url 'team_detail' row.team.pk %}">{{ row.team.name }}</a></td>
  ...
</tr>
{% endfor %}
</tbody>
</table>
```

Three details with real purpose:

1. `scope="col"` tells a screen reader that the header belongs to a column.
2. `data-label="Rank"` is an HTML data attribute. On small screens, CSS prints it with `content: attr(data-label)` so each cell keeps its label after the table becomes a stack of blocks.
3. The table is wrapped in `<div class="table-wrap">`, which allows sideways scrolling instead of breaking the page.

---

## 11. Semantic HTML in ArenaZ

| Element | Used in | Why |
|---|---|---|
| `<header class="site-header">` | nav partial | page header |
| `<nav>` | nav, footer, pagination | a set of links |
| `<main id="main">` | `base.html` | the main content, target of the skip link |
| `<section>` | home, game detail, event hero | a themed block |
| `<article>` | trophy cards, bracket matches | a self-contained item |
| `<aside>` | dashboards, event page | side column |
| `<footer>` | footer partial | page footer |
| `<dl>`, `<dt>`, `<dd>` | facts panels | label and value pairs |
| `<ul>` / `<li>` | rosters, registrations, results | lists of items |
| `<h1>` to `<h3>` | every page | heading order |
| `<form>`, `<label>`, `<button>` | every form | data entry |

`<div>` and `<span>` still do the visual grouping. Semantic tags describe meaning; divs describe boxes. Both are used, each for its own job.

---

## 12. Images

```html
<img class="hero__image" src="{% static 'images/games/valorant.jpg' %}" alt="">
<img class="game-card__media" ... alt="{{ game.name }} artwork" loading="lazy">
<img src="{% static 'images/branding/trophy.jpg' %}" alt="Championship trophy" loading="lazy">
```

Three habits to copy:

- `alt` text describes the image, or is empty when the image is only decoration. The hero background is decoration, so `alt=""`.
- `loading="lazy"` delays off-screen images, which helps performance.
- `width` and `height` on the logo reserve space and stop layout jumps.

---

## 13. Accessibility attributes used

| Attribute | Example | Purpose |
|---|---|---|
| `aria-label` | `aria-label="Primary"` on `<nav>` | names a landmark |
| `aria-hidden="true"` | decorative arrows | hides noise from screen readers |
| `aria-labelledby` | `aria-labelledby="home-games"` | names a section by its heading |
| `aria-current="page"` | current archive page | marks the current item |
| `role="status"` | message paragraphs | announces a message politely |
| `role="region"` | bracket scroll box | marks a named area |
| `tabindex="0"` | bracket scroll box | makes it reachable by keyboard |
| `scope="col"` | table headers | links header to column |
| `rel="prev"` / `rel="next"` | pagination | describes the link relation |
| `for` on `<label>` | every form field | links label to input |

The skip link is the first element in the body:

```html
<a class="skip-link" href="#main">Skip to content</a>
```

It is off-screen until focused, then it jumps to `#main`.

---

## 14. Classes and IDs

ArenaZ follows a simple naming rule: **block** and **block__part**, then **block--variant**.

Examples:

- `.game-card`, `.game-card__media`, `.game-card__name`
- `.btn`, `.btn--primary`, `.btn--sm`
- `.match`, `.match__team`, `.match--ready`
- `.panel`, `.panel__head`, `.panel--form`

This style is close to BEM (Block Element Modifier). It keeps selectors flat and readable.

Very few IDs exist:

- `id="main"` - skip link target.
- `id="nav-toggle"` - the mobile menu checkbox.
- `id="hero-title"` and `id="home-games"` and similar - targets for `aria-labelledby`.

IDs are for behaviour and labels. Classes are for styling.

---

## 15. How the backend data reaches the HTML

Two examples, end to end.

### Standings

`tournaments/views.py`:

```python
return render(request, 'tournaments/standings.html', {
    'tournament': tournament,
    'standings': compute_standings(tournament),
})
```

`standings` is a list of dictionaries. Each dictionary has `rank`, `team`, `points`, `played`, `wins`, `losses`, `placement`.

`standings.html` loops over the list and prints the keys. The view never builds HTML.

### Bracket

`bracket()` builds `rounds`, a list of dictionaries:

```python
{'number': 1, 'matches': [match, match, ...], 'label': 'Quarterfinal'}
```

`bracket.html` does two nested loops:

```html
{% for round in rounds %}
  <div class="bracket__round">
    ...
    {% for match in round.matches %}
      <article class="match match--{{ match.status }}">...</article>
    {% endfor %}
  </div>
{% endfor %}
```

The CSS class carries the match status, so a `ready` match and a `bye` match look different without any JavaScript.

---

## Concept clinic: element, attribute, class

### 1. Topic name

HTML elements and their attributes.

### 2. What it means

An **element** is a piece of structure: an opening tag, content, a closing tag. An **attribute** is a name="value" pair inside the opening tag that configures the element.

### 3. Why it exists

Browsers need a standard way to know what a piece of text *is* — a heading, a link, a table cell — and how it behaves.

### 4. Beginner explanation

A tag is a label that says "this is a paragraph". Attributes are the extra instructions on the label: where the link goes, which image to load, which CSS classes to apply, and what a screen reader should say.

### 5. Syntax

```html
<a class="btn btn--primary" href="/tournaments/" aria-label="All tournaments">Browse</a>
```

### 6. Each part

| Part | Meaning |
|---|---|
| `<a` | the element type, an anchor (link) |
| `class="btn btn--primary"` | two CSS classes, space-separated |
| `href="/tournaments/"` | where the link goes |
| `aria-label="..."` | accessible name for screen readers |
| `>Browse</a>` | the content and the closing tag |

### 7. Small independent example

Additional example, not from ArenaZ:

```html
<button type="submit" class="btn" disabled>Save</button>
```

`type` decides the button's job inside a form, `class` styles it, `disabled` blocks clicks.

### 8. The ArenaZ example

`templates/tournaments/bracket.html`:

```html
<article class="match match--{{ match.status }}">
```

### 9. Line by line

1. `<article>` — a self-contained piece of content.
2. `class="match` — the base class with all shared styles.
3. `match--{{ match.status }}` — a **modifier** built from the data: `match--ready`, `match--bye`, `match--completed`.
4. The CSS defines `.match--ready` and friends, so appearance follows the database value.

### 10. Expected behaviour

A ready match shows an "Enter result" link for the organizer; a bye match shows "Bye" and no score. No JavaScript is involved: the class changes, the CSS does the rest.

### 11. Where it is used in ArenaZ

| Pattern | Example | Files |
|---|---|---|
| status modifier | `status--{{ tournament.status }}` | home, tournament list, detail |
| match modifier | `match--{{ match.status }}` | bracket |
| rank modifier | `podium__item--{{ row.rank }}` | standings |
| empty state | `match__team--empty` | bracket |

### 12. Common mistakes

| Mistake | Effect |
|---|---|
| reusing `id` on a page | invalid HTML, CSS/JS confusion |
| forgetting the closing tag | browser guesses, layout breaks |
| `class="match match--ready"` inside `{{ }}` | the class name is not built |
| quoting a number | harmless, but inconsistent |
| putting a `<div>` inside `<p>` | invalid nesting, browsers reparent it |

### 13. Related concepts

Block vs inline elements, semantic elements (`header`, `nav`, `main`, `article`, `section`), and the accessibility attributes `role`, `aria-label`, `scope`.

### 14. Revision points

- Element = tag + content + closing tag.
- Attribute = name="value" inside the opening tag.
- `class` is for styling and hooks; `id` must be unique.
- ArenaZ builds modifier classes from database values.

### 15. Practice

1. Write a link to `/teams/5/` with the classes `btn btn--ghost btn--sm`.
2. What class does a completed match get in the bracket?
3. Why is `aria-label` used on the mobile menu checkbox?

### 16. Answers

1. `<a class="btn btn--ghost btn--sm" href="/teams/5/">Team</a>` — in a template, prefer `{% url 'team_detail' team.pk %}`.
2. `match--completed`, from `match--{{ match.status }}`.
3. The checkbox has no visible text, so the label gives assistive technology a name for it.

---

## Concept clinic: a form in HTML

### 1. Topic name

The `<form>` element.

### 2. What it means

A form is a container for inputs plus a destination. When submitted, the browser collects every named input and sends it to a URL with GET or POST.

### 3. Why it exists

A web page needs a standard way to send data back to the server: a score, a team name, a login. The form is that standard.

### 4. Beginner explanation

A form is a paper form on a clipboard. Each input is a box you fill. The submit button is handing the clipboard to a clerk at a named desk.

### 5. Syntax

```html
<form method="post" action="url">
  <label for="x">Label</label>
  <input id="x" name="x" type="text">
  <button type="submit">Send</button>
</form>
```

### 6. Each part

| Part | Meaning |
|---|---|
| `method` | `get` (data in the URL) or `post` (data in the body) |
| `action` | the URL that receives the data |
| `label` + `for` | text linked to `input`'s `id` |
| `input name` | the key the server receives |
| `type` | `text`, `number`, `email`, `password`, `hidden`, `checkbox` |
| `required` | the browser refuses to submit empty |
| `button type="submit"` | sends the form |

ArenaZ's Django forms generate all of this, so the template writes `{{ field }}` instead of hand-written inputs.

### 7. Small independent example

Additional example:

```html
<form method="post" action="/login/">
  <input type="hidden" name="csrfmiddlewaretoken" value="...">
  <label for="user">Username</label>
  <input id="user" name="username" required>
  <button type="submit">Log in</button>
</form>
```

### 8. The ArenaZ example

```django
<form method="post" action="{% url 'logout' %}">{% csrf_token %}<button class="btn btn--ghost btn--sm" type="submit">Log out</button></form>
```

### 9. Line by line

1. `method="post"` — sends a body, not a URL query.
2. `action` — where to send it; the named route, never a hard-coded path.
3. `{% csrf_token %}` — a hidden field with the anti-forgery token.
4. `type="submit"` — this button sends the form.

### 10. Expected behaviour

Without the token, Django answers 403. With it, `logout_view` runs, clears the session and redirects home.

### 11. Where it is used in ArenaZ

Every write action is a POST form: signup, login, logout, team and player forms, tournament forms, registration, approve/reject, generate bracket, enter result.

### 12. Common mistakes

| Mistake | Effect |
|---|---|
| `method="get"` on a write form | data appears in the URL and the view ignores it |
| no `csrf_token` | 403 |
| no `name` on an input | the value never reaches the server |
| two submit buttons without values | both send the same data |

### 13–14. Revision points

Forms need `method`, `action`, named inputs, a token, and a submit button. Labels are linked to inputs by `for`/`id`.

### 15. Practice

1. Which attribute decides where a form is sent?
2. What does an input without `name` do?
3. Why is a label's `for` important?

### 16. Answers

1. `action`.
2. It is not submitted.
3. It links the label to the input, so clicking the text focuses the field and screen readers announce it.
