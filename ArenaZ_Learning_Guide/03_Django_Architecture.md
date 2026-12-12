# ArenaZ - Django Architecture

This file teaches how Django works, using ArenaZ files only.

---

## 1. What Django is

Django is a web framework. A framework is a set of ready-made parts that solve common web problems.

Django gives you:

- a way to describe database tables in Python (models),
- a way to handle each URL (views),
- a template language for HTML,
- user accounts and login,
- forms with validation,
- a staff admin page,
- protection against common attacks (CSRF, clickjacking, SQL injection),
- a command-line tool.

You write the parts that are unique to ArenaZ. Django supplies the rest.

---

## 2. Project and application

**Project**: the whole site. It holds settings and the main URL list. Here: `config/`.

**Application** (app): one self-contained area of features. Here: `accounts/`, `teams/`, `tournaments/`.

Why several apps? Each app keeps its own models, views, urls, forms and tests. You can reason about one area without reading the other two. You could also reuse an app in another project.

An app is listed in `INSTALLED_APPS` in `config/settings.py`:

```python
INSTALLED_APPS = [
    ...
    'accounts',
    'teams',
    'tournaments',
]
```

Without that line Django would not load the app's models.

---

## 3. `manage.py`

`manage.py` is a thin wrapper. It sets `DJANGO_SETTINGS_MODULE` and passes your words to Django.

Commands you use:

| Command | What it does |
|---|---|
| `python manage.py check` | looks for configuration problems |
| `python manage.py runserver` | starts the development server on port 8000 |
| `python manage.py migrate` | applies database migrations |
| `python manage.py makemigrations` | writes new migration files from model changes |
| `python manage.py test` | runs the automated tests |
| `python manage.py shell` | opens a Python shell with Django loaded |
| `python manage.py createsuperuser` | creates a staff account |

---

## 4. `config/settings.py`

The settings file is read once at start. It answers these questions:

| Setting | ArenaZ value | Meaning |
|---|---|---|
| `SECRET_KEY` | a long literal string | used for signing cookies and tokens |
| `DEBUG` | `True` | show detailed error pages |
| `ALLOWED_HOSTS` | `[]` | in debug mode only localhost works |
| `INSTALLED_APPS` | 9 entries | which apps load |
| `MIDDLEWARE` | 7 entries | which layers wrap every request |
| `ROOT_URLCONF` | `'config.urls'` | the main URL table |
| `TEMPLATES` | one engine, `DIRS=[BASE_DIR/'templates']` | where HTML lives |
| `DATABASES` | SQLite, `BASE_DIR/'db.sqlite3'` | where data lives |
| `AUTH_PASSWORD_VALIDATORS` | `[]` | no password strength rules |
| `LANGUAGE_CODE` | `'en-us'` | language |
| `TIME_ZONE` | `'UTC'` | stored time zone |
| `USE_TZ` | `True` | store dates in UTC |
| `STATIC_URL` | `'static/'` | URL prefix for CSS and images |
| `STATICFILES_DIRS` | `[BASE_DIR/'static']` | real folder for static files |
| `DEFAULT_AUTO_FIELD` | `BigAutoField` | default primary key type |
| `LOGIN_URL` | `'login'` | where `@login_required` sends strangers |
| `LOGIN_REDIRECT_URL` | `'dashboard'` | default after login |
| `LOGOUT_REDIRECT_URL` | `'home'` | default after logout |

---

## 5. `urls.py`: the address book

`config/urls.py`:

```python
urlpatterns = [
    path('admin/', admin.site.urls),
    path('teams/', include('teams.urls')),
    path('tournaments/', include('tournaments.urls')),
    path('', include('accounts.urls')),
]
```

- `path('teams/', include('teams.urls'))` sends every address that starts with `teams/` to the teams app.
- The last line has an empty prefix, so it catches the site root and the account pages.

Django reads `urlpatterns` from top to bottom and stops at the first match. That is why specific routes must come before number routes.

Every route has a `name`. Examples: `home`, `game_list`, `team_detail`, `tournament_detail`, `bracket`, `standings`, `champion_archive`.

