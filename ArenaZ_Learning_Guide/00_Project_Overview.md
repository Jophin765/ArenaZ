# ArenaZ — A Complete Textbook

**Version:** 1.0 — self-study edition
**Project:** ArenaZ, a Django esports tournament website at `C:\ArenaZ`
**Reader level:** beginner in Python and Django
**How to use this book:** start at Chapter 1 and read in order. Every chapter is self-contained enough to revise, but the chapters build on each other.

---

## 0. Read this page first

This book explains one real program: the ArenaZ esports tournament website.
Everything here was checked against the real files in `C:\ArenaZ`.
Nothing is guessed. When this book says "ArenaZ does X", X exists in the code.
When this book says "ArenaZ does not do Y", Y was not found in the code.

This book does **not** change the project. It only explains it.

### 0.1 What you need to know before you start

Nothing about Django. Very little about Python. You should know:

- what a file and a folder are;
- what a web browser is;
- that a website is made of text files that a server sends to the browser.

If you do not know a word, look in **Chapter 21, Technical Glossary**. Every technical word is also explained the first time it appears.

### 0.2 What you will be able to do at the end

1. Explain what each of the 60+ source files does.
2. Read the Python code in ArenaZ without help.
3. Explain how a browser click becomes a database query and an HTML page.
4. Explain the bracket algorithm and the standings formula with numbers.
5. Explain the security model, and name its real weaknesses.
6. Answer viva questions about the project.
7. Do small practical changes to the code yourself.

### 0.3 Conventions used in this book

| Convention | Meaning |
|---|---|
| `code font` | text that is code, a file name, a URL or a database name |
| **Bold** | a new technical word, explained just after it appears |
| `accounts/views.py:16` | file path, then line number |
| "ArenaZ" example | code copied from the real project |
| "Additional example" | a teaching example that is **not** in ArenaZ |
| ✅ verified | checked against the source file |
| ⚠️ gap | a real weakness or missing check in the project |

Paths are always relative to `C:\ArenaZ`. Line numbers come from the real files.
Templates are cited by file name and section, because their line numbers are long and change easily.

---

## 1. What ArenaZ is

ArenaZ is a website for running **esports tournaments** — organised video-game competitions.

It does four jobs:

1. **Showcase** — a visitor can look at games, teams, players, tournaments and past champions without an account.
2. **Register people** — a person can create an account and become a *captain*.
3. **Run an event** — a captain creates a team, fills the roster, and enters a tournament. An *organizer* approves teams, starts the bracket and enters scores.
4. **Record history** — finished tournaments keep a champion, a bracket and a final standings table.

The site is deliberately small in technology: **Python, Django, HTML, CSS, SQLite**. There is no JavaScript, no React, no Bootstrap, no Tailwind, no REST API, no email service, no payment system. The fonts and images are stored inside the project, so the site works with no internet connection.

### 1.1 The two kinds of user

ArenaZ has exactly two roles, stored in the `Profile` model (`accounts/models.py:7`):

| Role | Constant | What the person can do |
|---|---|---|
| Captain | `Profile.CAPTAIN` | create teams, add players, register teams in tournaments, see a captain dashboard |
| Organizer | `Profile.ORGANIZER` | create tournaments, open/close registration, approve/reject teams, generate the bracket, enter results |

Two extra rules matter:

- A **superuser** (`request.user.is_superuser`) counts as an organizer everywhere, and sees every tournament, not only its own (`accounts/models.py:22`, `accounts/views.py:98`).
- **Every new account becomes a captain automatically**, because a Django *signal* creates the profile after the user is saved (`accounts/models.py:37`). There is no sign-up page that lets you choose "organizer". Organizers are made in the admin site or by a superuser.

⚠️ A user can hold only **one** role, because `Profile.role` is a single `CharField` and `Profile.user` is a `OneToOneField`.

### 1.2 The feature list (23 features)

These are the features that actually exist in the code. Chapter 05 explains each one in full.

