# 01 — Complete File Inventory and File-to-Feature Index

This chapter answers two questions:

1. **What does each file do?**
2. **Which file is responsible for this feature?**

Paths are relative to `C:\ArenaZ`. The "Type" column uses these words:

- **source** — written by hand; real program logic.
- **generated** — created by a Django command; do not edit by hand.
- **data migration** — a migration that inserts rows.
- **config** — settings or tooling.
- **asset** — image or font.
- **data** — the database file.

---

## 1. How to read a Django project

A Django project has four kinds of file. Learn to spot them:

| Kind | File names | What it holds |
|---|---|---|
| Configuration | `settings.py`, `urls.py`, `wsgi.py`, `asgi.py`, `manage.py` | how the site is wired |
| Data description | `models.py`, `migrations/*.py` | what is stored |
| Behaviour | `views.py`, `forms.py`, `decorators.py`, `bracket.py`, `standings.py` | what happens |
| Presentation | `templates/*.html`, `static/css/*.css` | what the user sees |

If you can place a file in one of these four groups, you already know half of what it does.

---

## 2. Project configuration files

| File | Job | Type | Interacts with | If missing |
|---|---|---|---|---|
| `manage.py` | command-line entry point for every Django command | config | `config/settings.py` | no `runserver`, `migrate`, `test`, `check` |
| `config/settings.py` | apps, middleware, database, templates, static files, login URLs | config | every app | Django cannot start |
| `config/urls.py` | root URL table | source | the three app URL files | every page gives 404 |
| `config/wsgi.py` | entry point for a real web server | generated | `config/settings.py` | only affects deployment |
| `config/asgi.py` | entry point for async servers | generated | `config/settings.py` | only affects async hosting |
| `config/__init__.py` | marks `config` as a Python package | config | — | `config.settings` cannot be imported |
| `.gitignore` | tells git which files not to commit | config | git | `db.sqlite3`, `env/`, `*.zip` could be committed |

### 2.1 Facts from `config/settings.py`

| Setting | Value in ArenaZ | What it does |
|---|---|---|
| `BASE_DIR` | `Path(__file__).resolve().parent.parent` | the project folder; used to build other paths |
| `SECRET_KEY` | written in the file | signs sessions and messages |
| `DEBUG` | `True` | detailed error pages; serves static files |
| `ALLOWED_HOSTS` | `[]` | only localhost works while `DEBUG = True` |
| `INSTALLED_APPS` | 6 Django apps + `accounts`, `teams`, `tournaments` | which apps exist |
| `MIDDLEWARE` | 7 Django middlewares | request/response pipeline |
| `ROOT_URLCONF` | `'config.urls'` | start of URL resolution |
| `TEMPLATES['DIRS']` | `[BASE_DIR / 'templates']` | where HTML lives |
| `TEMPLATES['APP_DIRS']` | `True` | also look inside each app's `templates/` folder |
| `DATABASES` | `sqlite3`, `BASE_DIR / 'db.sqlite3'` | the data file |
| `AUTH_PASSWORD_VALIDATORS` | `[]` | password strength checks off |
| `TIME_ZONE` | `'UTC'` | storage time zone |
| `USE_TZ` | `True` | store timezone-aware datetimes |
| `STATIC_URL` | `'static/'` | URL prefix for CSS and images |
| `STATICFILES_DIRS` | `[BASE_DIR / 'static']` | where static files live |
| `DEFAULT_AUTO_FIELD` | `BigAutoField` | primary key type |
| `LOGIN_URL` | `'login'` | where `login_required` sends anonymous users |
| `LOGIN_REDIRECT_URL` | `'dashboard'` | default after login |
| `LOGOUT_REDIRECT_URL` | `'home'` | default after logout |

`APP_DIRS = True` matters: Django first looks in `TEMPLATES['DIRS']` (`templates/`) and would also look in `app/templates/`. ArenaZ has no `app/templates/` folders, so every template resolves from the top-level `templates/` folder.

---

## 3. Django application skeleton files

