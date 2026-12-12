# 12 — ArenaZ Viva Questions

**How to use this chapter**

Every question has four parts:

- **Detailed** — the full technical answer, for written exams and deep understanding.
- **Simple** — the same idea in plain words, for a beginner.
- **Say** — a short spoken answer, 1–3 sentences, safe to say out loud in a viva.
- **ArenaZ** — a real example from this project, with a file path.

Answer aloud before you read. Mark with a dot the ones you could not answer, and revise only those.

**Groups**

| Group | Questions | Level |
|---|---|---|
| A | 1–15 | Beginner: project and purpose |
| B | 16–30 | Beginner: Python and web basics |
| C | 31–50 | Intermediate: Django architecture |
| D | 51–65 | Intermediate: models, database, ORM |
| E | 66–80 | Intermediate: views, forms, templates |
| F | 81–92 | Advanced: algorithms and standings |
| G | 93–105 | Advanced: security, limits, design |

---

## Group A — The project (1–15)

### Q1. What is ArenaZ?

**Detailed:** ArenaZ is a web application for running esports tournaments. It has three Django apps: `accounts` (users and roles), `teams` (games, teams, players) and `tournaments` (events, registrations, matches, brackets, standings). It uses Python, Django, HTML, CSS and SQLite, with no JavaScript.

**Simple:** It is a website where people make teams, join tournaments, and see who wins.

**Say:** "ArenaZ is a Django esports tournament platform with three apps for accounts, teams and tournaments."

**ArenaZ:** `config/urls.py` mounts `teams/`, `tournaments/` and the accounts URLs at the root.

---

### Q2. Why did you choose Django?

**Detailed:** Django gives an ORM, a template engine, authentication, forms, migrations and an admin site in one package. For a student project it removes repetitive work and keeps the code readable. It also enforces good habits: URL names, CSRF protection, password hashing.

**Simple:** Django already contains the hard parts of a website, so I only write my own features.

**Say:** "Django provides the ORM, templates, authentication, forms and migrations, so I could focus on tournament logic."

**ArenaZ:** `INSTALLED_APPS` lists six Django apps plus the three ArenaZ apps in `config/settings.py`.

---

### Q3. What is the difference between a project and an app here?

**Detailed:** A project is the container: settings, root URLs, WSGI entry point. An app is one feature area with its own models, views, URLs, forms and tests. ArenaZ has one project (`config`) and three apps.

**Simple:** The project is the whole house; an app is one room.

**Say:** "`config` is the project with settings and root URLs; `accounts`, `teams` and `tournaments` are apps."

**ArenaZ:** `config/settings.py` and `config/urls.py` versus `teams/models.py`, `teams/views.py`.

---

### Q4. What are the two user roles, and how are they stored?

**Detailed:** Captain and organizer. Each is stored in `Profile.role`, a `CharField` with `choices`. `Profile.user` is a `OneToOneField` to Django's `User`. Helpers `is_captain()` and `is_organizer()` query that table; a superuser always counts as an organizer.

**Simple:** Every user has a profile that says "captain" or "organizer".

**Say:** "Roles live in `Profile.role`. A new account becomes a captain automatically; organizers are made in the admin."

**ArenaZ:** `accounts/models.py:7` (`Profile`), `accounts/models.py:22` (`is_organizer`).

---

### Q5. How does a new user get a profile?

**Detailed:** A `post_save` signal on `User` calls `create_captain_profile`. When `created` is `True`, it creates a `Profile` with role `captain`. The view does not do this, so a user created in the admin or the shell also gets a profile.

**Simple:** Django sends a signal after saving a user, and ArenaZ listens and creates the profile.

**Say:** "A `post_save` receiver creates a captain profile for every new user, wherever the user is created."

**ArenaZ:** `accounts/models.py:37`.

---

### Q6. What are the main features of ArenaZ?

**Detailed:** Public game, team and tournament pages; signup, login, logout; role-based dashboards; team and player management; tournament creation and status control; team registration with approval; bracket generation; result entry; standings; champions archive.

**Simple:** Look around, make an account, build a team, join an event, run the bracket, see the table.

**Say:** "Public catalogue pages, accounts with two roles, team and roster management, tournament registration and approval, bracket generation, results, standings and a champions archive."

**ArenaZ:** Chapter 05 walks through all 23 features.

---

### Q7. What is the database, and why SQLite?

**Detailed:** SQLite, a single file `db.sqlite3`. It needs no server, is built into Python, and is enough for a small site with one organizer. Its limits are many concurrent writers and large data.

**Simple:** All data is in one file, which makes the project easy to copy.

**Say:** "SQLite keeps everything in `db.sqlite3`; no server is needed, which suits a small project."

**ArenaZ:** `DATABASES` in `config/settings.py`.

---

### Q8. How many models are there, and what are they?

**Detailed:** Seven: `Profile`, `Game`, `Team`, `Player`, `Tournament`, `Registration`, `Match`.

**Simple:** One for the role, three for games/teams/players, three for events/entries/matches.

**Say:** "Seven models: Profile, Game, Team, Player, Tournament, Registration and Match."

**ArenaZ:** `accounts/models.py`, `teams/models.py`, `tournaments/models.py`.

---

### Q9. Which games exist, and where do they come from?

**Detailed:** Ten games are inserted by data migrations using `get_or_create`: PUBG, Call of Duty, League of Legends, Valorant, Apex Legends, Counter-Strike 2, Dota 2, Rocket League, Overwatch and Street Fighter. They are not typed on a page.