A name is used in two places:

- Python: `redirect('bracket', pk=tournament.pk)`
- Template: `{% url 'bracket' tournament.pk %}`

Using names means you can change a path in one file without breaking links.

URL converters used here:

- `<int:pk>` accepts digits only and passes an integer.
- The empty string `''` matches the app root.

---

## 6. `views.py`: the brain

A view is a Python function that receives a `request` and returns a response.

The smallest real view, `tournament_list` at `tournaments/views.py:15`:

```python
def tournament_list(request):
    tournaments = Tournament.objects.select_related('game', 'champion').all()
    return render(request, 'tournaments/tournament_list.html', {'tournaments': tournaments})
```

Three jobs happen in three lines:

1. read data,
2. choose a template,
3. give the template a dictionary (called the **context**).

Views in ArenaZ are **function-based views**. Django also supports class-based views, but ArenaZ does not use them.

---

## 7. `models.py`: the data

A model is a Python class that maps to one database table.

```python
class Game(models.Model):
    name = models.CharField(max_length=100, unique=True)
    team_size = models.PositiveIntegerField(default=5)
```

Django turns this into:

```sql
CREATE TABLE "teams_game" (
    "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    "name" varchar(100) NOT NULL UNIQUE,
    "team_size" integer unsigned NOT NULL CHECK ("team_size" >= 0)
);
```

The table name is `appname_modelname` in lowercase.

A model class is also the tool you use to query:

```python
Game.objects.all()
Game.objects.get(pk=3)
Game.objects.filter(team_size=5)
```

`objects` is the **manager**. It is created by Django.

---

## 8. `forms.py`: input and checking

A form has three duties:

1. draw the HTML inputs,
2. check the values,
3. hand clean values to the view.

Two kinds are used:

- `forms.ModelForm` for `Team`, `Player`, `Tournament`. It reads the model fields and can save directly.
- `forms.Form` for `RegistrationForm` and `MatchResultForm`. They do not save a row by themselves.

The checking order is fixed:

1. field type check (is it an integer?),
2. field validators (`min_value=0`),
3. field clean method (`clean_email`, `clean_maximum_teams`),
4. form clean method (`clean`).

Every error is stored on the form. `form.is_valid()` returns `False`, and the template prints `form.non_field_errors` and `field.errors`.

---

## 9. `admin.py`: the staff page

`/admin/` is built by Django. You register models so staff can edit rows.

```python
@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    list_display = ('name', 'team_size')
    search_fields = ('name',)
```

`list_display` chooses columns, `search_fields` adds a search box, `list_filter` adds a side filter, `inlines` edits child rows inside the parent page.

The public site does not depend on the admin. The admin is a second way to reach the same tables.

---

## 10. Migrations

The database schema is built from migration files, not from models directly.

Workflow:

```
change models.py
    → python manage.py makemigrations   (writes a new file)
    → python manage.py migrate          (runs the SQL)
```

`migrate` records each applied migration in the `django_migrations` table. On the next run it skips them.

ArenaZ has seven migrations:

- `accounts/0001_initial`
- `teams/0001_initial`, `0002_seed_games`, `0003_seed_valorant`, `0004_add_esports_games`
- `tournaments/0001_initial`, `0002_registration_closed_and_tiebreak`

---

## 11. Templates

A template is HTML with placeholders.

```html
{% extends 'base.html' %}
{% block content %}
  <h1>{{ tournament.name }}</h1>
{% endblock %}
```

- `{% extends %}` declares a parent.
- `{% block %}` marks a replaceable area.
- `{{ value }}` prints a value.
- `{% for %}` and `{% if %}` add logic.

Django looks for templates in `templates/` because of `TEMPLATES['DIRS']`, and also inside each app's `templates/` folder because of `APP_DIRS = True`.

ArenaZ keeps all templates in the top-level folder. That is why the paths are long, such as `'tournaments/standings.html'`.

---

## 12. Static files

Static files are CSS, fonts and images. They do not change per request.

`base.html` loads them with `{% static %}`:

```html
<link rel="stylesheet" href="{% static 'css/base.css' %}">
<img src="{% static 'images/branding/logo.png' %}" alt="ArenaZ">
```