| File | Job | Type |
|---|---|---|
| `accounts/apps.py` | declares `AccountsConfig`, sets `default_auto_field` | generated |
| `teams/apps.py` | declares `TeamsConfig` | generated |
| `tournaments/apps.py` | declares `TournamentsConfig` | generated |
| `accounts/__init__.py`, `teams/__init__.py`, `tournaments/__init__.py` | package markers (empty) | config |
| `accounts/tests.py`, `accounts/test_passwords.py` | tests for signup, access, password hashing | source |
| `teams/tests.py`, `teams/test_games.py` | tests for teams, players, games, artwork | source |
| `tournaments/tests.py`, `tournaments/test_rules.py`, `tournaments/test_standings.py` | tests for registration, bracket, rules, standings | source |

Tests are not part of the running site. They run with `manage.py test` against a temporary database. The total is **99 passing tests**.

---

## 4. Models

| File | Names defined | Type |
|---|---|---|
| `accounts/models.py` | `Profile`, `is_organizer()`, `is_captain()`, `create_captain_profile()` | source |
| `teams/models.py` | `GAME_ART`, `GAME_ORDER`, `game_order_key()`, `Game`, `Team`, `Player` | source |
| `tournaments/models.py` | `Tournament`, `Registration`, `Match` | source |

Models are the only place that describes database tables. A model class becomes one table; a field becomes one column.

### 4.1 Models at a glance

| Model | Table name | Key fields | Methods / properties |
|---|---|---|---|
| `Profile` | `accounts_profile` | `user` (1-to-1), `role` | `__str__` |
| `Game` | `teams_game` | `name` (unique), `team_size` | `__str__`, `art` |
| `Team` | `teams_team` | `name`, `game`, `captain`, `created_at` | `player_count`, `is_eligible()`, `is_full()` |
| `Player` | `teams_player` | `team`, `in_game_name` | `__str__` |
| `Tournament` | `tournaments_tournament` | `name`, `game`, `organizer`, `maximum_teams`, `status`, `champion`, `created_at` | `approved_registrations`, `approved_count`, `is_full`, `has_bracket` |
| `Registration` | `tournaments_registration` | `tournament`, `team`, `status`, `registered_at` | `__str__` |
| `Match` | `tournaments_match` | `tournament`, `round_number`, `match_number`, `team_a`, `team_b`, `winner`, `score_a`, `score_b`, `status`, `tiebreak_note` | `__str__` |

Django makes the table name from the app label and the model name in lower case: `tournaments_match`.

---

## 5. Views

| File | View functions | Type |
|---|---|---|
| `accounts/views.py` | `home`, `signup_view`, `login_view`, `logout_view`, `dashboard`, `organizer_dashboard`, `captain_dashboard` | source |
| `teams/views.py` | `game_list`, `game_detail`, `team_list`, `team_detail`, `get_owned_team`, `team_create`, `team_edit`, `team_delete`, `get_owned_player`, `player_add`, `player_edit`, `player_delete` | source |
| `tournaments/views.py` | `tournament_list`, `champion_archive`, `tournament_detail`, `get_owned_tournament`, `tournament_create`, `tournament_edit`, `open_registration`, `close_registration`, `registration_list`, `get_owned_registration`, `approve_registration`, `reject_registration`, `register_team`, `generate_tournament_bracket`, `bracket`, `standings`, `enter_result` | source |

Two of those names are **not views** even though they return a model:

- `get_owned_team(request, pk)` — a helper that returns a team or raises 403.
- `get_owned_player(request, pk)`, `get_owned_tournament(request, pk)`, `get_owned_registration(request, pk)` — the same idea for the other objects.

They are helper functions, not routes. No URL points at them.

### 5.1 Logic modules called by the tournament views

| File | Functions | Type |
|---|---|---|
| `tournaments/bracket.py` | `next_power_of_two`, `advance_winner`, `generate_bracket`, `record_result` | source |
| `tournaments/standings.py` | `ordinal`, `placement_band`, `earned_points`, `compute_standings` | source |

Keeping these two files separate means the hard logic can be tested without a browser. `tournaments/test_rules.py` and `tournaments/test_standings.py` call them directly.

---

## 6. URL configuration