**Simple:** The games are added automatically when the database is set up.

**Say:** "Ten games are seeded by data migrations with `get_or_create`, so re-running them does not duplicate rows."

**ArenaZ:** `teams/migrations/0002_seed_games.py`, `0003_seed_valorant.py`, `0004_add_esports_games.py`.

---

### Q10. How does a team qualify to enter a tournament?

**Detailed:** Three conditions: the team must belong to the captain making the request, it must play the same game as the tournament, and its roster must be **exactly** the game's team size (`Team.is_eligible()`). The tournament must be open and not full, and the team must not already be registered.

**Simple:** You must own the team, play the right game, and have exactly the right number of players.

**Say:** "Ownership, same game, exactly full roster, open registration, space, and no duplicate entry."

**ArenaZ:** `tournaments/views.py:199` (`register_team`), `teams/models.py:76` (`is_eligible`).

---

### Q11. What is a registration's life cycle?

**Detailed:** `pending` when a captain registers, then `approved` or `rejected` by the organizer. Only approved teams count toward capacity and only approved teams enter the bracket.

**Simple:** A captain asks; the organizer says yes or no.

**Say:** "Pending, then approved or rejected. Only approved teams take capacity and enter the bracket."

**ArenaZ:** `Registration.STATUS_CHOICES` in `tournaments/models.py:58`.

---

### Q12. Describe the tournament status flow.

**Detailed:** `draft` → `registration_open` → `registration_closed` → `ongoing` → `completed`. Open and close are separate view actions. `generate_bracket` requires `draft` or `registration_closed` and sets `ongoing`. Recording the final sets `completed` and stores the champion.

**Say:** "Draft, open, closed, ongoing, completed. The bracket can start only after registration closes."

**ArenaZ:** `tournaments/models.py` status constants; `open_registration`, `close_registration`, `generate_bracket`, `advance_winner`.

---

### Q13. What is the champions archive?

**Detailed:** A page listing completed tournaments that have a champion, newest first, paginated at 9 per page. It shows the game, event, champion, roster size and date, with links to the final standings and bracket.

**Simple:** A trophy room of past winners.

**Say:** "Completed tournaments with a champion, nine per page, linking to their standings and bracket."

**ArenaZ:** `tournaments/views.py:20` (`champion_archive`), `templates/tournaments/champion_archive.html`.

---

### Q14. What data does the saved database contain?

**Detailed:** 14 users, 13 teams, 65 players, 10 games, 1 tournament, 8 registrations and 7 matches. Integrity check reports `ok`.

**Say:** "Fourteen users, thirteen teams, sixty-five players, ten games, one tournament, eight registrations and seven matches."

**ArenaZ:** `README.txt` lists the same counts.

---

### Q15. What would you improve first?

**Detailed:** Move settings secrets to environment variables and set `DEBUG = False` for any public deployment; add password validators; add `on_delete=PROTECT` where deletion should be blocked; make the capacity check atomic; add double elimination or a third-place match; store standings history if reporting is needed.

**Say:** "Move secrets out of settings, turn off debug, add `PROTECT` on deletes and make the capacity check atomic."

**ArenaZ:** Chapter 11 lists each gap with its file.

---

## Group B — Python and web basics (16–30)

### Q16. What is a variable?

**Detailed:** A name bound to a value. Python has no type declaration; the value decides the type, and a name can be rebound to a value of another type.

**Simple:** A labelled box that holds a value.

**Say:** "A name for a value. In Python the value decides the type."

**ArenaZ:** `size = next_power_of_two(len(teams))` in `tournaments/bracket.py:60`.

---

### Q17. What is a function, and why use one?

**Detailed:** A named block that takes inputs, does work and returns a value. Functions avoid repetition, give a name to an idea, and can be tested without a browser.

**Simple:** A reusable recipe with ingredients and a result.

**Say:** "A named block that takes inputs and returns a value, so the same logic is not repeated."

**ArenaZ:** `next_power_of_two()` is six lines and is called once, but it is named so its purpose is obvious.

---

### Q18. What is a class? What is an object?

**Detailed:** A class is a blueprint: attributes and methods. An object (instance) is one thing built from it, with its own values. In Django, a model class maps to a table and each instance maps to a row.

**Simple:** The class is the cookie cutter; the object is the cookie.

**Say:** "A class is a blueprint; an object is one instance of it. A model class is a table and an instance is a row."

**ArenaZ:** `class Team(models.Model)` and the team object passed to `team_detail`.

---

### Q19. What does `self` mean?

**Detailed:** `self` is the instance the method was called on. `team.is_eligible()` calls `Team.is_eligible(team)`.

**Simple:** It means "this particular object".

**Say:** "`self` is the object itself, so the method can read its own fields."

**ArenaZ:** `def is_eligible(self): return self.player_count == self.game.team_size`.

---

### Q20. What is a list, and what is a QuerySet? Are they the same?

**Detailed:** No. A list is a Python collection held in memory. A QuerySet describes a database query; it is lazy, can be chained, and runs SQL when evaluated. `sorted(games, ...)` converts the QuerySet into a list.

**Simple:** A list is data already in memory; a QuerySet is a question waiting to be asked to the database.

**Say:** "A list is in memory; a QuerySet is a lazy database query that can be filtered further."

**ArenaZ:** `Game.objects.annotate(...)` returns a QuerySet; `games = sorted(games, key=...)` makes a list.

---

### Q21. What is a dictionary?

**Detailed:** A collection of key → value pairs, written `{'key': value}`. Lookup by key is fast. ArenaZ uses dictionaries for artwork paths, point totals, standings rows and the template context.

