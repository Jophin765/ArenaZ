# 16 — Django Template Syntax

**Purpose:** everything that can appear between `<html>` tags in this project, explained.
**Companion chapter:** 07 teaches HTML itself. This chapter teaches the Django layer that sits inside it.

---

## 1. What a template is

A **template** is an HTML file with placeholders. Django fills the placeholders with data and returns plain HTML.

```
templates/tournaments/standings.html   +   {'tournament': t, 'standings': [...]}
                    ↓
                render()
                    ↓
   <table><tr><td>1</td><td>Team Alpha</td>…</table>
```

The browser never sees `{{ }}`. By the time the response leaves the server, every placeholder has become text.

Two syntax families:

| Syntax | Name | Used for |
|---|---|---|
| `{{ ... }}` | variable / expression | printing a value |
| `{% ... %}` | tag | logic: if, for, url, block, include, csrf |
| `{# ... #}` | comment | ignored output (ArenaZ does not use it) |

---

## 2. Printing a value: `{{ }}`

```django
{{ tournament.name }}
{{ match.score_a }}
{{ forloop.counter }}
```

Django looks up the name in the **context** (the dictionary from the view), then follows dots.

### 2.1 What a dot means

`{{ tournament.game.name }}` is not Python attribute access. Django tries, in order:

1. dictionary lookup: `tournament['game']`
2. attribute lookup: `tournament.game`
3. method call with no arguments: `tournament.game()` (not used in ArenaZ)
4. list index: `tournament[game]`

So `{{ team.player_count }}` works even though `player_count` is a property, and `{{ tournament.approved_count }}` runs a `COUNT` query.

### 2.2 What happens when a value is missing

Django prints **nothing**. No error, no traceback.

```django
{{ team.nickname }}     {# team has no nickname → empty string #}
```

This is convenient and dangerous: a typo in a variable name produces a blank space instead of an error message. When a page looks empty, check the context keys in the view first.

### 2.3 Auto-escaping

Django escapes HTML-sensitive characters in variables:

| Character | Becomes |
|---|---|
| `<` | `&lt;` |
| `>` | `&gt;` |
| `&` | `&amp;` |
| `"` | `&quot;` |
| `'` | `&#x27;` |

This prevents a user from injecting HTML through a team name. ArenaZ never uses `|safe`, so every user-supplied string is escaped. That is the correct default; Chapter 11 explains why.

### 2.4 `None` prints as `None`

`{{ match.score_a }}` with `score_a = None` prints `None`. That is why the bracket template tests first:

```django
{% if match.score_a is not None %}{{ match.score_a }}{% else %}&ndash;{% endif %}
```

`&ndash;` is the HTML entity for a dash (–).

---

## 3. Filters

A **filter** changes a value for display: `{{ value|filter }}`.

| Filter | Meaning | ArenaZ example |
|---|---|---|
| `default` | fallback when the value is falsy | `{{ message.tags|default:'info' }}` |
| `length` | number of items | `{{ games|length }}`, `{{ round.matches|length }}` |
| `pluralize` | adds "s" when the number is not 1 | `{{ game.tournament_total|pluralize }}` |
| `date` | format a date | `{{ tournament.created_at|date:"d M Y" }}` |
| `slice` | take a part | `{{ team.name|slice:":2" }}`, `{{ standings|slice:":3" }}` |
| `upper` / `lower` | change case | not used |
| `join` | glue a list | not used |
| `safe` | disable escaping | **never used** |
| `truncatewords` | shorten text | not used |

Filters chain left to right: `{{ value|default:'x'|upper }}`.

### 3.1 `pluralize` in detail

```django
<span><strong>{{ game.tournament_total }}</strong> Tournament{{ game.tournament_total|pluralize }}</span>
```

- 1 → `Tournament`
- 0 or 2+ → `Tournaments`

With an argument, `pluralize:"y,ies"` handles irregular words.

### 3.2 `default` in detail

```django
<p class="notice notice--{{ message.tags|default:'info' }}">{{ message }}</p>
```

Django messages carry tags such as `success` or `error`. If a message has no tag, `default` supplies `info`, so the CSS class is always valid.

---

## 4. Tags: `{% %}`

### 4.1 `{% if %}`

```django
{% if tournament.champion %}
  <span>Champion: {{ tournament.champion.name }}</span>
{% elif tournament.status == 'ongoing' %}
  <span>In progress</span>
{% else %}
  <span>Registration open</span>
{% endif %}
```

