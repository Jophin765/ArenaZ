# 21 — Technical Glossary

Every technical word used in this book, in alphabetical order.
Each entry gives: **what it is**, and **where ArenaZ uses it** or how it relates.

---

### A

**admin site (`/admin/`)**
A ready-made Django interface for staff to view and edit database records. ArenaZ uses it to create organizers and to inspect data: `accounts/admin.py`, `teams/admin.py`, `tournaments/admin.py`.

**app (Django application)**
A folder that groups one area of features: models, views, URLs, forms, tests. ArenaZ has three: `accounts`, `teams`, `tournaments`. Not the same as a mobile "app".

**app config (`AppConfig`)**
The class in `apps.py` that describes an app to Django. It sets `default_auto_field`, so new models get a `BigAutoField` primary key.

**`ALLOWED_HOSTS`**
A settings list of host names Django will answer for. In ArenaZ `ALLOWED_HOSTS = []`, so only localhost works while `DEBUG = True`.

**`arg` / `args` / `kwargs`**
`args` is a tuple of extra positional arguments; `kwargs` is a dictionary of extra keyword arguments. `*args` and `**kwargs` collect them. Seen in `accounts/decorators.py` and in Django signals.

**attribute**
A value stored on an object and read with a dot: `team.name`, `match.round_number`. In Django, a database field becomes an attribute of the model instance.

**authentication**
Proving who a user is (login). ArenaZ uses `django.contrib.auth` views wrapped in its own `login_view` and `logout_view`.

**authorisation (permission)**
Deciding what an identified user may do. ArenaZ uses the `Profile` role plus the `organizer_required` and `captain_required` decorators.

**`auto_now_add`**
A field option that stores the date and time when a row is first created. Used by `Tournament.created_at`, `Team.created_at`, `Registration.registered_at`.

---

### B

**`BigAutoField`**
Django's default integer primary key type, 64-bit. Set by `DEFAULT_AUTO_FIELD` and by each app's `AppConfig`.

**bracket**
The tree of matches in a knockout tournament. In ArenaZ it is a set of `Match` rows, not one stored picture.

**bye**
A first-round slot where a team has no opponent and moves on automatically. Stored as a `Match` with `status='bye'`, `winner=team_a`, `team_b=None`.

**`blank=True`**
A field option that allows an empty value in a **form**. Different from `null=True`, which allows `NULL` in the **database**.

---

### C

**captain**
The user who owns a team. Stored as `Team.captain` pointing at a `User`. Role constant `Profile.CAPTAIN`.

**`CASCADE`**
An `on_delete` rule: deleting the parent row also deletes the child rows. Used by every foreign key in ArenaZ except `Tournament.champion` and `Match.team_a/team_b/winner`, which use `SET_NULL`.

**`CharField`**
A database text column with a maximum length: `models.CharField(max_length=150)`.

**champion**
The team that won a completed tournament. `Tournament.champion` is a nullable foreign key to `Team` with `on_delete=SET_NULL`.

**class**
A blueprint for objects: fields plus methods. Every Django model is a class, e.g. `class Team(models.Model):`.

**`cleaned_data`**
The dictionary of validated values produced after `form.is_valid()` runs. Views read scores and the team from it.

**constraint**
A database rule that must always hold. ArenaZ uses `UniqueConstraint` three times: one registration per team per tournament, one team name per game, one player name per team, and one match position per tournament.

**context**
The dictionary a view passes to a template. Example keys: `{'tournament': ..., 'standings': ...}`.

**context processor**
A function that adds variables to every template render. ArenaZ enables `request`, `auth` (gives `user`) and `messages`.

**CSRF (Cross-Site Request Forgery)**
An attack where another site makes your browser send a state-changing request. Django's `CsrfViewMiddleware` requires a token; templates use `{% csrf_token %}` inside every POST form.

**CSS (Cascading Style Sheets)**
The language that styles HTML. ArenaZ splits it into six files loaded in a fixed order.