**Simple:** A labelled lookup table.

**Say:** "Key–value pairs, used for lookups and for the data passed to templates."

**ArenaZ:** `GAME_ART`, `totals` in `earned_points`, the `rows` dict in `compute_standings`.

---

### Q22. What does `None` mean, and why is it not `0`?

**Detailed:** `None` means "no value". `0` is a real number. Match scores are nullable, so `None` means "not played yet" and `0` means "played, scored zero". The bracket template tests `is not None` for this reason.

**Simple:** `None` is empty; zero is a number.

**Say:** "`None` means no value; zero is a real score, so the two must not be confused."

**ArenaZ:** `{% if match.score_a is not None %}` in `templates/tournaments/bracket.html`.

---

### Q23. What is a decorator?

**Detailed:** A function that takes a function and returns a wrapped function, adding behaviour before or after. Written with `@name` above a `def`. ArenaZ uses decorators for login and role checks.

**Simple:** A security guard at the door of a function.

**Say:** "A wrapper that adds a check before the view runs, written with `@`."

**ArenaZ:** `@organizer_required` above `tournament_create`.

---

### Q24. What is an exception, and how does ArenaZ use one?

**Detailed:** An exception is an error object that interrupts normal flow. ArenaZ raises `ValueError` for rule violations and catches it in the view, then shows the message with `messages.error`. Uncaught exceptions produce HTTP 500.

**Simple:** An error signal; ArenaZ catches it and shows a friendly message.

**Say:** "`bracket.py` raises `ValueError` for rule violations and the view catches it to show a red notice."

**ArenaZ:** `generate_bracket` raises; `generate_tournament_bracket` catches.

---

### Q25. What is HTTP?

**Detailed:** The protocol between browser and server. A request has a method, a path, headers and an optional body. A response has a status code, headers and a body. ArenaZ serves HTML.

**Simple:** The language the browser and server speak.

**Say:** "HTTP carries a request to the server and a response back; ArenaZ returns HTML."

**ArenaZ:** `GET /tournaments/3/` → `200` with the standings HTML.

---

### Q26. What is the difference between GET and POST?

**Detailed:** GET asks for a resource and puts data in the URL; it should not change state. POST sends data in the body and is used for changes. ArenaZ accepts writes only inside `if request.method == 'POST'`.

**Simple:** GET reads, POST changes.

**Say:** "GET asks for a page, POST sends a change. ArenaZ writes only on POST."

**ArenaZ:** `open_registration` changes status only when the method is POST.

---

### Q27. What is a URL?

**Detailed:** A uniform resource locator: scheme, host, port, path, query string. In Django, paths are matched by patterns and can capture values such as an integer primary key.

**Simple:** The address of a page.

**Say:** "The address. Django matches the path and can capture values such as a pk."

**ArenaZ:** `/tournaments/<int:pk>/standings/` captures `pk`.

---

### Q28. What is HTML? What is CSS?

**Detailed:** HTML describes structure with elements and attributes. CSS describes presentation with selectors and rules. ArenaZ keeps every page's structure in templates and all styling in six CSS files.

**Simple:** HTML is the skeleton, CSS is the clothes.

**Say:** "HTML is structure, CSS is appearance. ArenaZ has 25 templates and 6 stylesheets."

**ArenaZ:** `templates/base.html` links all six CSS files in a fixed order.

---

### Q29. What is a template, in one paragraph?

**Detailed:** A text file, usually HTML, with placeholders. Django fills them from a context dictionary and returns plain HTML. ArenaZ templates use `{{ }}` for values and `{% %}` for logic, and inherit from `base.html`.

**Simple:** HTML with blanks that Django fills in.

**Say:** "HTML with placeholders; Django replaces them with data and returns the finished page."

**ArenaZ:** `templates/teams/team_list.html` loops over `teams`.

---

### Q30. What is a database table and a row?

**Detailed:** A table is one kind of thing with fixed columns. A row is one instance. `teams_team` has one row per team; each row has an id, name, game id, captain id and creation time.

**Simple:** A table is a spreadsheet, a row is one line in it.

**Say:** "A table holds one kind of record; a row is one record with values for each column."

**ArenaZ:** 13 rows in `teams_team`.

---

## Group C — Django architecture (31–50)

### Q31. Explain MTV.

**Detailed:** Model holds data and rules; Template holds presentation; View holds request logic. Django's URL resolver picks the view, the view queries models and renders a template.

**Simple:** Data, display, decisions.

**Say:** "Model for data, Template for display, View for decisions; URLs connect them."

**ArenaZ:** `Match` (model), `bracket.html` (template), `bracket()` (view).

---

### Q32. What happens when a request arrives?

**Detailed:** Middleware runs, then the URL resolver matches a pattern, the view runs, queries run through the ORM, the template renders, middleware runs again on the response, and the browser receives HTML.

**Simple:** Check, find the view, get data, build the page, send it.

**Say:** "Middleware, URL match, view, ORM queries, template render, response."

**ArenaZ:** Chapter 09 traces nine real requests.

---

### Q33. What is middleware?

**Detailed:** Code that wraps every request and response, in the order listed in `MIDDLEWARE`. ArenaZ keeps Django's seven: security, session, common, CSRF, authentication, messages, clickjacking.

**Simple:** A chain of checkpoints every request passes through.

**Say:** "Layers that process every request and response, such as sessions, CSRF and authentication."

**ArenaZ:** `MIDDLEWARE` in `config/settings.py`.