| File | Routes | Type |
|---|---|---|
| `config/urls.py` | `admin/`, `teams/`, `tournaments/`, and everything else to `accounts` | source |
| `accounts/urls.py` | `''`, `signup/`, `login/`, `logout/`, `dashboard/`, `dashboard/organizer/`, `dashboard/captain/` | source |
| `teams/urls.py` | `''`, `games/`, `games/<int:pk>/`, `create/`, `players/<int:pk>/edit/`, `players/<int:pk>/delete/`, `<int:pk>/`, `<int:pk>/edit/`, `<int:pk>/delete/`, `<int:pk>/players/add/` | source |
| `tournaments/urls.py` | list, create, champions, approve, reject, match result, detail, edit, open, close, register, registrations, bracket, standings, generate | source |

**Order matters.** Django tries patterns top to bottom and stops at the first match.

- In `tournaments/urls.py`, `'champions/'` and `'registrations/<int:pk>/approve/'` come **before** `'<int:pk>/'`. If they came after, Django would try to read `champions` as an integer and fail with 404.
- In `teams/urls.py`, `'games/'` and `'create/'` come before `'<int:pk>/'` for the same reason.
- In `accounts/urls.py`, `''` is the homepage. Because `config/urls.py` includes `accounts` **last**, the `teams/` and `tournaments/` prefixes are matched first.

---

## 7. Forms

| File | Classes | Base class | Job |
|---|---|---|---|
| `accounts/forms.py` | `SignupForm` | `UserCreationForm` | username, email, password with confirmation; blocks duplicate email |
| `teams/forms.py` | `TeamForm` | `ModelForm` on `Team` | name and game; blocks game change after players exist |
| `teams/forms.py` | `PlayerForm` | `ModelForm` on `Player` | in-game name; blocks duplicates per team |
| `tournaments/forms.py` | `TournamentForm` | `ModelForm` on `Tournament` | name, game, capacity between 2 and 128 |
| `tournaments/forms.py` | `RegistrationForm` | `Form` | one dropdown of the captain's own teams |
| `tournaments/forms.py` | `MatchResultForm` | `Form` | two scores, optional tie-break team and note |

Forms do three jobs: build the HTML inputs, validate the input, and clean the data for the view.

---

## 8. Admin configuration

| File | Job | Type |
|---|---|---|
| `accounts/admin.py` | puts `Profile` inline inside the user page; unregisters and re-registers `User` | source |
| `teams/admin.py` | admin lists for `Game`, `Team`, `Player`; players inline inside a team | source |
| `tournaments/admin.py` | admin lists for `Tournament`, `Registration`, `Match`; registrations inline inside a tournament | source |

The admin is a ready-made staff interface at `/admin/`. It is not the public site.

---

## 9. Migrations

| File | What it does | Type |
|---|---|---|
| `accounts/migrations/0001_initial.py` | creates `Profile` | generated |
| `teams/migrations/0001_initial.py` | creates `Game`, `Team`, `Player` with unique constraints | generated |
| `teams/migrations/0002_seed_games.py` | inserts PUBG, Call of Duty, League of Legends | data migration |
| `teams/migrations/0003_seed_valorant.py` | inserts Valorant | data migration |
| `teams/migrations/0004_add_esports_games.py` | inserts Apex Legends, Counter-Strike 2, Dota 2, Rocket League, Overwatch, Street Fighter | data migration |
| `tournaments/migrations/0001_initial.py` | creates `Tournament`, `Registration`, `Match` with unique constraints | generated |
| `tournaments/migrations/0002_registration_closed_and_tiebreak.py` | adds the `registration_closed` status and the `tiebreak_note` field | generated |

Migrations are the record of every structural change. Django reads them to build or update tables.

The three seed migrations use `Game.objects.get_or_create(...)`, so running them again does not create duplicate games. That is why the ten game rows exist without anybody typing them into a web form.

---

## 10. Templates

