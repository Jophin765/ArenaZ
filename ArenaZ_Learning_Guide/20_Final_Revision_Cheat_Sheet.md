# 20 — Final Revision Cheat Sheet

**Purpose:** one page per topic. Use it the day before a viva, not instead of studying.
Every fact here is explained in full in the chapter named at the end of each card.

---

## Card 1 — Project at a glance

| Item | Value |
|---|---|
| Project folder | `config/` |
| Apps | `accounts`, `teams`, `tournaments` |
| Stack | Python 3.12.10, Django 5.2.20, HTML, CSS, SQLite |
| Templates | 25, in `templates/` |
| Stylesheets | 6, in `static/css/` |
| Models | 7 |
| View functions | 32 |
| Tests | 99, all passing |
| Database rows | 14 users, 13 teams, 65 players, 10 games, 1 tournament, 8 registrations, 7 matches |
| Roles | captain, organizer (plus superuser, who acts as organizer) |
| Bracket | single elimination, byes supported |
| JavaScript | none |

→ Chapter 00

---

## Card 2 — The request path

```
Browser request
 → config/urls.py
 → app/urls.py
 → views.py (view function)
 → models.py (ORM)
 → db.sqlite3 (SQL)
 → template (.html)
 → HTTP response
```

One line each:

| Layer | Job | File |
|---|---|---|
| URL | match path → view | `*/urls.py` |
| View | decide, read, write, choose template | `*/views.py` |
| Model | describe and query data | `*/models.py` |
| Form | build inputs, validate | `*/forms.py` |
| Template | present | `templates/` |
| CSS | style | `static/css/` |

→ Chapters 03, 09

---

## Card 3 — The seven models

| Model | Table | Important fields | Rules |
|---|---|---|---|
| `Profile` | `accounts_profile` | `user` (1-1), `role` | default `captain`; created by signal |
| `Game` | `teams_game` | `name` (unique), `team_size` | ordered by name |
| `Team` | `teams_team` | `name`, `game`, `captain`, `created_at` | unique name per game |
| `Player` | `teams_player` | `team`, `in_game_name` | unique name per team |
| `Tournament` | `tournaments_tournament` | `name`, `game`, `organizer`, `maximum_teams`, `status`, `champion` | ordered newest first |
| `Registration` | `tournaments_registration` | `tournament`, `team`, `status`, `registered_at` | unique team per tournament |
| `Match` | `tournaments_match` | `round_number`, `match_number`, `team_a`, `team_b`, `winner`, `score_a`, `score_b`, `status`, `tiebreak_note` | unique position per tournament |

→ Chapter 04

---

## Card 4 — Status values

`Tournament.status`: `draft`, `registration_open`, `registration_closed`, `ongoing`, `completed`.

Allowed moves in the views:

```
draft ──open──► registration_open ──close──► registration_closed ──generate──► ongoing ──final result──► completed
  ▲                    │
  └──── open ──────────┘   (registration_closed can reopen)
```

`Registration.status`: `pending` (default), `approved`, `rejected`.

`Match.status`: `pending` (default), `ready`, `bye`, `completed`.

→ Chapters 05, 06

---

## Card 5 — URLs, all 32

| Path | Name | View |
|---|---|---|
| `/` | `home` | `accounts.views.home` |
| `/signup/` | `signup` | `signup_view` |
| `/login/` | `login` | `login_view` |
| `/logout/` | `logout` | `logout_view` |
| `/dashboard/` | `dashboard` | `dashboard` |
| `/dashboard/organizer/` | `organizer_dashboard` | `organizer_dashboard` |
| `/dashboard/captain/` | `captain_dashboard` | `captain_dashboard` |
| `/teams/` | `team_list` | `teams.views.team_list` |
| `/teams/games/` | `game_list` | `game_list` |
| `/teams/games/<pk>/` | `game_detail` | `game_detail` |
| `/teams/create/` | `team_create` | `team_create` |
| `/teams/<pk>/` | `team_detail` | `team_detail` |
| `/teams/<pk>/edit/` | `team_edit` | `team_edit` |
| `/teams/<pk>/delete/` | `team_delete` | `team_delete` |
| `/teams/<pk>/players/add/` | `player_add` | `player_add` |
| `/teams/players/<pk>/edit/` | `player_edit` | `player_edit` |
| `/teams/players/<pk>/delete/` | `player_delete` | `player_delete` |
| `/tournaments/` | `tournament_list` | `tournaments.views.tournament_list` |
| `/tournaments/create/` | `tournament_create` | `tournament_create` |
| `/tournaments/champions/` | `champion_archive` | `champion_archive` |
| `/tournaments/<pk>/` | `tournament_detail` | `tournament_detail` |
| `/tournaments/<pk>/edit/` | `tournament_edit` | `tournament_edit` |
| `/tournaments/<pk>/open/` | `open_registration` | `open_registration` |
| `/tournaments/<pk>/close/` | `close_registration` | `close_registration` |
| `/tournaments/<pk>/register/` | `register_team` | `register_team` |
| `/tournaments/<pk>/registrations/` | `registration_list` | `registration_list` |
| `/tournaments/<pk>/bracket/` | `bracket` | `bracket` |
| `/tournaments/<pk>/bracket/generate/` | `generate_bracket` | `generate_tournament_bracket` |
| `/tournaments/<pk>/standings/` | `standings` | `standings` |
| `/tournaments/registrations/<pk>/approve/` | `approve_registration` | `approve_registration` |
| `/tournaments/registrations/<pk>/reject/` | `reject_registration` | `reject_registration` |
| `/tournaments/matches/<pk>/result/` | `enter_result` | `enter_result` |
| `/admin/` | — | Django admin |