---

### Q34. Why does middleware order matter?

**Detailed:** Each layer wraps the next. `AuthenticationMiddleware` needs the session, so it comes after `SessionMiddleware`. `MessageMiddleware` needs the session too. `CsrfViewMiddleware` must run before any view that writes.

**Say:** "Each layer depends on the one before it — auth needs the session, so sessions come first."

**ArenaZ:** the order in `settings.py` is Django's default and is not changed.

---

### Q35. What is a view function?

**Detailed:** A Python function that takes an `HttpRequest` (plus captured URL values) and returns an `HttpResponse`. It may be decorated for access control.

**Simple:** The function that builds one page.

**Say:** "A function that receives the request and returns a response, usually a rendered template."

**ArenaZ:** `def bracket(request, pk):` in `tournaments/views.py:245`.

---

### Q36. What is a URL name, and why use it?

**Detailed:** `name='team_detail'` labels a route. Templates use `{% url 'team_detail' team.pk %}`, and code uses `redirect('team_detail', pk=...)`. If the path changes, only `urls.py` changes.

**Simple:** A nickname for a URL, so links do not break when paths change.

**Say:** "Names let templates and redirects refer to routes without hard-coding paths."

**ArenaZ:** `{% url 'standings' tournament.pk %}`.

---

### Q37. What is `include()` in URLs?

**Detailed:** It mounts a sub-URLconf under a prefix. `path('teams/', include('teams.urls'))` means every pattern in `teams/urls.py` is reachable under `/teams/`.

**Simple:** It plugs one app's URL list into the main list.

**Say:** "`include` mounts an app's URL patterns under a prefix."

**ArenaZ:** `config/urls.py` includes three app URL modules.

---

### Q38. What is a model field?

**Detailed:** A class attribute that becomes a column: type, options (`max_length`, `null`, `blank`, `default`), and sometimes relations.

**Simple:** One column definition.

**Say:** "A class attribute that Django turns into a column with a type and options."

**ArenaZ:** `maximum_teams = models.PositiveIntegerField(default=8)`.

---

### Q39. What is a migration?

**Detailed:** A Python file recording one schema change, with `dependencies` and `operations`. `migrate` applies them in order and records each in `django_migrations`. Data migrations can also insert rows.

**Simple:** A saved instruction for changing the database structure.

**Say:** "A versioned file that changes the database schema; `migrate` applies them in order."

**ArenaZ:** seven migration files, three of them data migrations for games.

---

### Q40. What is a form? Why not read `request.POST` directly?

**Detailed:** A form builds inputs, validates types and rules, and produces `cleaned_data`. Reading POST directly would repeat validation in every view and risk missing a check. Forms also re-render with errors and preserve input.

**Simple:** A form checks the input for you.

**Say:** "Forms validate and clean input; `request.POST` would need the same checks written by hand every time."

**ArenaZ:** `MatchResultForm` validates scores and the tie-break rule.

---

### Q41. `Form` or `ModelForm` — what is the difference?

**Detailed:** A `ModelForm` is generated from a model, can create or update an instance, and applies model constraints. A plain `Form` is written field by field and is used when the input does not map to one model, such as a score entry.

**Simple:** `ModelForm` is tied to a table; `Form` is free-standing.

**Say:** "`ModelForm` saves to a model; `Form` is for input that does not map to one row."

**ArenaZ:** `TeamForm` is a `ModelForm`; `MatchResultForm` is a `Form`.

---

### Q42. What is `cleaned_data`?

**Detailed:** The dictionary of validated, converted values produced after `is_valid()`. Fields absent because of errors are missing from it. Read it only after `is_valid()` returns `True`.

**Say:** "The validated values from a form, available after `is_valid()`."

**ArenaZ:** `form.cleaned_data['score_a']` in `enter_result`.

---

### Q43. What does `render()` do?

**Detailed:** Combines the request, a template name and a context dictionary, runs the template engine with context processors, and returns an `HttpResponse` with the resulting HTML.

**Say:** "It builds HTML from a template and a context and wraps it in a response."

**ArenaZ:** `return render(request, 'home.html', {...})`.

---

### Q44. What is template inheritance?

**Detailed:** A child template declares `{% extends 'base.html' %}` and fills named blocks. The parent supplies the shell: head, CSS, nav, messages, footer.

**Simple:** Every page borrows the same frame.

**Say:** "`base.html` holds the frame; each page fills its content block."

**ArenaZ:** 21 of the 25 templates extend `base.html`; the other four are `base.html` itself and the three partials.

---

### Q45. What are context processors?

**Detailed:** Functions that add variables to every template render. ArenaZ enables `request`, `auth` and `messages`, which provide `request.path`, `user` and `messages`.

**Say:** "They add shared variables such as `user` and `messages` to every template."

**ArenaZ:** `TEMPLATES['OPTIONS']['context_processors']`.

---

### Q46. How does Django know who is logged in?

**Detailed:** Login stores the user id in the session; the session key is in a cookie; `AuthenticationMiddleware` loads the user from that id on each request and sets `request.user`.

**Simple:** A cookie points to a session, and the session remembers the user.

**Say:** "A session cookie identifies the session, and `AuthenticationMiddleware` sets `request.user`."

**ArenaZ:** `login(request, user)` in `signup_view` and `login_view`.

---

### Q47. What is `login_required`?

**Detailed:** A decorator that checks `request.user.is_authenticated`; if not, it redirects to `LOGIN_URL` with a `?next=` parameter. ArenaZ's custom decorators apply it first, then check the role.

