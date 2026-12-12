# 18 — Debugging and Error Handling

**Purpose:** find out why something broke, and fix the cause — without guessing.
**Rule for this chapter:** read the error message. It almost always names the file, the line and the reason.

---

## 1. The four tools you already have

| Tool | Command | What it tells you | Changes anything? |
|---|---|---|---|
| system check | `manage.py check` | configuration errors, missing settings, bad model fields | no |
| server output | `manage.py runserver` | every request, every traceback, every 500 | no |
| Django error page | open the broken URL with `DEBUG=True` | full traceback, local variables, settings, SQL | no |
| shell | `manage.py shell` | test a query or a function by hand | only what you type |

Run them from the project folder with the project's Python:

```bash
cd /c/ArenaZ
./env/Scripts/python.exe manage.py check
./env/Scripts/python.exe manage.py runserver
```

Expected healthy check output:

```
System check identified no issues (0 silenced).
```

Anything else names the app and the problem.

---

## 2. Reading a Python traceback

A traceback is read **from the bottom up**.

```
Traceback (most recent call last):
  File "C:\ArenaZ\tournaments\views.py", line 258, in bracket
    'standings': compute_standings(tournament),
  File "C:\ArenaZ\tournaments\standings.py", line 63, in compute_standings
    rows[match.team_a_id]['points'] += match.score_a or 0
KeyError: 12
```

1. **Last line** = the error type and message: `KeyError: 12`.
2. The line above it = the exact file and line where it happened: `standings.py`, line 63.
3. Look at the code on that line.
4. Go up one frame: who called this? `views.py:258`.
5. Repeat until you reach the view — that is the request that failed.

### 2.1 The error types you will meet most

| Error | Plain meaning | Typical cause in ArenaZ |
|---|---|---|
| `ModuleNotFoundError` | Python cannot find a file or package | wrong folder, missing `__init__.py`, app not in `INSTALLED_APPS` |
| `ImportError` | the module exists, the name inside does not | typo in a class or function name |
| `NameError` | a name is used before it exists | missing import, misspelled variable |
| `AttributeError` | the object has no such attribute | `None.name` — the object is `None` |
| `TypeError` | wrong number or kind of arguments | calling a function without `request`, comparing `str` with `int` |
| `ValueError` | right type, impossible value | ArenaZ's own rule errors |
| `KeyError` | dictionary has no such key | reading `rows[id]` for a team that was never added |
| `IndexError` | list position does not exist | `teams[0]` on an empty list |
| `DoesNotExist` | `get()` found no row | wrong pk |
| `MultipleObjectsReturned` | `get()` found more than one row | query not specific enough |
| `IntegrityError` | the database rejected the write | duplicate row against a unique constraint, `NOT NULL` violation |
| `TemplateDoesNotExist` | the template path is wrong | typo, or file outside `templates/` |
| `NoReverseMatch` | `{% url %}` name or arguments are wrong | missing `pk`, renamed route |
| `TemplateSyntaxError` | a template tag is malformed | unclosed `{% if %}`, parentheses in `if` |
| `PermissionDenied` | HTTP 403 raised on purpose | captain editing another captain's team |
| `Http404` | HTTP 404 raised on purpose | `get_object_or_404` found nothing |

### 2.2 The Django error page (`DEBUG=True`)

Sections, in order:

1. **Exception type and message** at the top.
2. **Traceback** — click any frame to see the local variables at that moment.
3. **Local variables** — often the fastest clue: is `tournament` actually the object you think?
4. **Django version and URLs**.
5. **Settings** — the module and all values.
6. **Request information** — method, path, GET, POST, cookies, session.
7. **SQL queries** — how many ran and how long each took. If a page shows 200 similar queries, you have an N+1 problem.

⚠️ This page shows source code and the `SECRET_KEY`. It is for local study only. In production `DEBUG` must be `False`.

---

## 3. Debugging by symptom

### 3.1 "Page not found (404)"

Causes, in order of likelihood:

1. The URL does not exist. Check `config/urls.py`, then the app's `urls.py`.
2. The pk does not exist: `get_object_or_404` did its job.
3. Route order: a fixed path is written **after** a `<int:pk>` route, so it is swallowed. Example: `'champions/'` must come before `'<int:pk>/'`.
4. Trailing slash missing. ArenaZ routes end with `/`, and `APPEND_SLASH` redirects only for GET.

Check the list of routes Django knows:

```bash
./env/Scripts/python.exe manage.py shell
```

```python
from django.urls import get_resolver
for p in get_resolver().url_patterns:
    print(p)
```

### 3.2 "403 Forbidden"

Three different causes, same status code:

| Cause | Where | Message |
|---|---|---|
| not logged in, `login_required` | decorators | redirects to login instead, unless the view raises |
| wrong role | `organizer_required`, `captain_required` | no message, plain 403 page |
| CSRF token missing or stale | any POST form | "CSRF verification failed" |