→ Chapter 01, section 6

---

## Card 6 — Access rules

| Rule | Where | Failure |
|---|---|---|
| must be logged in | `@login_required` (inside the custom decorators) | redirect to `/login/?next=…` |
| must be organizer or superuser | `@organizer_required` | 403 |
| must be captain | `@captain_required` | 403 |
| must own the object | `get_owned_team`, `get_owned_tournament`, `get_owned_registration`, inline check in `enter_result` | 403 |
| must send a CSRF token | `CsrfViewMiddleware` | 403 |
| writes only on POST | `if request.method == 'POST'` | the page just re-renders |

→ Chapter 11

---

## Card 7 — Bracket maths

| Step | Formula / rule |
|---|---|
| slots | next power of two ≥ number of teams |
| byes | `slots - teams` |
| rounds | `log2(slots)` |
| round-1 matches | `slots / 2` |
| matches in round *r* | `slots / 2^r` |
| next match number | `(match_number + 1) // 2` |
| next slot | odd match number → `team_a`; even → `team_b` |
| champion | winner of the match in the highest round |

Example, 5 teams → 8 slots, 3 byes, 3 rounds.
Round 1: 4 matches (3 byes + 1 real). Round 2: 2. Round 3: 1 final.

→ Chapter 06

---

## Card 8 — Standings maths

| Value | Rule |
|---|---|
| points | sum of `score_a`/`score_b` in completed matches |
| played | number of completed matches the team appeared in |
| wins | number of completed matches won |
| losses | number of completed matches lost |
| eliminated round | highest round in which the team lost |
| placement band | `2^(max_round − eliminated_round) + 1`, fed to `placement_band()` |
| rank (final) | placement, then points, then wins, then fewer losses, then name |
| rank (before final) | points, then wins, then fewer losses, then name |

`placement_band` returns:
1 → Champion, 2 → Runner-up, 3–4 → "3rd-4th", 5–8 → "5th-8th", 9–16 → "9th-16th", 17–32 → "17th-32nd", else the ordinal.

→ Chapter 06

---

## Card 9 — Validation rules and where they live

| Rule | Form | Logic | View |
|---|---|---|---|
| capacity 2–128 | `TournamentForm.clean_maximum_teams` | — | — |
| capacity ≥ approved count | `TournamentForm` | — | — |
| cannot change game with players | `TeamForm.clean` | — | — |
| cannot change game with registrations | `TournamentForm.clean` | — | — |
| player name unique per team | `PlayerForm.clean_in_game_name` | — | — |
| email unique | `SignupForm.clean_email` | — | — |
| roster exactly full | — | `Team.is_eligible()` | `register_team` |
| same game | — | — | `register_team` |
| own team | — | — | `register_team` |
| not full | — | `Tournament.is_full` | `approve_registration`, `register_team` |
| no duplicate registration | unique constraint | — | `register_team` |
| at least 2 approved teams | — | `generate_bracket` | — |
| registration closed before bracket | — | `generate_bracket` | — |
| no second bracket | — | `generate_bracket` | — |
| scores present, non-negative | `IntegerField(min_value=0)` | `record_result` | — |
| no result on a bye/completed match | — | `record_result` | `enter_result` |
| both teams known | — | `record_result` | — |
| tie needs a winner | — | `record_result` | `MatchResultForm.clean` |
| tie-break only when scores equal | `MatchResultForm.clean` | — | — |

→ Chapters 05, 11

---

## Card 10 — Template tags used in ArenaZ