**Say:** "It redirects anonymous users to the login page and remembers where they were going."

**ArenaZ:** `accounts/decorators.py` wraps both role decorators with it.

---

### Q48. How does the admin site relate to the public site?

**Detailed:** The admin is a separate staff interface at `/admin/`, configured in `admin.py` files. It reads and writes the same models, has its own templates and permissions, and is not used by the public pages.

**Simple:** A back-office for staff, using the same database.

**Say:** "The admin is a staff back-office on the same models, configured in `admin.py`."

**ArenaZ:** `Profile` is shown inline inside the user page.

---

### Q49. What is `redirect()` used for here?

**Detailed:** To send the browser to another URL after a successful action, which prevents duplicate submission on refresh. ArenaZ redirects after every successful POST, often to the detail page that shows the result.

**Simple:** It sends the user to the next page after a change.

**Say:** "After a successful POST, the view redirects so a refresh does not repeat the write."

**ArenaZ:** `return redirect('bracket', pk=match.tournament_id)`.

---

### Q50. Where does Django look for templates?

**Detailed:** In `TEMPLATES['DIRS']` first (`templates/`), then inside each installed app's `templates/` folder because `APP_DIRS` is `True`.

**Say:** "In the project `templates/` folder, then in each app's `templates/` folder."

**ArenaZ:** ArenaZ keeps all HTML in the project `templates/` folder.

---

## Group D — Models and ORM (51–65)

### Q51. What is the ORM?

**Detailed:** An object-relational mapper. You call Python methods; it writes SQL, sends it to the database, and turns rows into model instances.

**Simple:** It lets you use Python instead of SQL.

**Say:** "The ORM turns Python queries into SQL and rows back into objects."

**ArenaZ:** `Team.objects.filter(captain=request.user)`.

---

### Q52. What is a QuerySet? Name three of its properties.

**Detailed:** A lazy, chainable representation of a query. Lazy: no SQL until evaluated. Chainable: `filter().exclude().order_by()` returns a new QuerySet. Cacheable: once evaluated, the result is cached on that object.

**Say:** "A lazy, chainable database query; it runs when you iterate or count it."

**ArenaZ:** `tournament.matches.filter(status=Match.COMPLETED)`.

---

### Q53. `filter()` versus `get()`?

**Detailed:** `filter()` returns a QuerySet, possibly empty, never raises on no match. `get()` returns exactly one object and raises `DoesNotExist` or `MultipleObjectsReturned`.

**Say:** "`filter` returns a possibly empty set; `get` returns one row or raises."

**ArenaZ:** `Match.objects.get(tournament=..., round_number=..., match_number=...)` in `advance_winner`.

---

### Q54. What is a foreign key?

**Detailed:** A many-to-one link. The column stores the parent's primary key as `<field>_id`. The field gives you the parent object; `related_name` gives the parent a reverse manager.

**Simple:** A pointer from one row to another.

**Say:** "A link to one row of another table, stored as an `_id` column."

**ArenaZ:** `Team.game` → `teams_team.game_id`; reverse manager `game.teams`.

---

### Q55. What is `related_name` for?

**Detailed:** It names the reverse accessor. Without it you would write `team_set`; with `related_name='players'` you write `team.players`.

**Say:** "It names the reverse relation, so `team.players` works instead of `player_set`."

**ArenaZ:** `Player.team` has `related_name='players'`.

---

### Q56. What is `on_delete`?

**Detailed:** A required option on every foreign key that decides what happens to children when the parent is deleted: `CASCADE` deletes, `SET_NULL` clears, `PROTECT` blocks.

**Say:** "It decides what happens to child rows when the parent is deleted."

**ArenaZ:** `Tournament.champion` uses `SET_NULL`; most others use `CASCADE`; `PROTECT` is not used.

---

### Q57. What is `null=True` versus `blank=True`?

**Detailed:** `null=True` allows `NULL` in the database. `blank=True` allows an empty value in forms and admin validation. They are independent; a field can have one, both or neither.

**Say:** "`null` is about the database, `blank` is about forms."

**ArenaZ:** `champion` has both; `tiebreak_note` has `blank=True` only.

---

### Q58. What is a unique constraint, and where are they?

**Detailed:** A database rule that a combination of columns must be unique. ArenaZ has four: team name per game, player name per team, registration per team per tournament, and match position per tournament.

**Say:** "A database-level uniqueness rule; ArenaZ has four."

**ArenaZ:** `class Meta: constraints = [models.UniqueConstraint(...)]`.

---

### Q59. What is `Meta` inside a model?

**Detailed:** A nested class for model configuration: `ordering`, `constraints`, `verbose_name`, and more. It does not create a column.

**Say:** "Configuration for the model, such as default ordering and constraints."

**ArenaZ:** `Tournament.Meta.ordering = ['-created_at']`.

---

### Q60. What does `__str__` do?

**Detailed:** Returns the human-readable text for an object, used by the admin, by `print()`, and by `{{ object }}` in templates.

**Say:** "It decides how the object prints."

**ArenaZ:** `Registration.__str__` returns `'Team in Tournament'`.

---

### Q61. What is a `@property` on a model?

**Detailed:** A method read like an attribute. It runs each time it is accessed, so a property that queries the database runs a query per access.

**Say:** "A computed attribute; each read runs the code behind it."

**ArenaZ:** `Team.player_count`, `Tournament.approved_count`, `Game.art`.

---

### Q62. What are `select_related` and `prefetch_related`?