| # | Feature | Main view |
|---|---|---|
| 1 | Public homepage with live counters | `home` |
| 2 | Game catalogue | `game_list` |
| 3 | Game detail page | `game_detail` |
| 4 | Team list | `team_list` |
| 5 | Team detail page with roster | `team_detail` |
| 6 | Sign up | `signup_view` |
| 7 | Log in | `login_view` |
| 8 | Log out (POST only) | `logout_view` |
| 9 | Role-based dashboard redirect | `dashboard` |
| 10 | Organizer dashboard with summary counters | `organizer_dashboard` |
| 11 | Captain dashboard with roster and match alerts | `captain_dashboard` |
| 12 | Create team | `team_create` |
| 13 | Edit team | `team_edit` |
| 14 | Delete team (blocked while registered) | `team_delete` |
| 15 | Add player | `player_add` |
| 16 | Edit player | `player_edit` |
| 17 | Remove player | `player_delete` |
| 18 | Tournament list and detail | `tournament_list`, `tournament_detail` |
| 19 | Create / edit tournament | `tournament_create`, `tournament_edit` |
| 20 | Open / close registration | `open_registration`, `close_registration` |
| 21 | Register a team | `register_team` |
| 22 | Approve / reject registrations | `approve_registration`, `reject_registration` |
| 23 | Generate bracket, enter results, standings, champions archive | `bracket`, `enter_result`, `standings`, `champion_archive` |

The last row groups four pages that share one data flow: the bracket produces the results, the results produce the standings, and a finished tournament produces a champion.

### 1.3 What ArenaZ does not have

These are absent, not hidden:

- no double elimination, no round robin, no group stage, no third-place play-off;
- no password reset by email, no email verification, no social login;
- no image upload for teams or players;
- no search box, no filters on the tournament list;
- no notifications, no chat, no comments;
- no REST API, no JavaScript, no background jobs;
- no payment, no prizes, no sponsors.

Saying this clearly is part of knowing the project. A viva examiner may ask "what would you add next?" — the honest answer starts with what is missing.

---

## 2. The technology, one line each

| Technology | What it is | Where ArenaZ uses it |
|---|---|---|
| Python 3.12 | a programming language | every `.py` file |
| Django 5.2.20 | a web framework written in Python | `config/`, all three apps |
| HTML | the structure of a page | `templates/` |
| CSS | the look of a page | `static/css/` |
| SQLite | a small database that lives in one file | `db.sqlite3` |
| Django template language | HTML with placeholders and loops | `{{ }}` and `{% %}` inside templates |
| Git | version control (not required to run the site) | `.gitignore` |

"Framework" means a large set of ready-made code that does common jobs for you: reading a URL, talking to the database, checking a password, rendering HTML.

Installed packages (`requirements.txt`): `Django==5.2.20`, `asgiref==3.13.0`, `sqlparse==0.6.1`, `tzdata==2026.6`.
Django is the only package ArenaZ uses directly. The other three are Django's own dependencies.

---

## 3. The folder map

```
ArenaZ/
├── manage.py                  command-line entry point
├── db.sqlite3                 the database file
├── db.sqlite3.bak             an older backup copy, not used by Django
├── requirements.txt           Python packages to install
├── README.txt                 install and run instructions
├── .gitignore                 files git must ignore
├── config/                    project settings and root URL list
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── accounts/                  users, login, signup, dashboards
├── teams/                     games, teams, players
├── tournaments/               events, registration, bracket, standings
├── templates/                 all HTML
│   ├── base.html
│   ├── home.html
│   ├── partials/
│   ├── accounts/
│   ├── teams/
│   └── tournaments/
├── static/                    CSS, fonts, logo, game artwork, trophy
└── env/                       the virtual environment (tooling, never edited)
```

Django calls `config` the **project** and `accounts`, `teams`, `tournaments` the **applications** (apps).

- A **project** holds settings: database, installed apps, middleware, template folders.
- An **app** holds one area of features: models, views, URLs, forms, tests.

The three apps exist because the site has three clear areas:

1. **accounts** — who the user is, and what the user may do.
2. **teams** — the games, the squads, the players.
3. **tournaments** — the events, the registrations, the bracket, the table.

### 3.1 How the three apps depend on each other

```
            accounts  ──────────────┐
               │  (Profile, roles)  │
               │                    │ imports User
               ▼                    ▼
            teams  ◄──────────── tournaments
        (Game, Team, Player)   (Tournament, Registration, Match)
               ▲
               │  teams/views.py imports Registration
               └──────────────────────┘
```

Real imports, checked in the files:

- `tournaments/models.py:4` — `from teams.models import Game, Team`
- `teams/views.py:8` — `from tournaments.models import Registration` (used only to block deletion of an active team)
- `accounts/views.py:10-11` — imports `Game, Team, game_order_key` and `Match, Registration, Tournament`
- `accounts/models.py:1` — `from django.contrib.auth.models import User`