| Tag / filter | Example |
|---|---|
| `{% extends %}` | `{% extends 'base.html' %}` |
| `{% block %}` | `{% block content %}` |
| `{% include %}` | `{% include 'partials/nav.html' %}` |
| `{% load static %}` | before `{% static %}` |
| `{% static %}` | `{% static 'css/base.css' %}` |
| `{% url %}` | `{% url 'team_detail' team.pk %}` |
| `{% csrf_token %}` | in every POST form |
| `{% if %}` / `{% elif %}` / `{% else %}` | `{% if tournament.champion %}` |
| `{% for %}` / `{% empty %}` | `{% for row in standings %}` |
| `{% widthratio %}` | capacity meter |
| `{{ x\|default }}` | `{{ message.tags\|default:'info' }}` |
| `{{ x\|length }}` | `{{ games\|length }}` |
| `{{ x\|pluralize }}` | `{{ n }} team{{ n\|pluralize }}` |
| `{{ x\|date }}` | `{{ created_at\|date:"d M Y" }}` |
| `{{ x\|slice }}` | `{{ team.name\|slice:":2" }}` |

→ Chapters 07, 16

---

## Card 11 — CSS system

Load order in `base.html`: `fonts.css` → `base.css` → `layout.css` → `components.css` → `pages.css` → `responsive.css`.

| File | Contains |
|---|---|
| `fonts.css` | `@font-face` for Chakra Petch (display) and Inter Tight (body) |
| `base.css` | `:root` variables, reset, typography, links, forms, notices, status badges |
| `layout.css` | header, nav, footer, containers, sections, grids |
| `components.css` | buttons, panels, cards, tables, bracket, podium, champion band |
| `pages.css` | hero, game/event hero, auth panel, pagination, bracket page |
| `responsive.css` | media queries at 1120, 1024, 960, 760, 520 px |

Main colour variables: `--bg #0a0806`, `--bg-deep #050403`, `--bg-raise #120e0a`, `--surface #17120d`, `--ink #f7f0e3`, `--ink-soft #d8cbb8`, `--muted #b3a28b`, `--faint #8d7d68`, `--line`, `--line-strong`, `--gold #ffc400`, `--amber #ff9f1a`, `--orange #ff6b00`.
Fonts: `--font-display`, `--font-body`.

→ Chapter 08

---

## Card 12 — Security facts

| Item | State | Risk |
|---|---|---|
| Password storage | Django PBKDF2 hash | good |
| CSRF | middleware on, tokens in forms | good |
| XSS | auto-escaping on, no `\|safe` | good |
| Role checks | decorators + ownership helpers | good |
| SQL injection | ORM only, no raw SQL | good |
| `DEBUG` | `True` | leaks code and settings |
| `SECRET_KEY` | hardcoded | session forgery if published |
| `ALLOWED_HOSTS` | `[]` | local only |
| Password validators | `[]` | weak passwords allowed |
| `on_delete` | no `PROTECT` | accidental data loss |
| Logout | POST only | good |
| HTTPS / secure cookies | not set | local development only |

→ Chapter 11

---

## Card 13 — Commands

```bash
./env/Scripts/python.exe manage.py check
./env/Scripts/python.exe manage.py runserver
./env/Scripts/python.exe manage.py test
./env/Scripts/python.exe manage.py test tournaments -v 2
./env/Scripts/python.exe manage.py showmigrations
./env/Scripts/python.exe manage.py shell
```

Read-only safe: `check`, `showmigrations`, `test`, `shell` (if you only read).
Not safe on the saved database: `flush`, `migrate` after model changes, `makemigrations`.

→ Chapters 00, 18

---

## Card 14 — HTTP status codes in this project

| Code | Meaning | ArenaZ source |
|---|---|---|
| 200 | OK | every rendered page |
| 302 | Redirect | after login, logout, POST success, `login_required` |
| 403 | Forbidden | `PermissionDenied`, CSRF failure, wrong role |
| 404 | Not found | `get_object_or_404`, unmatched URL |
| 500 | Server error | uncaught exception |

→ Chapters 03, 18

---

## Card 15 — One-sentence answers for a viva

- **ArenaZ:** a Django esports tournament site for teams, brackets and standings.
- **MTV:** Model holds data, Template shows it, View decides what to fetch and which template.
- **ORM:** Python objects instead of SQL strings.
- **QuerySet:** a lazy, chainable database query.
- **Migration:** a file that records one schema change.
- **Decorator:** a wrapper that adds a check before a view runs.
- **Bracket:** a set of `Match` rows forming a single-elimination tree.
- **Bye:** a first-round slot with no opponent; the team advances free.
- **Standings:** computed per request from completed matches.
- **Champion:** set by `advance_winner` when the final is recorded.

→ Chapter 12 for the full answers

---

## Card 16 — Numbers worth remembering

| Number | Meaning |
|---|---|
| 3 | apps |
| 7 | models |
| 25 | templates |
| 6 | stylesheets |
| 32 | view functions |
| 99 | tests |
| 9 | champions per archive page |
| 6 | recent results on the tournament page |
| 3 | featured tournaments / champions / rules on the home page |
| 8 | default `maximum_teams` |
| 128 | maximum capacity allowed |
| 2 | next power of two base (smallest bracket) |