Operators allowed inside template `if`:

- comparisons `==`, `!=`, `<`, `>`, `<=`, `>=`
- `and`, `or`, `not`
- `in`, `not in`
- `is`, `is not` (identity, useful for `None`)
- filters on both sides

**Not allowed:** parentheses for grouping, function calls, arithmetic. `{% if (a or b) and c %}` is a `TemplateSyntaxError`. Restructure the logic in the view instead.

ArenaZ's real test for "is this a bye":

```django
{% if match.team_b %}{{ match.team_b.name }}{% elif match.status == 'bye' %}Bye{% else %}Awaiting winner{% endif %}
```

### 4.2 `{% for %}`

```django
{% for row in standings %}
  <tr><td>{{ row.rank }}</td><td>{{ row.team.name }}</td></tr>
{% empty %}
  <tr><td colspan="2">No standings yet</td></tr>
{% endfor %}
```

- `{% empty %}` runs when the list is empty. It is optional.
- Loop variables inside the block:

| Variable | Value |
|---|---|
| `forloop.counter` | 1, 2, 3 … |
| `forloop.counter0` | 0, 1, 2 … |
| `forloop.first` | `True` on the first item |
| `forloop.last` | `True` on the last item |
| `forloop.revcounter` | counts down to 1 |
| `forloop.parentloop` | the outer loop, when nested |

ArenaZ uses none of these; it prints `row.rank` instead, which the view computed.

### 4.3 Nested loops

`bracket.html` loops rounds, then matches inside each round:

```django
{% for round in rounds %}
  <div class="bracket__round">
    {% for match in round.matches %}
      <article class="match match--{{ match.status }}">…</article>
    {% endfor %}
  </div>
{% endfor %}
```

`round` is a plain dictionary built in the view, not a model. Templates do not care: a dict key and an attribute both work with a dot.

### 4.4 `{% url %}`

```django
<a href="{% url 'team_detail' team.pk %}">{{ team.name }}</a>
<form method="post" action="{% url 'logout' %}">
```

- The first argument is the **route name** from `urls.py`, in quotes.
- Extra arguments fill the route's captured parts, in order.
- Never hard-code `/teams/3/`; the name survives a URL change.

`{% url 'standings' tournament.pk %}` builds `/tournaments/3/standings/`.

If you pass the wrong number of arguments, Django raises `NoReverseMatch`.

### 4.5 `{% csrf_token %}`

```django
<form method="post" action="{% url 'logout' %}">{% csrf_token %}<button type="submit">Log out</button></form>
```

Prints a hidden input holding a token tied to the session. Without it, a POST returns **403 Forbidden**. Every POST form in ArenaZ has one. Chapter 11 explains the reason.

### 4.6 `{% extends %}` and `{% block %}`

`base.html` defines the slots:

```django
<title>{% block title %}ArenaZ | Esports Tournaments{% endblock %}</title>
<body class="{% block body_class %}{% endblock %}">
{% block content %}{% endblock %}
```

A child fills them:

```django
{% extends 'base.html' %}
{% block title %}Standings / {{ tournament.name }} | ArenaZ{% endblock %}
{% block content %}
  …page body…
{% endblock %}
```

Rules:

- `{% extends %}` must be the **first** tag in the file.
- Content outside blocks in a child template is ignored.
- A block may call `{{ block.super }}` to keep the parent's content.
- ArenaZ's `title` block is overridden by every page; `head` and `body_class` are rarely used.

### 4.7 `{% include %}`

```django
{% include 'partials/nav.html' %}
```

Inserts another template as if its text were typed there. Included templates see the same context. ArenaZ includes `nav.html`, `footer.html`, and `form_fields.html` inside form pages.

Difference from `extends`:

| Tag | Direction | Result |
|---|---|---|
| `extends` | child → parent | one page built from a shell |
| `include` | page → fragment | a reusable piece inside a page |

### 4.8 `{% load %}`

```django
{% load static %}
```

Loads a **template tag library**. `static` gives the `{% static %}` tag. `{% load %}` must appear after `{% extends %}` and before the tags that need it. `base.html` and `nav.html` each load it because each uses `{% static %}`.

### 4.9 `{% static %}`

```django
<link rel="stylesheet" href="{% static 'css/base.css' %}">
<img src="{% static game.art %}" alt="{{ game.name }} artwork">
```