**Detailed:** Query optimisers. `select_related` performs a SQL join for single-valued relations. `prefetch_related` runs a second query for multi-valued relations and joins the results in Python.

**Say:** "They reduce queries: join for one-to-one and foreign keys, a second query for many rows."

**ArenaZ:** `select_related('game', 'organizer', 'champion')` in `home`.

---

### Q63. What is `annotate`? Give the ArenaZ example.

**Detailed:** `annotate` adds a computed value to each row of a QuerySet using an aggregate such as `Count`. `game_list` annotates each game with `team_total` and `tournament_total`, using `distinct=True` because two joins would otherwise multiply rows.

**Say:** "It adds a computed column per row, such as a count of related rows."

**ArenaZ:** `Game.objects.annotate(team_total=Count('teams', distinct=True), tournament_total=Count('tournaments', distinct=True))`.

---

### Q64. What is `aggregate` versus `annotate`?

**Detailed:** `aggregate` reduces the whole QuerySet to one dictionary of values, e.g. the highest round number. `annotate` keeps every row and adds a value to each.

**Say:** "`aggregate` gives one summary for the whole query; `annotate` adds a value to each row."

**ArenaZ:** `tournament.matches.aggregate(highest=Max('round_number'))`.

---

### Q65. What is `get_object_or_404`?

**Detailed:** A shortcut that fetches one object by the given lookups or raises `Http404`. It turns a missing record into a proper 404 page instead of a server error.

**Say:** "It fetches one row or returns a 404 page."

**ArenaZ:** `get_object_or_404(Tournament, pk=pk)`.

---

## Group E — Views, forms, templates (66–80)

### Q66. Walk through `register_team`.

**Detailed:** It loads the tournament, rejects if registration is not open, builds a queryset of the captain's teams for that game, validates the form, then checks ownership, same game, roster size, capacity and duplicates. On success it creates a pending registration and redirects.

**Say:** "Open check, team dropdown, six rules, create a pending registration, redirect."

**ArenaZ:** `tournaments/views.py:199`.

---

### Q67. Walk through `enter_result`.

**Detailed:** It loads the match with its tournament, rejects completed and bye matches, validates the form, calls `record_result`, catches `ValueError` as a message, and on success redirects to the bracket. It also shows the current points of both teams to help with a tie.

**Say:** "Load, block invalid matches, validate, record, redirect; rule errors become messages."

**ArenaZ:** `tournaments/views.py:295`.

---

### Q68. Walk through `generate_bracket` (the view).

**Detailed:** It checks ownership, requires POST, calls `bracket.generate_bracket`, catches `ValueError` into a message, and on success reports that the tournament is live. It always redirects to the bracket page.

**Say:** "Ownership, POST, call the logic, report the result, redirect."

**ArenaZ:** `tournaments/views.py:233`.

---

### Q69. Why do the write views check `request.method == 'POST'`?

**Detailed:** A GET request must not change state. Checking the method lets the same URL serve the form on GET and process it on POST. It also prevents changes from a link, a prefetch or a crawler.

**Say:** "GET shows the form, POST changes data; a GET must never write."

**ArenaZ:** `if request.method == 'POST':` in `open_registration`.

---

### Q70. What is a POST-redirect-GET pattern?

**Detailed:** After a successful POST, respond with a redirect so the browser performs a GET. A refresh then re-reads the page instead of re-submitting the form. ArenaZ follows this everywhere.

**Say:** "Redirect after POST so a refresh does not repeat the action."

**ArenaZ:** `return redirect('tournament_detail', pk=tournament.pk)`.

---

### Q71. How does the capacity meter work?

**Detailed:** `{% widthratio approved_count maximum_teams 100 %}` computes the percentage; the result is used as an inline width. It is display only; the real limit is enforced in the views.

**Say:** "`widthratio` turns the filled slots into a percentage for the bar."

**ArenaZ:** `templates/home.html`, tournament cards.

---

### Q72. How are messages shown?

**Detailed:** A view calls `messages.success/error`; the message is stored in the session; `base.html` loops over `messages` on the next render and prints a notice with a class from the message tag.

**Say:** "Stored in the session, shown once on the next page by `base.html`."

**ArenaZ:** `{% for message in messages %}` in `base.html`.

---

### Q73. How does a form page show field errors?

**Detailed:** The shared partial `partials/form_fields.html` loops over `form`, prints a label, the widget, help text and each field error, and adds an error class to the wrapper.

**Say:** "One partial loops over the fields and prints labels, widgets and errors."

**ArenaZ:** included by `team_form.html`, `player_form.html`, `tournament_form.html`, `register.html`, `match_result.html`, `signup.html`, `login.html`.

---

### Q74. How is the bracket page structured in the template?

**Detailed:** The view groups matches by round into a list of dicts with a `label` ("Final", "Semifinal", "Quarterfinal", "Round of N"). The template loops rounds, then matches, printing teams, scores, winner and status classes.

**Say:** "The view groups matches by round with labels; the template nests two loops."

**ArenaZ:** `tournaments/views.py:245` (`bracket`), `templates/tournaments/bracket.html`.

---

### Q75. How are round labels computed?

**Detailed:** For each round index, `remaining = 2 ** (total_rounds - index)`. 2 → Final, 4 → Semifinal, 8 → Quarterfinal, otherwise "Round of N".

**Say:** "The remaining team count doubles per round: 2 is the final, 4 the semifinal, 8 the quarterfinal."

**ArenaZ:** the label loop in `bracket` view.

---

### Q76. How does the nav show the active page?