| File | Page | Extends | Includes |
|---|---|---|---|
| `templates/base.html` | shell of every page | — | `partials/nav.html`, `partials/footer.html` |
| `templates/home.html` | homepage | `base.html` | — |
| `templates/partials/nav.html` | header, menu, account area | — | — |
| `templates/partials/footer.html` | footer | — | — |
| `templates/partials/form_fields.html` | one form field block | — | used by every form page |
| `templates/accounts/signup.html` | create account | `base.html` | `form_fields.html` |
| `templates/accounts/login.html` | log in | `base.html` | `form_fields.html` |
| `templates/accounts/organizer_dashboard.html` | organizer home | `base.html` | — |
| `templates/accounts/captain_dashboard.html` | captain home | `base.html` | — |
| `templates/teams/game_list.html` | all games | `base.html` | — |
| `templates/teams/game_detail.html` | one game | `base.html` | — |
| `templates/teams/team_list.html` | all teams | `base.html` | — |
| `templates/teams/team_detail.html` | one team and roster | `base.html` | — |
| `templates/teams/team_form.html` | create or edit team | `base.html` | `form_fields.html` |
| `templates/teams/player_form.html` | add or edit player | `base.html` | `form_fields.html` |
| `templates/teams/confirm_delete.html` | confirm removal | `base.html` | — |
| `templates/tournaments/tournament_list.html` | all tournaments | `base.html` | — |
| `templates/tournaments/tournament_detail.html` | one event | `base.html` | — |
| `templates/tournaments/tournament_form.html` | create or edit event | `base.html` | `form_fields.html` |
| `templates/tournaments/register.html` | enter a team | `base.html` | `form_fields.html` |
| `templates/tournaments/registrations.html` | approve/reject desk | `base.html` | — |
| `templates/tournaments/bracket.html` | the bracket | `base.html` | — |
| `templates/tournaments/standings.html` | the standings table | `base.html` | — |
| `templates/tournaments/match_result.html` | enter a score | `base.html` | `form_fields.html` |
| `templates/tournaments/champion_archive.html` | all champions | `base.html` | — |

25 templates. Every page except the partials starts with `{% extends 'base.html' %}` and fills `{% block content %}`.

---

## 11. Stylesheets

| File | Job | Loaded |
|---|---|---|
| `static/css/fonts.css` | `@font-face` for Chakra Petch and Inter Tight | 1st |
| `static/css/base.css` | variables, page defaults, headings, links, forms, notices, status tags | 2nd |
| `static/css/layout.css` | header, navigation, footer, sections, page grid, stat grid | 3rd |
| `static/css/components.css` | buttons, panels, cards, tables, bracket, podium, champion band, scoreboard | 4th |
| `static/css/pages.css` | hero, game hero, event hero, auth panel, pagination, bracket page layout | 5th |
| `static/css/responsive.css` | media queries at 1120px, 1024px, 960px, 760px and 520px | 6th |

Later files override earlier ones. `responsive.css` is last, so its rules win on small screens.

---

## 12. Images and fonts

| Path | What it is |
|---|---|
| `static/images/branding/logo.png` | ArenaZ logo: header, footer, hero, favicon |
| `static/images/branding/trophy.jpg` | trophy picture for champions and the archive |
| `static/images/games/valorant.jpg` | Valorant artwork |
| `static/images/games/pubg.jpg` | PUBG artwork |
| `static/images/games/call-of-duty.jpg` | Call of Duty artwork |
| `static/images/games/league-of-legends.jpg` | League of Legends artwork |
| `static/images/games/apex-legends.jpg` | Apex Legends artwork |
| `static/images/games/counter-strike-2.jpg` | Counter-Strike 2 artwork |
| `static/images/games/dota-2.jpg` | Dota 2 artwork |
| `static/images/games/rocket-league.jpg` | Rocket League artwork |
| `static/images/games/overwatch.jpg` | Overwatch artwork |
| `static/images/games/street-fighter.jpg` | Street Fighter artwork |
| `static/fonts/chakra-petch-500.woff2` | display font, weight 500 |
| `static/fonts/chakra-petch-600.woff2` | display font, weight 600 |
| `static/fonts/chakra-petch-700.woff2` | display font, weight 700 |
| `static/fonts/chakra-petch-700-italic.woff2` | display font, italic 700 |
| `static/fonts/inter-tight-var.woff2` | body font, variable 400–700 |

The image path is **not** stored in the database. `teams/models.py` builds it from the `GAME_ART` dictionary and the `Game.art` property. Templates print `{% static game.art %}`.

The loose image files in the project root (`valorant.jpg`, `cs 2.jpg`, `trophy.jpg`, …) are source copies. The site does not use them.

---

## 13. Requirements and dependencies

```
Django==5.2.20
asgiref==3.13.0
sqlparse==0.6.1
tzdata==2026.6
```

| Package | Needed for |
|---|---|
| Django | the whole framework |
| asgiref | Django dependency for sync/async bridging |
| sqlparse | Django dependency that formats SQL for debugging |
| tzdata | time zone data on Windows |