Builds a URL for a file in `static/`, using `STATIC_URL`. In development with `DEBUG=True` this becomes `/static/css/base.css`.

`{% static game.art %}` shows that the argument can be a variable: `game.art` returns `'images/games/valorant.jpg'`.

### 4.10 `{% widthratio %}`

```django
<div class="meter"><span style="width: {% widthratio tournament.approved_count tournament.maximum_teams 100 %}%"></span></div>
```

Computes `approved_count / maximum_teams * 100` and prints an integer. 3 of 8 → `37`. This is the only arithmetic done in a template in ArenaZ.

### 4.11 `{% with %}` and `{% comment %}`

`{% with total=team.players.all %}` stores a value under a new name for a block. `{% comment %}…{% endcomment %}` hides a section. ArenaZ uses neither.

---

## 5. Template inheritance in ArenaZ, drawn

```mermaid
graph TD
    A["base.html<br/>html, head, css links, messages, main"] --> B["home.html"]
    A --> C["teams/*.html (8)"]
    A --> D["tournaments/*.html (8)"]
    A --> E["accounts/*.html (4)"]
    A --> N["partials/nav.html"]
    A --> F["partials/footer.html"]
    C --> P["partials/form_fields.html"]
    D --> P
    E --> P
```

`base.html` provides:

- `{% load static %}` and the six CSS links;
- the skip link and the `site` wrapper;
- the message block;
- `<main id="main">` with `{% block content %}`;
- nav and footer includes.

Every page therefore gets navigation, messages and styling for free.

---

## 6. The context: what a view hands to a template

A view's third argument to `render()` is the context dictionary.

```python
return render(request, 'tournaments/standings.html', {
    'tournament': tournament,
    'standings': compute_standings(tournament),
})
```

Template side: `{{ tournament.name }}`, `{% for row in standings %}`.

Automatic extra context, added by context processors:

| Name | Comes from | Contains |
|---|---|---|
| `request` | `django.template.context_processors.request` | the request object; `request.path` drives the active nav link |
| `user` | `django.contrib.auth.context_processors.auth` | the current user, or `AnonymousUser` |
| `messages` | `django.contrib.messages.context_processors.messages` | queued messages |
| `perms` | same auth processor | permission checks (not used) |

### 6.1 `user` in templates

```django
{% if user.is_authenticated %}
  <span class="nav__user">{{ user.username }}</span>
{% else %}
  <a href="{% url 'login' %}">Log in</a>
{% endif %}
```

`user` is always defined, so no `{% if user %}` guard is needed.

### 6.2 `request.path` in nav.html

```django
<a class="nav__link{% if request.path == '/' %} is-active{% endif %}" href="{% url 'home' %}">Home</a>
<a class="nav__link{% if '/games' in request.path %} is-active{% endif %}" href="{% url 'game_list' %}">Games</a>
```

The active link is decided by a substring test on the URL path. Simple, but it can mark two links active: `/teams/games/` contains both `/games` and `/teams/`, which is why the Teams link adds `and '/games' not in request.path`.

### 6.3 Messages

```django
{% if messages %}
  {% for message in messages %}
    <p class="notice notice--{{ message.tags|default:'info' }}" role="status">{{ message }}</p>
  {% endfor %}
{% endif %}
```

A message is created in a view with `messages.success(request, 'Team created.')` and shown once, on the next page.

---

## 7. Template syntax versus Python syntax

| Task | Python | Template |
|---|---|---|
| Print | `print(x)` | `{{ x }}` |
| If | `if x:` | `{% if x %}` |
| Else | `else:` | `{% else %}` |
| Loop | `for m in ms:` | `{% for m in ms %}` |
| Length | `len(ms)` | `{{ ms|length }}` |
| Function call | `f(x)` | not allowed; prepare it in the view |
| Arithmetic | `a + b` | not allowed (except `widthratio`) |
| Comment | `#` | `{# #}` or `{% comment %}` |
| String concat | `a + b` | not allowed; write both side by side |

The template language is deliberately limited. Logic belongs in views; templates only display.

---

## 8. Common template mistakes in this project