**CSS variable (custom property)**
A named value reused across a stylesheet: `--ink`, `--line`. Declared in `:root` in `static/css/base.css`.

**QuerySet**
A lazy list of database rows described by a query. It runs when you iterate it, call `len()`, `list()`, `count()`, or use it in a template loop.

---

### D

**database**
An organised store of data. ArenaZ uses SQLite, one file: `db.sqlite3`.

**decorator**
A function that wraps another function to add behaviour. `@login_required`, `@organizer_required`, `@captain_required` are decorators. Written with `@` above a `def`.

**`DEBUG`**
A settings flag. `True` shows detailed error pages and serves static files in development. ArenaZ has `DEBUG = True`.

**`default`**
A field option giving a value when none is supplied: `status = models.CharField(..., default=DRAFT)`.

**`DEFAULT_AUTO_FIELD`**
A settings entry that picks the primary-key type for models that do not declare one.

**dictionary (`dict`)**
A collection of key → value pairs: `{'team': team, 'points': 0}`. Written with braces.

**Django**
A web framework in Python that provides URL routing, an ORM, templates, authentication, forms and an admin site.

**Django template language**
The syntax inside `.html` files: `{{ variable }}`, `{% tag %}`, `{{ value|filter }}`.

---

### E

**`extends` / `block`**
Template inheritance. A child template starts with `{% extends 'base.html' %}` and fills `{% block content %}`. ArenaZ uses this on every page except the partials.

**expression**
A piece of code that produces a value: `score_a + score_b`, `2 ** round_number`, `name.strip().lower()`.

---

### F

**field**
One column of a database table, declared as a class attribute on a model: `name = models.CharField(max_length=150)`.

**`filter()`**
A QuerySet method that keeps only rows matching conditions: `Match.objects.filter(status=Match.READY)`. Returns a QuerySet, possibly empty.

**`ForeignKey`**
A field that links a row to one row of another table (many-to-one). `Team.game` points at `Game`.

**form (Django form)**
A class that builds HTML inputs, validates input and cleans data. ArenaZ has `SignupForm`, `TeamForm`, `PlayerForm`, `TournamentForm`, `RegistrationForm`, `MatchResultForm`.

**`Form` vs `ModelForm`**
`Form` is written by hand (`MatchResultForm`). `ModelForm` is built from a model and can save directly (`TeamForm`).

**function**
A named block of code that takes inputs and returns a value: `def next_power_of_two(value):`.

**function-based view (FBV)**
A view written as a plain Python function. All ArenaZ views are FBVs. (Django also allows class-based views; ArenaZ uses none.)

---

### G

**`get()`**
A QuerySet method that returns **one** row. It raises `DoesNotExist` if there is no match and `MultipleObjectsReturned` if there is more than one. Used in `advance_winner`.

**`get_object_or_404()`**
A Django shortcut: fetch one object by primary key, or raise HTTP 404. Used in almost every detail view.

**`GET` vs `POST`**
Two HTTP methods. `GET` asks for a page and puts data in the URL. `POST` sends data in the request body and is used for changes. ArenaZ checks `request.method == 'POST'` before writing.

---

### H

**HTTP**
The protocol browsers and servers use. A request has a method, a path, headers and an optional body. A response has a status code and a body.

**HTTP status codes used in ArenaZ**
`200` OK, `302` redirect (after a successful POST), `403` Forbidden (`PermissionDenied`), `404` Not Found (`get_object_or_404`), `500` server error.

**HTML**
The language that describes page structure: elements, attributes, text.

---

### I

**`include()`**
Two meanings. In URLs: `path('teams/', include('teams.urls'))` mounts a sub-list. In templates: `{% include 'partials/nav.html' %}` inserts another template.

**instance**
One object built from a class: `team` is an instance of `Team`. A row loaded from the database becomes an instance.

**`is_authenticated`**
A `User` attribute: `True` for a logged-in user, `False` for `AnonymousUser`.