In development, Django serves them from `STATICFILES_DIRS` when `DEBUG = True` and `django.contrib.staticfiles` is installed.

---

## 13. Middleware

Middleware is code that runs around every request and response. The order in `settings.py` is the order in.

ArenaZ uses:

| Middleware | Job |
|---|---|
| `SecurityMiddleware` | adds security headers |
| `SessionMiddleware` | loads the session from the cookie |
| `CommonMiddleware` | small common rules such as APPEND_SLASH |
| `CsrfViewMiddleware` | checks the CSRF token on POST |
| `AuthenticationMiddleware` | puts `request.user` on the request |
| `MessageMiddleware` | makes `messages` work across redirects |
| `XFrameOptionsMiddleware` | blocks your page inside another page's frame |

Why order matters: `AuthenticationMiddleware` needs the session, so `SessionMiddleware` must run first.

---

## 14. Authentication and sessions

**Authentication** answers "who are you?". **Authorization** answers "what may you do?".

ArenaZ uses Django's built-in `User` model. It stores `username`, `email`, `password` (as a hash) and `is_superuser`.

Login flow in `accounts/views.py`:

```python
form = AuthenticationForm(request, data=request.POST or None)
if request.method == 'POST' and form.is_valid():
    login(request, form.get_user())
```

`login()` writes the user id into the session. The session id goes into a cookie. On the next request, `SessionMiddleware` reads the cookie and `AuthenticationMiddleware` loads `request.user`.

The password itself is never stored. `UserCreationForm.save()` calls `set_password()`, which hashes the password. ArenaZ uses no custom hashing.

Logout:

```python
if request.method == 'POST':
    logout(request)
```

`logout()` clears the session data.

**Authorization** in ArenaZ is the profile role:

- `is_organizer()` in `accounts/models.py:22`
- `is_captain()` in `accounts/models.py:30`
- the decorators in `accounts/decorators.py`

---

## 15. CSRF protection

CSRF means Cross-Site Request Forgery. A different website tries to make your browser send a POST to ArenaZ while you are logged in.

Django's answer is a token:

- the server puts a secret token in the form,
- the browser sends it back on POST,
- `CsrfViewMiddleware` rejects the request if the token is missing or wrong.

Every POST form in ArenaZ has `{% csrf_token %}`. Examples:

- login and signup,
- logout in the nav,
- approve and reject,
- open and close registration,
- generate bracket,
- save result,
- delete team and player.

If you write a new POST form without the token, you get HTTP 403.

---

## 16. Decorators and permission checks

Three layers protect a page:

1. **`@login_required`** - a stranger is redirected to the login page.
2. **`@organizer_required` / `@captain_required`** - the wrong role gets HTTP 403.
3. **Ownership helper** - `get_owned_team`, `get_owned_tournament`, `get_owned_registration` check the actual row.

All three are needed. A captain is allowed to use team pages, but must not edit another captain's team. The ownership helper catches that case.

---

## 17. Model - View - Template (MTV)

Django calls its pattern **MTV**:

| Letter | Part | ArenaZ example |
|---|---|---|
| M | Model | `Tournament` in `tournaments/models.py` |
| T | Template | `templates/tournaments/standings.html` |
| V | View | `standings()` in `tournaments/views.py` |

The view is the middle. It reads models and gives data to a template.

Django's own name for a view is "controller" in other frameworks. Do not let the names confuse you.

---

## 18. One request, step by step

Take the standings page, `GET /tournaments/13/standings/`:

```
1. Browser sends GET /tournaments/13/standings/
2. SecurityMiddleware, SessionMiddleware, CommonMiddleware, CsrfViewMiddleware,
   AuthenticationMiddleware, MessageMiddleware, XFrameOptionsMiddleware run
3. config/urls.py matches 'tournaments/' and hands the rest to tournaments.urls
4. tournaments/urls.py matches '<int:pk>/standings/' with pk=13
5. views.standings(request, pk=13) runs
6. get_object_or_404(Tournament.objects.select_related('game', 'champion'), pk=13)
7. compute_standings(tournament) reads matches, registrations and teams
8. render(request, 'tournaments/standings.html', context)
9. the template engine replaces {{ }} and runs {% %}
10. templates/base.html wraps the page with nav and footer
11. Django builds an HttpResponse with the HTML
12. middleware runs again on the way out
13. the browser paints the page
```