No other third-party package is used. The rest is Python's standard library: `math`, `pathlib`, `functools`.

---

## 14. Other files

| File | Job | Type |
|---|---|---|
| `README.txt` | install, run and troubleshooting steps; database contents; game list | documentation |
| `db.sqlite3` | the saved database | data |
| `db.sqlite3.bak` | an older backup copy; Django never opens it | data |
| `env/` | the local virtual environment | tooling |
| `ArenaZ_Jophin765_Enhanced_Portable.zip` | the portable copy of the project | archive |

⚠️ `db.sqlite3.bak` is a full copy of the data. It should not be published or committed.

---

## 15. Files Django generates — do not edit

- `__pycache__/` folders and `*.pyc` files.
- Everything inside `env/`.
- `config/wsgi.py` and `config/asgi.py`, unless you deploy.
- Migration files, once they have been applied. Add a new migration instead of editing an old one.

---

## 16. THE FILE-TO-FEATURE INDEX

This is the central reference. For each feature: URL → URL file → view → model → form → template → CSS → database relationships.

Read one row as a sentence: "the homepage at `/` is routed in `accounts/urls.py` to `home` in `accounts/views.py`, which reads `Tournament`, `Team`, `Game` and `Match`, renders `home.html` styled by `pages.css` and `components.css`, and touches the `teams_team`, `teams_game`, `tournaments_tournament` tables."