**`is_superuser`**
A `User` flag giving full admin rights. In ArenaZ it also bypasses ownership checks for tournaments.

---

### J

**`JOIN`**
An SQL operation that combines rows of two tables by a key. Django makes joins when you follow a foreign key in a query, e.g. `team__captain=request.user`.

---

### L

**`login_required`**
A Django decorator that sends anonymous users to `LOGIN_URL` (`'login'`) with a `?next=` parameter.

**`LOGIN_URL`, `LOGIN_REDIRECT_URL`, `LOGOUT_REDIRECT_URL`**
Settings naming the URL patterns used by Django's auth helpers. ArenaZ sets them to `'login'`, `'dashboard'`, `'home'`.

---

### M

**many-to-many**
A relationship where each side can have many of the other. ArenaZ has **no** `ManyToManyField`; `Registration` is a manual join table with extra data (`status`, `registered_at`).

**migration**
A Python file that records one structural change to the database. ArenaZ has `accounts/migrations/0001_initial.py`, four in `teams` (one initial plus three data migrations) and two in `tournaments`.

**model**
A Python class that maps to one database table. `Tournament`, `Registration`, `Match`, `Game`, `Team`, `Player`, `Profile`.

**model instance method**
A method defined on a model, called on one row: `team.is_eligible()`.

**model property**
A method marked `@property`, read like an attribute: `tournament.approved_count`, `game.art`.

**MTV**
Django's pattern: **M**odel (data), **T**emplate (presentation), **V**iew (logic). Similar to MVC.

**middleware**
Code that runs on every request and response, in a fixed order. ArenaZ keeps Django's default seven.

---

### N

**`null=True`**
A field option that allows `NULL` in the database. Used by `Tournament.champion` and the nullable `Match` team fields.

---

### O

**object**
A value built from a class, with its own data. In Django, an object usually means one database row.

**one-to-one**
A relationship where each side has at most one partner. `Profile.user` is a `OneToOneField` to `User`.

**ORM (Object-Relational Mapper)**
The layer that turns Python calls such as `Team.objects.filter(...)` into SQL and turns rows back into objects.

**organizer**
The user who runs a tournament. Stored as `Tournament.organizer` (a `User`) and as role `Profile.ORGANIZER`.

---

### P

**`path()`**
The function that adds one URL pattern: `path('games/<int:pk>/', views.game_detail, name='game_detail')`.

**`pk`**
Short for primary key, the unique id of a row. Used in URLs as `<int:pk>`.

**`PermissionDenied`**
A Django exception that produces HTTP 403. Raised by ArenaZ when a captain edits another captain's team.

**`PositiveIntegerField`**
An integer field that rejects negative values at the database level. Used for scores, round numbers, team size.

**`prefetch_related()` / `select_related()`**
Query optimisers. `select_related` does a SQL join for foreign keys; `prefetch_related` runs a second query for many-rows relations. ArenaZ uses both.

**project (Django project)**
The container of settings and the root URL list: `config/`.

**property**
See model property.

**pseudocode**
Plain-language steps that describe an algorithm before it is written in a real language. Chapter 06 uses it.

---

### Q

**query**
A request for data from the database. In Django you write it with QuerySet methods.

**QuerySet**
See Chapter 04 for the full explanation. Key facts: it is lazy, it is chainable, and it is not a list.

---

### R

**`redirect()`**
Returns an HTTP 302 to another URL or view name: `redirect('dashboard')`, `redirect('team_detail', pk=team.pk)`.

**`related_name`**
The reverse accessor for a foreign key. With `Team.game` and `related_name='teams'`, you write `game.teams.all()`.

**`render()`**
Builds a response from a template and a context: `render(request, 'home.html', {...})`.

**request object**
The `HttpRequest` passed to every view. Carries `method`, `GET`, `POST`, `user`, `path`, `META`.

**role**
The user's kind: `captain` or `organizer`. Stored in `Profile.role`.