**Detailed:** It compares `request.path` with `{% if '/games' in request.path %}`, adding `is-active`. The Teams link excludes `/games` so two links are not active at once.

**Say:** "It tests the request path and adds an active class."

**ArenaZ:** `templates/partials/nav.html`.

---

### Q77. How does the mobile menu work without JavaScript?

**Detailed:** A hidden checkbox and a `<label for="nav-toggle">`. Clicking the label toggles the checkbox; CSS `:checked` rules then show the menu. Keyboard and screen readers still work because the checkbox is focusable.

**Say:** "A checkbox and a label; CSS `:checked` opens the menu."

**ArenaZ:** `templates/partials/nav.html`.

---

### Q78. What is `{% csrf_token %}` doing in each form?

**Detailed:** It prints a hidden field with a token tied to the session. The CSRF middleware compares it with the cookie on POST. Without it, the request is rejected with 403.

**Say:** "It proves the form came from this site, not from another site."

**ArenaZ:** present in every POST form, including the logout button.

---

### Q79. How would you add a page that lists a captain's teams?

**Detailed:** Add a view that filters `Team` by `request.user`, decorate with `@captain_required`, add a named URL, write a template extending `base.html`, and link it. No model change is needed.

**Say:** "A view with a filter and a decorator, a named URL, and a template."

**ArenaZ:** `captain_dashboard` already does this inside a larger page.

---

### Q80. What happens if a template prints an unknown variable?

**Detailed:** Nothing. Django prints an empty string and does not raise. This makes typos silent, so check the view's context first when output is missing.

**Say:** "It prints nothing, silently — so check the context keys."

**ArenaZ:** any missing key in a dashboard context.

---

## Group F — Algorithms and standings (81–92)

### Q81. Explain `next_power_of_two`.

**Detailed:** It starts at 1 and doubles until the value is reached or exceeded. For 5 it returns 8. The bracket needs a power-of-two number of slots.

**Say:** "Double until you reach the team count; five teams give eight slots."

**ArenaZ:** `tournaments/bracket.py:10`.

---

### Q82. What is a bye, and how is it created?

**Detailed:** A first-round match with one team and no opponent. The team is given as `team_a`, `winner=team_a`, `status='bye'`, then `advance_winner` moves it into round 2 immediately.

**Say:** "A free pass: a round-one match with one team, marked bye and advanced at once."

**ArenaZ:** the `bye_winners` loop in `generate_bracket`.

---

### Q83. Show the bracket maths for 5 teams.

**Detailed:** Slots 8, byes 3, rounds 3, round-1 matches 4 (3 byes + 1 real), round 2 has 2 matches, round 3 has 1 final. Total matches 7.

**Say:** "Five teams become eight slots with three byes, three rounds and seven matches."

**ArenaZ:** Chapter 06 has the full slot table.

---

### Q84. How does a winner move to the next match?

**Detailed:** `advance_winner` finds the highest round. If the match is in it, the winner becomes champion and the tournament completes. Otherwise it computes the next match number as `(match_number + 1) // 2` and puts the winner in `team_a` for odd match numbers, `team_b` for even. If both slots are filled, the next match becomes `ready`.

**Say:** "Halve the match number to find the next match; odd goes to slot A, even to slot B."

**ArenaZ:** `tournaments/bracket.py:17`.

---

### Q85. How are points calculated?

**Detailed:** Each completed match adds `score_a` to team A and `score_b` to team B. Byes add nothing because they are not completed matches with scores.

**Say:** "Points are the sum of a team's scores in completed matches."

**ArenaZ:** `earned_points` in `tournaments/standings.py:30`.

---

### Q86. How is placement decided?

**Detailed:** The champion is 1st. Otherwise the team's elimination round sets a band: `2 ** (highest_round - eliminated_round) + 1` is passed to `placement_band`, which maps 1 → Champion, 2 → Runner-up, 3–4, 5–8, 9–16, 17–32, else an ordinal.

**Say:** "Placement comes from the round you lost in, grouped into bands."

**ArenaZ:** `compute_standings` and `placement_band`.

---

### Q87. Why do semifinal losers share 3rd–4th?

**Detailed:** Both lose in the round before the final, so both get the same `placement_low`, and the function returns the band "3rd-4th". The project has no third-place match to separate them.

**Say:** "They lose in the same round, and there is no third-place match."

**ArenaZ:** `placement_band` returns `(3, 4, '3rd-4th')`.

---

### Q88. What is the sort key for final standings?

**Detailed:** `(placement_low or 99, -points, -wins, losses, name.lower())`. Placement first, then more points, then more wins, then fewer losses, then alphabetical.

**Say:** "Placement, points, wins, fewest losses, then name."

**ArenaZ:** the `if final:` branch in `compute_standings`.

---

### Q89. What is the sort key before the final?

**Detailed:** `(-points, -wins, losses, name.lower())`. No placement, because nobody is eliminated yet in a meaningful final sense — provisional standings rank by performance.

**Say:** "Points, wins, fewest losses, then name."

**ArenaZ:** the `else:` branch in `compute_standings`.

---

### Q90. How is a tie in a match resolved?

**Detailed:** If scores differ, the higher score wins. If equal, earlier match points decide. If still equal, the organizer must choose a tie-break winner, and a note is stored.

**Say:** "Score, then earlier points, then the organizer decides."

**ArenaZ:** `record_result` in `tournaments/bracket.py:108`.

---

### Q91. Why is `exclude_match` needed in `earned_points`?