| # | Feature | URL | URL file | View | Models read/written | Form | Template | CSS | Database relations |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Homepage | `/` | `accounts/urls.py` | `home` | `Tournament`, `Team`, `Game` | — | `home.html` | `pages.css` (hero), `components.css` (cards) | `Tournament→Game`, `Team→Game`, `Team→Player` |
| 2 | Game list | `/teams/games/` | `teams/urls.py` | `game_list` | `Game` (+ counts of `Team`, `Tournament`) | — | `teams/game_list.html` | `components.css` (game cards) | `Game←Team`, `Game←Tournament` |
| 3 | Game detail | `/teams/games/<pk>/` | `teams/urls.py` | `game_detail` | `Game`, `Team`, `Tournament` | — | `teams/game_detail.html` | `pages.css` (game hero) | `Game←Team→User`, `Game←Tournament→User` |
| 4 | Team list | `/teams/` | `teams/urls.py` | `team_list` | `Team`, `Game`, `Player` | — | `teams/team_list.html` | `components.css` (team cards) | `Team→Game`, `Team→Player` |
| 5 | Team detail | `/teams/<pk>/` | `teams/urls.py` | `team_detail` | `Team`, `Game`, `Player`, `Registration` | — | `teams/team_detail.html` | `components.css` (roster, table) | `Team→Player`, `Team←Registration→Tournament` |
| 6 | Sign up | `/signup/` | `accounts/urls.py` | `signup_view` | `User`, `Profile` | `SignupForm` | `accounts/signup.html` | `pages.css` (auth panel) | `User 1—1 Profile` |
| 7 | Log in | `/login/` | `accounts/urls.py` | `login_view` | `User` (session) | `AuthenticationForm` | `accounts/login.html` | `pages.css` (auth panel) | session table |
| 8 | Log out | `/logout/` | `accounts/urls.py` | `logout_view` | session | — | — (redirect) | — | session table |
| 9 | Dashboard redirect | `/dashboard/` | `accounts/urls.py` | `dashboard` | `Profile` | — | — (redirect) | — | `User→Profile` |
| 10 | Organizer dashboard | `/dashboard/organizer/` | `accounts/urls.py` | `organizer_dashboard` | `Tournament`, `Registration`, `Match` | — | `accounts/organizer_dashboard.html` | `layout.css` (stat grid), `components.css` (table) | `Tournament→User`, `Registration→Tournament`, `Match→Tournament` |
| 11 | Captain dashboard | `/dashboard/captain/` | `accounts/urls.py` | `captain_dashboard` | `Team`, `Registration`, `Match` | — | `accounts/captain_dashboard.html` | `layout.css`, `components.css` | `Team→User`, `Registration→Team`, `Match→Team` |
| 12 | Create team | `/teams/create/` | `teams/urls.py` | `team_create` | `Team` | `TeamForm` | `teams/team_form.html` | `components.css` (panel) | `Team→Game`, `Team→User` |
| 13 | Edit team | `/teams/<pk>/edit/` | `teams/urls.py` | `team_edit` | `Team` | `TeamForm` | `teams/team_form.html` | `components.css` | `Team→Game` |
| 14 | Delete team | `/teams/<pk>/delete/` | `teams/urls.py` | `team_delete` | `Team`, `Registration` | — | `teams/confirm_delete.html` | `components.css` (panel, button) | `Team←Registration` (CASCADE) |
| 15 | Add player | `/teams/<pk>/players/add/` | `teams/urls.py` | `player_add` | `Team`, `Player` | `PlayerForm` | `teams/player_form.html` | `components.css` | `Player→Team` |
| 16 | Edit player | `/teams/players/<pk>/edit/` | `teams/urls.py` | `player_edit` | `Player` | `PlayerForm` | `teams/player_form.html` | `components.css` | `Player→Team` |
| 17 | Remove player | `/teams/players/<pk>/delete/` | `teams/urls.py` | `player_delete` | `Player` | — | `teams/confirm_delete.html` | `components.css` | `Player→Team` |
| 18 | Tournament list | `/tournaments/` | `tournaments/urls.py` | `tournament_list` | `Tournament`, `Game`, `Team` | — | `tournaments/tournament_list.html` | `components.css` (tour cards) | `Tournament→Game`, `Tournament→Team` |
| 19 | Tournament detail | `/tournaments/<pk>/` | `tournaments/urls.py` | `tournament_detail` | `Tournament`, `Registration`, `Match` | — | `tournaments/tournament_detail.html` | `pages.css` (event hero), `components.css` | `Tournament←Registration→Team`, `Tournament←Match` |
| 20 | Create tournament | `/tournaments/create/` | `tournaments/urls.py` | `tournament_create` | `Tournament` | `TournamentForm` | `tournaments/tournament_form.html` | `components.css` | `Tournament→Game`, `Tournament→User` |
| 21 | Edit tournament | `/tournaments/<pk>/edit/` | `tournaments/urls.py` | `tournament_edit` | `Tournament` | `TournamentForm` | `tournaments/tournament_form.html` | `components.css` | same |
| 22 | Open registration | `/tournaments/<pk>/open/` | `tournaments/urls.py` | `open_registration` | `Tournament` | — | — (redirect) | — | `Tournament.status` |
| 23 | Close registration | `/tournaments/<pk>/close/` | `tournaments/urls.py` | `close_registration` | `Tournament` | — | — (redirect) | — | `Tournament.status` |
| 24 | Register a team | `/tournaments/<pk>/register/` | `tournaments/urls.py` | `register_team` | `Tournament`, `Team`, `Registration` | `RegistrationForm` | `tournaments/register.html` | `components.css` | `Registration→Tournament`, `Registration→Team` |
| 25 | Registration desk | `/tournaments/<pk>/registrations/` | `tournaments/urls.py` | `registration_list` | `Tournament`, `Registration` | — | `tournaments/registrations.html` | `components.css` (table) | `Registration→Team→Player` |
| 26 | Approve | `/tournaments/registrations/<pk>/approve/` | `tournaments/urls.py` | `approve_registration` | `Registration`, `Tournament` | — | — (redirect) | — | capacity check via `Tournament.is_full` |
| 27 | Reject | `/tournaments/registrations/<pk>/reject/` | `tournaments/urls.py` | `reject_registration` | `Registration` | — | — (redirect) | — | `Tournament.status` |
| 28 | Generate bracket | `/tournaments/<pk>/bracket/generate/` | `tournaments/urls.py` | `generate_tournament_bracket` → `bracket.generate_bracket` | `Tournament`, `Registration`, `Match` | — | — (redirect to bracket) | — | `Match→Tournament`, `Match→Team` |
| 29 | Bracket page | `/tournaments/<pk>/bracket/` | `tournaments/urls.py` | `bracket` | `Tournament`, `Match` | — | `tournaments/bracket.html` | `components.css` + `pages.css` (bracket layout) | `Match→Team` twice, `Match→Team` winner |
| 30 | Standings page | `/tournaments/<pk>/standings/` | `tournaments/urls.py` | `standings` | `Tournament`, `Match`, `Registration` | — | `tournaments/standings.html` | `components.css` (table, podium) | `Match→Team`, `Registration→Team` |
| 31 | Enter result | `/tournaments/matches/<pk>/result/` | `tournaments/urls.py` | `enter_result` → `bracket.record_result` | `Match`, `Tournament` | `MatchResultForm` | `tournaments/match_result.html` | `components.css` (scoreboard) | `Match→Team` ×3, `Tournament.champion` |
| 32 | Champions archive | `/tournaments/champions/` | `tournaments/urls.py` | `champion_archive` | `Tournament`, `Team`, `Player` | — | `tournaments/champion_archive.html` | `components.css` (trophy cards), `pages.css` (pagination) | `Tournament→Team→Player` |