| Mistake | Result | Fix |
|---|---|---|
| Typo in a variable | blank output | compare with the view's context |
| `{% if score_a %}` with score 0 | dash instead of 0 | `{% if score_a is not None %}` |
| Missing `{% csrf_token %}` in a POST form | 403 Forbidden | add the tag |
| `{% url 'team_detail' %}` with no pk | `NoReverseMatch` | pass `team.pk` |
| `{% extends %}` not first | inherited layout ignored | move it to line 1 |
| `{{ team.players }}` | prints a QuerySet, not a count | `{{ team.player_count }}` |
| calling a method with brackets | `{{ team.is_full() }}` fails | `{{ team.is_full }}` |
| `{% load static %}` after use | `Invalid block tag: 'static'` | load it first |
| `{% if a and (b or c) %}` | `TemplateSyntaxError` | compute a flag in the view |

---

## 9. Real template, line by line

`templates/tournaments/standings.html`, the table section:

```django
{% for row in standings %}
<tr>
  <td data-label="Rank"><span class="data-table__rank">{{ row.rank }}</span></td>
  <td data-label="Team"><a class="data-table__team" href="{% url 'team_detail' row.team.pk %}">{{ row.team.name }}</a></td>
  <td data-label="Points"><strong>{{ row.points }}</strong></td>
  <td data-label="Played">{{ row.played }}</td>
  <td data-label="Wins">{{ row.wins }}</td>
  <td data-label="Losses">{{ row.losses }}</td>
  <td data-label="Placement">
    {% if row.placement == 'Champion' %}<span class="status status--completed">{{ row.placement }}</span>
    {% elif row.placement == 'Runner-up' %}<span class="status status--closed">{{ row.placement }}</span>
    {% else %}<span class="faint">{{ row.placement }}</span>{% endif %}
  </td>
</tr>
{% endfor %}
```

| Line | Explanation |
|---|---|
| `{% for row in standings %}` | `standings` is the list of dicts from `compute_standings` |
| `{{ row.rank }}` | the 1-based rank added at the end of the view |
| `{% url 'team_detail' row.team.pk %}` | a link built from the team's primary key |
| `{{ row.points }}` | sum of match scores (Chapter 06) |
| `{% if row.placement == 'Champion' %}` | string comparison; the view writes these exact words |
| `status--completed` / `status--closed` | CSS classes that colour the badge |
| `data-label` | used by `responsive.css` to show a label when the table becomes stacked cards on small screens |

Note what the template does **not** do: it does not compute points, rank, wins or placement. All of that is Python. This is the healthy split.

---

## 10. Revision summary

- `{{ }}` prints; `{% %}` controls.
- Dots follow dict keys and attributes, and silently give nothing when missing.
- Filters change display: `default`, `length`, `pluralize`, `date`, `slice`.
- `{% if %}` has no grouping parentheses.
- `{% for %}` offers `forloop` helpers and `{% empty %}`.
- `{% url %}` uses route names; `{% csrf_token %}` is required in every POST form.
- `{% extends %}` + `{% block %}` builds pages from `base.html`; `{% include %}` inserts fragments.
- Logic stays in the view; the template only presents.

---

## 11. Practice questions

1. What happens when a template prints a variable that does not exist?
2. Which filter shows "3 Tournaments" but "1 Tournament"?
3. Why does `{{ match.score_a }}` need a `is not None` test?
4. What does `{% url 'bracket' tournament.pk %}` produce?
5. Which tag must be the first line of a child template?
6. Where does the `user` variable come from?
7. What does `{% widthratio 3 8 100 %}` print?
8. Why is `{% load static %}` needed before `{% static 'css/base.css' %}`?
9. What is the difference between `extends` and `include`?
10. Why must every POST form contain `{% csrf_token %}`?

---

## 12. Answers

1. Nothing. Django prints an empty string; there is no error.
2. `{{ n|pluralize }}` after the number: `{{ game.tournament_total }} Tournament{{ game.tournament_total|pluralize }}`.
3. Because `None` and `0` are different: `None` means "no score yet", `0` is a real score. A plain `{% if %}` would show a dash for 0–0.
4. The path from the `bracket` route with that tournament's key, e.g. `/tournaments/1/bracket/`.
5. `{% extends 'base.html' %}`.
6. The `auth` context processor, which adds `user` (or `AnonymousUser`) to every render.
7. `37` (3 ÷ 8 × 100, rounded down to an integer).
8. `{% static %}` is a tag from the `static` library; `{% load %}` makes it available in that file.
9. `extends` builds one page from a parent shell; `include` inserts a fragment into a page.
10. To satisfy `CsrfViewMiddleware`; without the token the POST is rejected with 403.