A POST adds two things: the CSRF check, and the form validation inside the view.

---

## 19. An important Django habit in ArenaZ

Views do not contain big algorithms. The hard work lives in separate modules:

- `tournaments/bracket.py`
- `tournaments/standings.py`

The view only:

1. checks the request,
2. calls the module,
3. catches `ValueError`,
4. shows a message,
5. redirects or renders.

This is called **separation of concerns**. It makes the logic testable without a browser, which is exactly what `tournaments/test_standings.py` and `test_rules.py` do.

---

## 20. Concept clinic: URL resolution

### 1. Topic name

URL resolution: turning a path into a view call.

### 2. What it means

When a request arrives, Django reads the path (without the domain) and compares it with an ordered list of patterns. The first pattern that matches decides the view and captures values.

### 3. Why it exists

Views need a fixed name to call. Hard-coding paths inside views would make every link fragile. A central ordered table keeps routing visible in one place per app.

### 4. Beginner explanation

Think of a building directory. You read the floor and room number, then go to that room. Django reads the path and goes to the matching function.

### 5. Syntax

```python
path('games/<int:pk>/', views.game_detail, name='game_detail')
path('', include('accounts.urls'))
path('admin/', admin.site.urls)
```

### 6. Each part

| Part | Meaning |
|---|---|
| `path(` | one route |
| `'games/<int:pk>/'` | the literal text plus one **converter** |
| `<int:pk>` | capture an integer, pass it as the keyword `pk` |
| `views.game_detail` | the function to call (not called yet) |
| `name='game_detail'` | the route's name for `{% url %}` and `redirect()` |
| `include(...)` | mount another module's patterns under this prefix |

Converters available: `str` (default, any text without `/`), `int`, `slug`, `uuid`, `path` (allows `/`).

### 7. Small independent example

Additional example, not from ArenaZ:

```python
urlpatterns = [
    path('posts/', views.post_list, name='post_list'),
    path('posts/<int:year>/', views.post_year, name='post_year'),
    path('posts/<slug:slug>/', views.post_detail, name='post_detail'),
]
```

`/posts/2024/` goes to `post_year` with `year=2024`; `/posts/hello-world/` goes to `post_detail` with `slug='hello-world'`.

### 8. The ArenaZ example

```python
path('<int:pk>/bracket/generate/', views.generate_tournament_bracket, name='generate_bracket'),
```

```python
path('<int:pk>/bracket/', views.bracket, name='bracket'),
```

### 9. Line by line

1. Prefix from `config/urls.py`: `tournaments/`.
2. Then `<int:pk>` captures digits. `/tournaments/3/bracket/` gives `pk=3`.
3. Then the literal `bracket/`.
4. The view is called as `bracket(request, pk=3)`.

The generate route is longer and more specific, but it is written lower in the file than `'<int:pk>/'`. It still works because `'<int:pk>/'` only matches a path with nothing after the number.

### 10. Expected behaviour

| Path | Result |
|---|---|
| `/tournaments/3/bracket/` | `bracket`, pk=3 |
| `/tournaments/3/bracket/generate/` | `generate_tournament_bracket`, pk=3 |
| `/tournaments/abc/bracket/` | 404, `abc` is not an int |
| `/tournaments/3/standings/` | `standings`, pk=3 |
| `/tournaments/999/` | `get_object_or_404` → 404 |

### 11. Where it is used in ArenaZ

Four URL files, 33 patterns including `/admin/`. Chapter 20, Card 5 lists them all with names.

### 12. Common mistakes

| Mistake | Symptom |
|---|---|
| fixed route after `<int:pk>` | fixed route never reached if it looks numeric |
| two routes with the same name | `{% url %}` picks the last one registered |
| missing trailing slash | 404 unless `APPEND_SLASH` redirects |
| wrong arity in `{% url %}` | `NoReverseMatch` |
| forgetting `include` | the app's routes are invisible |