For the CSRF case: confirm `{% csrf_token %}` is inside the `<form>`, and that you did not restart the server with a changed `SECRET_KEY` while the browser still had an old session.

### 3.3 "TemplateDoesNotExist"

```
TemplateDoesNotExist at /tournaments/3/standings/
tournaments/standings.html
```

Django lists the folders it searched. ArenaZ's only search root is `templates/`, so the file must be `templates/tournaments/standings.html` — exact case, exact spelling.

### 3.4 "NoReverseMatch"

```
NoReverseMatch: Reverse for 'team_detail' with arguments '(None,)' not found.
```

Read it as: the route expects a number, the template passed `None`. `row.team.pk` was `None`, which means the object was not saved or the context key was wrong.

### 3.5 "DoesNotExist"

```
Match.DoesNotExist: Match matching query does not exist.
```

From `advance_winner`:

```python
next_match = Match.objects.get(
    tournament=match.tournament,
    round_number=match.round_number + 1,
    match_number=(match.match_number + 1) // 2,
)
```

This runs only when the match is **not** in the final round. If a bracket were built with missing later rounds, this line would fail. The lookup is exact, which is a feature: a wrong bracket shape is caught immediately, not silently ignored.

### 3.6 Blank spots on a page

A template prints nothing for an unknown variable. So a blank where a name should be usually means:

1. the view did not put that key in the context,
2. the key is spelled differently in the template,
3. the attribute belongs to a different object (`team.game.name` vs `team.name`).

Check the view's `render()` call first.

### 3.7 A value shows the wrong number

- `{{ team.players }}` prints a QuerySet description, not a count → use `{{ team.player_count }}`.
- `0` shown as a dash → the template used `{% if value %}`, not `{% if value is not None %}`.
- Counts doubled → a join without `distinct=True`.
- `allowed_hosts` error → you opened the site by a name other than localhost while `DEBUG` is on.

### 3.8 "no such table"

```
django.db.utils.OperationalError: no such table: tournaments_match
```

The database is empty or the wrong file. This is the one case where `manage.py migrate` is correct — but on **this** project, never run it on a replaced `db.sqlite3` without a backup. Copy the file first.

### 3.9 Style does not change

1. Hard refresh (`Ctrl+F5`) — CSS is cached.
2. Check the browser console for a 404 on the CSS file.
3. Check the link order in `base.html`; `responsive.css` must be last.
4. A selector may be overridden by a later rule with equal specificity.

---

## 4. `manage.py shell`: the fastest way to see the truth

```bash
./env/Scripts/python.exe manage.py shell
```

Then, read-only:

```python
from tournaments.models import Tournament, Match, Registration
from tournaments.standings import compute_standings

t = Tournament.objects.first()
print(t, t.status, t.maximum_teams, t.approved_count)

for r in compute_standings(t):
    print(r['rank'], r['team'].name, r['points'], r['wins'], r['losses'], r['placement'])

Match.objects.filter(tournament=t).count()
Match.objects.filter(tournament=t, status='ready')
```

To see the SQL:

```python
print(Match.objects.filter(tournament=t).query)
```

Rules for the shell in this project:

- Do **not** call `save()`, `create()`, `delete()` or `.update()` while studying.
- Do **not** run `flush()`.
- If you must test a write, do it on a copy of the database, and run the tests instead — `manage.py test` uses a temporary database and leaves `db.sqlite3` alone.

---

## 5. How ArenaZ handles errors on purpose

ArenaZ has three layers of error handling.

### 5.1 Validation in forms (friendliest)

```python
def clean_maximum_teams(self):
    value = self.cleaned_data['maximum_teams']
    if value < 2:
        raise forms.ValidationError('A tournament needs at least two teams.')
    if value > 128:
        raise forms.ValidationError('The capacity cannot be higher than 128 teams.')
    return value
```

The error is attached to the field and shown in red by `partials/form_fields.html`. The page re-renders with the user's input kept.

### 5.2 Rule checks in logic (safe for any caller)

```python
if match.status == Match.COMPLETED:
    raise ValueError('This match already has a result.')
```

`bracket.py` raises `ValueError` for every rule it can check: scores missing, scores negative, bye match, unknown teams, bracket already generated, too few teams, registration still open, tie unresolved.

Why `ValueError`? Because these functions may be called from a view, a test or the shell. The rule must hold everywhere, so it lives in the logic, not the view.

### 5.3 Messages in views (visible to the user)

```python
try:
    record_result(match, ...)
except ValueError as error:
    messages.error(request, str(error))
else:
    messages.success(request, 'Result saved.')
    return redirect('bracket', pk=match.tournament_id)
```

The rule message becomes a red notice at the top of the next page. The user stays on the form and sees what to fix.