### 16.1 Which files change together

| If you change… | Also check… |
|---|---|
| a model field | that app's `migrations/`, `forms.py`, `admin.py`, every template printing the field |
| a URL pattern | every `{% url %}` tag using its name, and the tests using `reverse()` |
| a view's context keys | the template that reads them |
| a form field name | the view that reads `form.cleaned_data[...]` |
| `status` choices | `Tournament.STATUS_CHOICES`, the status badge CSS classes, `open_registration`, `close_registration`, `generate_bracket` |
| `GAME_ART` keys | `Game.name` rows in the database, `game.art` usage in templates |
| a CSS class | the template using it, and `responsive.css` if it is a layout class |

---

## 17. What happens if a whole folder is missing

| Missing | Result |
|---|---|
| `config/` | Django cannot find settings or the root URL list |
| `templates/` | every view raises `TemplateDoesNotExist` |
| `static/` | the site still works, with no styling, fonts or images |
| `db.sqlite3` | the tables vanish; `migrate` would create an empty database |
| `accounts/` | no login, no signup, no dashboards |
| `teams/` | no games, teams or players; tournaments have no teams to enter |
| `tournaments/` | no events, bracket or standings |

---

## 18. Revision summary

- 7 models, 32 view functions, 4 URL files, 6 form classes, 25 templates, 6 stylesheets.
- Models describe data; views describe behaviour; templates describe appearance.
- URL order matters: fixed words before `<int:pk>` patterns.
- `teams/views.py` imports from `tournaments`, the only back-import.
- The file-to-feature index in section 16 answers "which file does this?".

---

## 19. Practice questions

1. How many apps does ArenaZ have, and what is the project folder called?
2. Which file must exist for `manage.py` to know the settings?
3. Name the four URL configuration files.
4. Why must `'champions/'` come before `'<int:pk>/'`?
5. Which model stores a player's in-game name?
6. Which view renders `templates/tournaments/standings.html`?
7. Which form class validates match scores?
8. Which file holds `generate_bracket`?
9. Which CSS file is loaded last, and why does that matter?
10. Where is a game's artwork path stored?
11. Which helper function turns a missing row into HTTP 404?
12. If you delete a `Game` row, what else disappears?

---

## 20. Answers

1. Three apps (`accounts`, `teams`, `tournaments`); the project folder is `config`.
2. `config/settings.py`, named by `DJANGO_SETTINGS_MODULE` in `manage.py`.
3. `config/urls.py`, `accounts/urls.py`, `teams/urls.py`, `tournaments/urls.py`.
4. Django tries patterns in order and uses the first one that matches. `<int:pk>` only matches digits, so `champions` would not fit it anyway; the fixed route comes first as a habit that keeps the list readable and safe when a new fixed route starts with a digit. The same rule protects `'registrations/<int:pk>/approve/'`, which is two levels deep.
5. `Player.in_game_name` (`teams/models.py`).
6. `standings` in `tournaments/views.py` (line 282).
7. `MatchResultForm` in `tournaments/forms.py`.
8. `tournaments/bracket.py` (line 40).
9. `responsive.css`, so its media-query rules override the base styles on small screens.
10. Nowhere in the database. `Game.art` builds it from the `GAME_ART` dictionary in `teams/models.py`, and the template prints `{% static game.art %}`.
11. `get_object_or_404()`.
12. Its teams, their players, their registrations, their matches and the tournaments of that game, because every foreign key to `Game` uses `CASCADE` (except `Match` team links, which use `SET_NULL` but belong to tournaments that are deleted anyway).