### 13. Related concepts

`reverse('name', args=[...])` builds a path in Python; `{% url %}` does the same in templates; `request.path` is the incoming path.

### 14. Revision points

- Patterns are tried in order, first match wins.
- `<int:pk>` both matches digits and captures the value.
- Names decouple links from paths.
- `include` mounts a whole app.

### 15. Practice

1. What pk does `/teams/players/12/edit/` capture, and which view runs?
2. Why does `'create/'` come before `'<int:pk>/'` in `teams/urls.py`?
3. Write the `path()` for a new route `/tournaments/<pk>/audit/` named `audit`.

### 16. Answers

1. `pk=12`, `player_edit`.
2. `create` is not an integer, so `<int:pk>` would not match it anyway; the order keeps the list readable and prevents surprises if the converter changes.
3. `path('<int:pk>/audit/', views.audit, name='audit'),` — placed above `'<int:pk>/'` is safest.

---

## 21. Concept clinic: middleware

### 1. Topic name

Middleware: code that wraps every request and response.

### 2. What it means

A list of small classes. Each one can inspect or change the request on the way in, and the response on the way out.

### 3. Why it exists

Cross-cutting concerns — sessions, authentication, CSRF, messages — must apply to every view. Putting them in middleware avoids repeating code in 32 views.

### 4. Beginner explanation

A row of security checks at an airport. Everyone passes through them in the same order, and the order matters.

### 5. Syntax

```python
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    ...
]
```

### 6. Each part

| Middleware in ArenaZ | Job |
|---|---|
| `SecurityMiddleware` | security headers such as `X-Content-Type-Options` |
| `SessionMiddleware` | loads the session from the cookie |
| `CommonMiddleware` | redirects, `APPEND_SLASH`, `Content-Length` |
| `CsrfViewMiddleware` | checks the CSRF token on unsafe methods |
| `AuthenticationMiddleware` | sets `request.user` from the session |
| `MessageMiddleware` | makes `messages` work |
| `XFrameOptionsMiddleware` | blocks framing (clickjacking) |

### 7. Small independent example

Additional example, not from ArenaZ:

```python
class RequestTimerMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        import time
        start = time.time()
        response = self.get_response(request)
        response['X-Duration'] = f'{time.time() - start:.3f}s'
        return response
```

### 8. The ArenaZ example

ArenaZ adds no middleware of its own; it uses Django's default seven. The effect you can see is `request.user` inside every view and template, and `messages` after a redirect.

### 9. Line by line

1. Request enters at the top of the list.
2. `SessionMiddleware` gives `request.session`.
3. `AuthenticationMiddleware` reads `session['_auth_user_id']` and sets `request.user`.
4. The view runs.
5. Response passes back out through the same layers in reverse.

### 10. Expected behaviour

Remove `SessionMiddleware` and every login breaks with `ImproperlyConfigured`. Put `AuthenticationMiddleware` before it and `request.user` is always anonymous.

### 11. Where it is used in ArenaZ

`config/settings.py`, `MIDDLEWARE`. Chapter 11 relies on `CsrfViewMiddleware` and `XFrameOptionsMiddleware`.

### 12. Common mistakes

| Mistake | Effect |
|---|---|
| reordering the list without reason | auth or CSRF silently stops working |
| writing a heavy middleware | slows every request |
| changing `request.user` there | surprising and hard to debug |

### 13. Related concepts

Decorators work per view; middleware works for every view. Use a decorator for a role check, middleware for something global.

### 14. Revision points

- Seven middlewares, fixed order.
- In on the way down, out on the way up.
- Sessions before authentication.
- CSRF rejects unsafe requests without a token.

### 15. Practice

1. Which middleware makes `request.user` available?
2. Which one rejects a POST without a token?
3. Why must `SessionMiddleware` precede `MessageMiddleware`?

### 16. Answers

1. `AuthenticationMiddleware`.
2. `CsrfViewMiddleware`.
3. Messages are stored in the session, so the session must be loaded first.