So the model layer points one way: tournaments → teams → accounts(Django `User`). One view file points back, `teams/views.py`. That back-import is the only cycle, and it is in the **view** layer, not the model layer, which is why Django can still import everything cleanly.

Why this matters: a **circular import** — two files importing each other — can crash Python at start-up. ArenaZ avoids it in models, where it would be fatal, and accepts it in views, where it is harmless because the import happens at request time, not start-up.

---

## 4. The data, in one picture

```
User 1──1 Profile           (role: captain | organizer)
User 1──* Team              (a captain owns teams)
Game 1──* Team              (a team plays one game)
Team 1──* Player            (a roster)
Game 1──* Tournament
User 1──* Tournament        (the organizer)
Tournament 1──* Registration *──1 Team
Tournament 1──* Match       *──1 Team (team_a)  *──1 Team (team_b)  *──1 Team (winner)
Tournament 1──1 Team        (champion, nullable)
```

Read `1──*` as "one to many". Chapter 04 turns this into a full diagram with field names, and Chapter 17 teaches the SQL behind it.

The saved database holds: **14 users, 13 teams, 65 players, 10 games, 1 tournament, 8 registrations, 7 matches**.

---

## 5. The single most important idea: request and response

Every page in ArenaZ follows the same path.

```mermaid
sequenceDiagram
    participant B as Browser
    participant U as URL resolver
    participant V as View function
    participant M as Model / ORM
    participant D as SQLite
    participant T as Template
    B->>U: GET /teams/games/
    U->>V: teams.views.game_list
    V->>M: Game.objects.annotate(...)
    M->>D: SELECT ... FROM teams_game ...
    D-->>M: rows
    M-->>V: QuerySet of Game objects
    V->>T: render('teams/game_list.html', {...})
    T-->>V: HTML text
    V-->>B: HTTP 200 + HTML
```

In words:

1. The **browser** sends a **request**: a method (`GET` or `POST`), a path (`/teams/games/`) and headers.
2. The **URL resolver** compares the path with patterns, first in `config/urls.py`, then in the app's `urls.py`.
3. The chosen **view function** runs. It receives the `request` object and any captured values such as `pk`.
4. The view asks the **models** for data. Models use the **ORM** (Object-Relational Mapper) to build SQL.
5. **SQLite** returns rows; the ORM turns them into Python objects.
6. The view passes those objects to a **template** as a dictionary called the **context**.
7. The template produces HTML text. The view returns it as an **HTTP response**.
8. The browser parses the HTML, then requests the CSS, fonts and images it references.

One real trace, the games page:

```
GET /teams/games/
  → config/urls.py     path('teams/', include('teams.urls'))
  → teams/urls.py      path('games/', views.game_list, name='game_list')
  → teams/views.py:13  game_list(request)
  → teams/models.py    Game.objects.annotate(team_total=..., tournament_total=...)
  → templates/teams/game_list.html
  → 200 OK, HTML
```

Chapter 09 traces eight more pages the same way.

---

## 6. The 22 chapters

### Part A — Orientation

| # | File | What it teaches |
|---|---|---|
| 00 | `00_Project_Overview.md` | this chapter: purpose, features, architecture, how to study |
| 01 | `01_Complete_File_Inventory.md` | every file, its job, its dependencies, and the file-to-feature index |

### Part B — Programming foundations

| # | File | What it teaches |
|---|---|---|
| 02 | `02_Python_Complete_Guide.md` | Python from zero, using ArenaZ code |
| 15 | `15_Python_Syntax_and_Statements.md` | a syntax reference: operators, statements, conventions |
| 17 | `17_SQLite_and_SQL_Basics.md` | tables, rows, keys, `SELECT`, `JOIN`, and how the ORM maps to them |

### Part C — Web and Django foundations

| # | File | What it teaches |
|---|---|---|
| 03 | `03_Django_Architecture.md` | project vs app, MTV, URLs, views, middleware, settings, auth |
| 04 | `04_Database_and_Models.md` | every model and field, relationships, migrations, QuerySets |
| 07 | `07_HTML_Complete_Guide.md` | HTML from zero, then Django templates |
| 16 | `16_Django_Template_Syntax.md` | the template language in reference form |
| 08 | `08_CSS_Complete_Guide.md` | CSS from zero, then the ArenaZ design system |

### Part D — ArenaZ internals