**route / URL pattern**
The rule that maps a path to a view. `'<int:pk>/bracket/'` is a route with one captured integer.

---

### S

**`save(update_fields=[...])`**
Saves only the named columns. Used to avoid rewriting a whole row, e.g. `tournament.save(update_fields=['status'])`.

**`SECRET_KEY`**
The key Django uses to sign sessions, messages and password-reset tokens. ArenaZ writes it directly in `config/settings.py`.

**`select_related`**
See prefetch/select.

**serializer**
A tool that converts objects to JSON or another format. ArenaZ uses **no** serializer; it renders HTML templates.

**session**
Server-side storage tied to a browser cookie. Keeps a user logged in between requests.

**settings module**
`config/settings.py`, named by `DJANGO_SETTINGS_MODULE` in `manage.py` and `wsgi.py`.

**signal**
A Django event hook. `post_save` on `User` creates a `Profile` (`accounts/models.py:37`).

**single elimination**
A bracket where one loss removes a team.

**slug**
A URL-friendly string. ArenaZ does not use slugs; it uses integer `pk` values.

**SQL (Structured Query Language)**
The language databases understand. Django writes it for you; Chapter 17 teaches you to read it.

**SQLite**
A file-based relational database. ArenaZ stores everything in `db.sqlite3`.

**`static files`**
CSS, fonts and images served as-is. ArenaZ keeps them in `static/` and loads them with `{% static %}`.

**`STATIC_URL`, `STATICFILES_DIRS`**
Settings that tell Django where static files are and what URL prefix to use (`'static/'`).

---

### T

**table**
A set of rows with the same columns. One model = one table, e.g. `tournaments_match`.

**template**
An HTML file with Django placeholders. ArenaZ keeps all templates in `templates/`.

**`TestCase`**
Django's test class. ArenaZ's 99 tests use it; each test runs in a transaction that is rolled back.

**`transaction.atomic()`**
A block that either fully succeeds or fully rolls back. Used in `generate_bracket` and `record_result`.

**tuple**
An ordered, unchangeable collection: `(team_a, team_b)`. `GAME_ORDER` is a list; the pairs in `generate_bracket` are tuples.

---

### U

**URLconf**
A module holding `urlpatterns`. ArenaZ has four: `config/urls.py`, `accounts/urls.py`, `teams/urls.py`, `tournaments/urls.py`.

**`User`**
Django's built-in account model: username, password hash, email, `is_staff`, `is_superuser`.

**`update_fields`**
See `save(update_fields=...)`.

---

### V

**view**
A function that takes a request and returns a response. ArenaZ has 32 view functions across three apps.

**`verbose_name`**
A human label for a field. ArenaZ relies on Django's automatic labels; it does not set `verbose_name` anywhere.

---

### W

**WCAG / accessibility**
Guidelines for usable pages. ArenaZ adds `aria-label`, `scope="col"`, a skip link and visible focus styles, but has no automated accessibility test.

**WSGI**
The standard interface between a Python web app and a web server. `config/wsgi.py` exposes `application`; `runserver` also uses it.

---

### X

**`XFrameOptionsMiddleware`**
Blocks your site from being embedded in another site's frame (clickjacking defence). Enabled in ArenaZ.

---

### Z

**`__str__`**
The method that decides how an object prints. `Team.__str__` returns `self.name`, which is why the admin and `{{ team }}` show a readable name.

**`__init__`**
The constructor, run when an object is created. Custom forms use it to accept extra arguments such as `team=` or `match=`.

---

## Quick lookup: word → chapter

| If you want to understand… | Go to |
|---|---|
| Python syntax | 02, 15 |
| ORM and QuerySets | 04, 10 |
| SQL | 17 |
| Templates | 07, 16 |
| CSS | 08 |
| URLs and views | 03, 09 |
| Bracket and standings maths | 06 |
| Security | 11 |
| Errors | 18 |
| Viva answers | 12 |