**Detailed:** While resolving a tie, the match being recorded must not count its own score, otherwise the tie could resolve using the score just entered. `exclude_match=match.pk` removes it from the totals.

**Say:** "It removes the current match from the totals so the tie is judged on earlier matches only."

**ArenaZ:** `totals = earned_points(match.tournament, exclude_match=match.pk)`.

---

### Q92. Is the standings table stored?

**Detailed:** No. `compute_standings` runs on every request to the tournament page, bracket page and standings page. Nothing is cached or saved.

**Say:** "No, it is computed per request from completed matches."

**ArenaZ:** three calls in `tournaments/views.py`.

---

## Group G — Security, limits, design (93–105)

### Q93. How are passwords stored?

**Detailed:** As hashes produced by Django's password hasher (PBKDF2 with a salt). The plain password is never stored, and `check_password` compares hashes.

**Say:** "Django stores a salted hash, never the password."

**ArenaZ:** `UserCreationForm` and `AuthenticationForm` handle it; `accounts/test_passwords.py` checks the behaviour.

---

### Q94. What is CSRF, and how is it prevented?

**Detailed:** Cross-site request forgery: another site makes the browser send a state-changing request using the user's session. Django's middleware requires a token that only this site can place in the form.

**Say:** "Another site cannot forge a POST because it cannot read the token."

**ArenaZ:** `CsrfViewMiddleware` plus `{% csrf_token %}`.

---

### Q95. What is XSS, and is ArenaZ protected?

**Detailed:** Cross-site scripting: injecting script into a page. Django auto-escapes every template variable, and ArenaZ never uses `|safe` or `mark_safe`, so user text cannot become HTML.

**Say:** "Auto-escaping is on and no template uses `|safe`, so user text stays text."

**ArenaZ:** team and player names are printed with `{{ }}`.

---

### Q96. Is SQL injection possible?

**Detailed:** Not through the ORM: values are passed as parameters, not concatenated into SQL. ArenaZ contains no raw SQL and no `extra()` or `RawSQL`.

**Say:** "No raw SQL; the ORM parameterises every value."

**ArenaZ:** every query is a QuerySet call.

---

### Q97. How is object ownership enforced?

**Detailed:** Helper functions load the object and compare the owner id with `request.user.id`, raising `PermissionDenied` (403) otherwise. Superusers bypass the tournament checks.

**Say:** "Ownership helpers compare the owner id with the logged-in user and raise 403."

**ArenaZ:** `get_owned_team`, `get_owned_tournament`, `get_owned_registration`.

---

### Q98. What are the biggest security gaps?

**Detailed:** `DEBUG=True` exposes code and settings; the `SECRET_KEY` is in source; password validators are off; no `PROTECT` on deletes; the capacity check is not atomic; there is no HTTPS or secure-cookie configuration.

**Say:** "Debug on, key in source, weak password policy, no protect on deletes, no atomic capacity check."

**ArenaZ:** detailed in Chapter 11.

---

### Q99. Why is logout a POST?

**Detailed:** Logging out changes state. If it were a GET, another site could log the user out with an image tag. ArenaZ's logout view checks POST and redirects home either way.

**Say:** "A GET logout could be triggered by another site, so it requires POST."

**ArenaZ:** `logout_view` in `accounts/views.py:84`.

---

### Q100. Can a captain make themselves an organizer through signup?

**Detailed:** No. `SignupForm` has only `username` and `email`; the profile is created by the signal with role captain. A posted `role` field is ignored because the form does not declare it.

**Say:** "No, signup cannot set a role, and the signal always creates a captain."

**ArenaZ:** `accounts/forms.py`, `accounts/models.py:37`.

---

### Q101. What would break with two organizers editing one bracket?

**Detailed:** The last write wins. Two simultaneous result entries could both pass the status check and both advance a winner. `transaction.atomic()` keeps each write consistent but does not lock the row. A fix is `select_for_update()` or a status guard in the update.

**Say:** "Last write wins; there is no row lock, only a transaction."

**ArenaZ:** `record_result` reads then writes without a lock.

---

### Q102. Why no `PROTECT` on delete?

**Detailed:** The project relies on view-level guards, such as blocking team deletion while a registration is pending or approved. The admin can still delete a team in a live tournament, which would cascade into its matches.

**Say:** "Deletion is guarded in views, not in the database, so the admin can still delete live data."

**ArenaZ:** `team_delete` guard vs `on_delete=CASCADE`.

---

### Q103. Which parts are computed and which are stored?

**Detailed:** Stored: tournaments, registrations, matches, scores, winners, champion, statuses, roles, teams, players, games. Computed: standings, ranks, placements, points totals, counts, capacity percentage, round labels, artwork paths.

**Say:** "Results are stored; standings, placements and labels are computed."

**ArenaZ:** `standings.py` versus the `Match` model.

---

### Q104. What is the single-elimination limitation?

**Detailed:** One loss eliminates a team; there is no losers' bracket and no third-place match, so 3rd and 4th cannot be separated and a single bad match ends a team's event.

**Say:** "One loss ends the run; there is no second chance or third-place match."

**ArenaZ:** `generate_bracket` creates one tree only.

---

### Q105. If you had one month, what would you build next?

**Detailed:** Password reset and email verification; `PROTECT` on critical deletes; atomic capacity checks with `select_for_update`; a stored standings snapshot at completion; double elimination; filters and search; REST endpoints; deployment settings read from the environment.

**Say:** "Password reset, safer deletes, an atomic capacity check, stored final standings, then double elimination."

**ArenaZ:** each item maps to a real gap named in Chapter 11.