| # | File | What it teaches |
|---|---|---|
| 05 | `05_Feature_Logic_Walkthrough.md` | all 23 features, browser action to database |
| 06 | `06_Algorithms_and_Formulas.md` | bracket generation, byes, points, placement, ranking |
| 09 | `09_Request_Response_Flows.md` | nine complete traces with real data |
| 10 | `10_Methods_and_Functions_Reference.md` | the methods and functions ArenaZ really uses |

### Part E — Quality, safety and debugging

| # | File | What it teaches |
|---|---|---|
| 11 | `11_Security_and_Permissions.md` | what is protected, how, and what is still open |
| 18 | `18_Debugging_and_Error_Handling.md` | reading tracebacks, `check`, `shell`, common errors |
| 20 | `20_Final_Revision_Cheat_Sheet.md` | one-page-per-topic revision cards |

### Part F — Assessment and demonstration

| # | File | What it teaches |
|---|---|---|
| 12 | `12_ArenaZ_Viva_Questions.md` | 100+ viva questions with full, simple and spoken answers |
| 13 | `13_Practical_Exercises.md` | 30+ exercises with hints and full solutions |
| 19 | `19_Project_Demonstration_Guide.md` | a 10-minute demo script, with what to say |
| 14 | `14_Learning_Roadmap.md` | a day-by-day study plan |
| 21 | `21_Technical_Glossary.md` | every term, A to Z |

### 6.1 If you have only one day

Read `00` → `20` → `12` → `19`.
That gives you the story, the facts, the questions and the demo.

### 6.2 The full six-level path

The chapters are ordered by level, not by number. Follow this when you study:

**Level 1 — Programming foundations:** 02, 15, 17 (part 1)
**Level 2 — Web foundations:** 03 (sections 1–3), 07, 08, 17 (part 2)
**Level 3 — Django foundations:** 03, 04, 16
**Level 4 — ArenaZ internals:** 05, 06, 09, 10
**Level 5 — Complete understanding:** 01, 11, 18, 08 (responsive part)
**Level 6 — Viva and practice:** 12, 13, 19, 20, 14

Chapter 14 turns this into a calendar with hours per day.

---

## 7. Four kinds of syntax in one project

Beginners often blame the wrong language for an error. Learn to tell these apart now; Chapter 15 and 16 go deeper.

| Syntax | Looks like | Lives in | Runs where |
|---|---|---|---|
| Python | `for match in matches:` | `.py` files | on the server |
| Django template | `{% for match in matches %}` | `.html` files | on the server, while building HTML |
| HTML | `<td>{{ match.score_a }}</td>` | `.html` files | in the browser |
| CSS | `.match__score { color: #fff; }` | `.css` files | in the browser |
| SQL | `SELECT * FROM tournaments_match;` | generated by Django | in SQLite |

The same word can appear in all five, with different meaning. `for` is a Python keyword **and** a template tag. `{{ }}` is Django only. `<` starts an HTML tag but also means "less than" in Python.

---

## 8. Honest limits of the project

These facts come from the files. Chapter 11 explains the security ones in detail.

**Configuration**

- `DEBUG = True` (`config/settings.py`). Django shows full error pages with source code and settings.
- `SECRET_KEY` is written directly in `config/settings.py`. It is not read from the environment.
- `ALLOWED_HOSTS = []`. With `DEBUG = True`, only `localhost`, `127.0.0.1` and `[::1]` are accepted.
- `AUTH_PASSWORD_VALIDATORS = []`. Django's password strength checks are switched off.
- `TIME_ZONE = 'UTC'`, `USE_TZ = True`. Times are stored in UTC and shown as stored; the templates do not convert to local time.
- `db.sqlite3.bak` sits in the project root. It is a real database copy and should not be published.

**Behaviour**

- The standings table is **computed on every request** and never stored.
- Only one tournament exists with completed status, so the 9-per-page champions archive cannot be seen paging.
- The bracket is **single elimination only**.
- `record_result` does not require `match.status == Match.READY`, and does not check the tournament status. A pending match with two known teams can be completed by URL.
- `register_team` checks `tournament.is_full` and then creates the registration without a lock. Two captains registering at the same moment could exceed capacity. SQLite serialises writes, so this is hard to hit, but the check is not atomic.
- `Team.is_eligible()` requires **exactly** `game.team_size` players. A game stores one size only, so a 4-player PUBG squad and a 5-player PUBG squad cannot both exist.
- There is no `on_delete=PROTECT` anywhere. Deleting a game in the admin deletes its teams, their players, their registrations, matches and tournaments (`CASCADE`).