Notice the shape: **try → except → else → redirect**. The redirect is inside `else`, so it happens only on success. This is the standard Django pattern.

### 5.4 What ArenaZ does not do

- no custom `404.html` or `500.html` template;
- no logging configuration;
- no error reporting service;
- no retry logic;
- no user-facing error page of its own; Django's default pages are used.

---

## 6. A debugging method that works

1. **Reproduce** — find the smallest URL and action that fails every time.
2. **Read the last line** of the traceback. Note the error type.
3. **Open the file and line** it names. Read three lines around it.
4. **Question your assumption** — is that variable really what you think? Print it.
5. **Change one thing**. Re-run. A second change hides the first result.
6. **Check the neighbours** — did the same mistake happen in a parallel view? `team_edit` and `player_edit`, for example, follow the same pattern.
7. **Re-run the check** (`manage.py check`) or the focused test after the fix.

### 6.1 Where to put a print (and remove it)

```python
print('DEBUG tournament:', tournament.pk, tournament.status)
```

Print in the **view**, not in the template. Server output shows it immediately. Remove it before you finish; the project should stay clean.

### 6.2 The five most useful questions

1. What did I expect? What happened instead?
2. Which line produced the difference?
3. What are the actual values there?
4. Has this code ever worked? What changed?
5. Is the error in the data, the code, or my expectation?

---

## 7. Tests as a debugging tool

```bash
./env/Scripts/python.exe manage.py test tournaments -v 2
```

`-v 2` prints each test name. A single failing test names the behaviour that broke.

To run only one test class:

```bash
./env/Scripts/python.exe manage.py test tournaments.test_rules -v 2
```

Tests use a **temporary database** created and destroyed for the run. `db.sqlite3` is untouched.

Test-first debugging: write a test that reproduces the bug, watch it fail, fix the code, watch it pass. This is how `test_standings.py` protects the placement rules.

---

## 8. Error handling with `try/except`: rules

| Rule | Reason |
|---|---|
| Catch the **narrowest** exception you can | `except ValueError` hides less than `except Exception` |
| Never use a bare `except:` | it also catches `Ctrl+C` and system exits |
| Do not swallow: log or show the message | silent failure is worse than a crash |
| Use `else` for the success path | keeps the `try` block short |
| Prefer fixing the cause over catching | a `DoesNotExist` often means a wrong pk, not a missing handler |
| Keep the block small | one or two statements that can actually fail |

Anti-pattern (do not copy this into ArenaZ):

```python
try:
    record_result(match, a, b)
except Exception:
    pass
```

The bracket would silently stop advancing and nobody would know why.

---

## 9. Checklist before you ask for help

1. I read the **last line** of the traceback.
2. I opened the file and line it names.
3. I checked the URL against `urls.py`.
4. I checked the context keys against the template.
5. I ran `manage.py check`.
6. I tried the same action again to confirm it always fails.
7. I know what I expected and what happened.
8. I did not change more than one thing at a time.

---

## 10. Revision summary

- Read tracebacks bottom-up: last line is the cause.
- `DEBUG=True` gives a rich error page; it must be `False` in production.
- 404 = route or row; 403 = role or CSRF; 500 = code error.
- Blank template output = wrong or missing context key.
- `manage.py shell` inspects data and SQL without changing it.
- ArenaZ handles errors in three layers: form validation, `ValueError` in logic, `messages` in views.
- Tests are a debugging tool and never touch `db.sqlite3`.

---

## 11. Practice questions

1. Which line of a traceback tells you the error type?
2. What does `manage.py check` verify, and what does it not verify?
3. Name three causes of HTTP 403 in this project.
4. A page shows an empty team name. What do you check first?
5. What does `KeyError` usually mean in `compute_standings`?
6. Why does `advance_winner` use `get()` instead of `filter().first()`?
7. Where does a `ValueError` from `generate_bracket` end up on the page?
8. Which command shows the SQL for a QuerySet?
9. Why is a bare `except:` a bad idea?
10. Does `manage.py test` change `db.sqlite3`?

---

## 12. Answers

1. The last line, after `Traceback (most recent call last):`.
2. Configuration and model consistency (Django-level errors). It does not test behaviour or data.
3. Wrong role via `organizer_required`/`captain_required`, a missing or stale CSRF token, and an explicit `PermissionDenied` for someone else's object.
4. The view's `render()` context: is the team object under the expected key, and does it have a name?
5. A team id was used as a key in `rows` before that team was added — usually a match referring to a team that was not registered.
6. To fail loudly if the next-round match is missing. `first()` would return `None` and the error would appear later, further from the cause.
7. It is caught by `generate_tournament_bracket` and shown as a `messages.error` notice on the tournament page.
8. `print(queryset.query)` in `manage.py shell`.
9. It also catches system-exit and keyboard-interrupt signals, and it hides every bug, including ones you did not expect.
10. No. A separate temporary database is created for the run.