---

## 9. How to run the project (read-only study)

```bash
cd /c/ArenaZ
./env/Scripts/python.exe manage.py check
./env/Scripts/python.exe manage.py runserver
```

Then open `http://127.0.0.1:8000/`.

`check` looks for configuration errors and changes nothing. `runserver` starts the development server.

Useful read-only commands while you study:

| Command | What it shows | Changes anything? |
|---|---|---|
| `manage.py check` | configuration problems | no |
| `manage.py showmigrations` | which migrations are applied | no |
| `manage.py shell` | a Python prompt with Django loaded | only if you write |
| `manage.py test` | runs the 99 tests | no (test database is temporary) |

Do **not** run `flush`, `migrate` on a changed model, or `makemigrations` while studying. They change data or files.

---

## 10. How to study a chapter

Every teaching chapter uses the same 16-part pattern for each concept:

1. Topic name
2. What it means
3. Why it exists
4. Beginner explanation
5. Syntax
6. Each part of the syntax
7. A small independent example
8. A real ArenaZ example
9. Line-by-line explanation
10. Expected output or behaviour
11. Where it is used in ArenaZ
12. Common mistakes
13. Related concepts
14. Short revision points
15. Practice questions
16. Answers (in a separate section at the end of the chapter)

Read part 1–10 slowly. Answer part 15 on paper before you read part 16. Reading an answer feels like learning; writing an answer is learning.

### 10.1 A study loop that works

1. **Skim** the chapter headings (2 minutes).
2. **Read** one section, then close the book and say it out loud (5 minutes).
3. **Do** the practice questions on paper (10 minutes).
4. **Check** your answers and mark what you got wrong (5 minutes).
5. **Return** to the wrong parts the next day (5 minutes).

### 10.2 When you get stuck

- An unknown word: Chapter 21.
- An unknown symbol: Chapter 15 (Python) or 16 (templates).
- "Where is this used?": Chapter 01, section 16 (file-to-feature index).
- "Why did this page break?": Chapter 18.
- "What does this function really do?": Chapter 10.

---

## 11. Revision summary

- ArenaZ is a Django site with three apps: `accounts`, `teams`, `tournaments`.
- Two roles: captain and organizer. New users are captains by default.
- Every page follows request → URL → view → model → template → response.
- Data: User→Profile, Game→Team→Player, Tournament→Registration→Team, Tournament→Match.
- The bracket is single elimination; the standings are computed per request.
- 22 chapters: 15 expanded, 7 new.
- Real limits: `DEBUG=True`, hardcoded key, no password validators, no `PROTECT`, non-atomic capacity check.

---

## 12. Practice questions

1. Name the three apps and one job of each.
2. Which model stores the user's role?
3. What happens automatically when a new `User` is created?
4. Which file sends `/teams/` to the teams app?
5. In one sentence, what is a view function?
6. Is the standings table stored in the database? How do you know?
7. Name three features ArenaZ does not have.
8. Why is a circular import dangerous in `models.py` but tolerable in `views.py`?
9. What does `DEBUG = True` change for a visitor?
10. Which chapter would you open to learn what `filter()` does?

---

## 13. Answers

1. `accounts` (users, roles, login, dashboards), `teams` (games, teams, players), `tournaments` (events, registrations, matches, bracket, standings).
2. `Profile`, in `accounts/models.py`.
3. A `post_save` receiver (`create_captain_profile`) creates a `Profile` with role `captain` (`accounts/models.py:37`).
4. `config/urls.py`, with `path('teams/', include('teams.urls'))`.
5. A Python function that receives an `HttpRequest` and returns an `HttpResponse`; it decides what a URL shows.
6. No. `compute_standings()` is called inside the views `tournament_detail`, `bracket` and `standings` on every request, and no standings model exists.
7. Double elimination, password reset by email, team image upload (any three of the list in section 1.3).
8. Models are imported at start-up, so a cycle can stop Django from loading. Views are imported when a request arrives, by which time both modules exist.
9. Django shows detailed error pages, and only `localhost`/`127.0.0.1` are accepted because `ALLOWED_HOSTS` is empty.
10. Chapter 04 (Database and Models) for the concept, Chapter 10 for the method reference.
