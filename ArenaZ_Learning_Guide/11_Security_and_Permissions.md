# 11 — Security and Permissions

**Purpose:** what ArenaZ protects, how it protects it, what is still open, and what to say about it.
**Rule:** every claim here was checked in the source. Gaps are marked ⚠️.

---

## 1. What "security" means for this project

ArenaZ has three things worth protecting:

| Asset | Why it matters | Where it lives |
|---|---|---|
| Accounts | passwords, identity, roles | `auth_user`, `accounts_profile` |
| Tournament integrity | only the organizer changes status, teams and scores | `tournaments_*` |
| Team integrity | only a captain changes their own team | `teams_*` |

The threat model is small and honest: a student site on localhost, used by a handful of people. The goal is **correct behaviour and good habits**, not defending against a determined attacker.

---

## 2. The protection layers

```mermaid
graph TD
    A[Browser request] --> B[SecurityMiddleware: headers]
    B --> C[SessionMiddleware: who is this?]
    C --> D[CsrfViewMiddleware: is this our form?]
    D --> E[AuthenticationMiddleware: request.user]
    E --> F[URL resolver]
    F --> G[Decorator: logged in? right role?]
    G --> H[View: owns the object?]
    H --> I[Form: is the input valid?]
    I --> J[bracket.py: are the rules met?]
    J --> K[Database: constraints]
```

Each layer catches a different kind of mistake. Removing one does not make the others useless — that is the point of defence in depth.

---

## 3. Authentication: who you are

### 3.1 Password storage

Django hashes passwords with **PBKDF2-SHA256**, a random salt, and many iterations. The database stores something like:

```
pbkdf2_sha256$870000$<salt>$<hash>
```

The plain password is never stored and cannot be recovered. `check_password()` re-hashes the attempt with the stored salt and compares.

ArenaZ adds no custom password code. `SignupForm` inherits `UserCreationForm`, which hashes on save; `AuthenticationForm` verifies on login. `accounts/test_passwords.py` checks this behaviour.

### 3.2 Sessions

On login, Django writes a session row and sends a cookie with a random key. `SessionMiddleware` loads it; `AuthenticationMiddleware` sets `request.user` from `_auth_user_id`.

| Property | Value in ArenaZ |
|---|---|
| Session storage | database table `django_session` |
| Cookie name | `sessionid` |
| Cookie `HttpOnly` | yes (Django default) |
| Cookie `Secure` | no (no HTTPS locally) |
| Expiry | 2 weeks (Django default) |

### 3.3 Login and logout

```python
def logout_view(request):
    if request.method == 'POST':
        logout(request)
    return redirect('home')
```

Logout requires POST. A GET logout could be triggered by another site (for example an `<img src="/logout/">`), which is a real annoyance attack. ArenaZ's nav uses a small POST form with a CSRF token.

`signup_view` and `login_view` both redirect an already-authenticated user to the dashboard, so the forms cannot be used to switch accounts accidentally.

⚠️ `AUTH_PASSWORD_VALIDATORS = []` switches off Django's default checks: minimum length, common-password list, all-numeric, similarity to the username. A one-character password is accepted.

---

## 4. Authorisation: what you may do

### 4.1 The role model

Roles live in `Profile.role` (`captain` or `organizer`). A superuser counts as an organizer.

```python
def is_organizer(user):
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    return Profile.objects.filter(user=user, role=Profile.ORGANIZER).exists()
```

### 4.2 The decorators

```python
def organizer_required(view):
    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not is_organizer(request.user):
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapper
```

`captain_required` is the same with `is_captain`.

| Decorator | Protects |
|---|---|
| `@organizer_required` | create/edit tournament, open, close, registration desk, approve, reject, generate bracket, enter result |
| `@captain_required` | create/edit/delete team, add/edit/delete player, register a team |
| `@login_required` | dashboard |

### 4.3 Object ownership

A role check is not enough: any captain could edit any team. Four helpers add the second check.

| Helper | Rule | Exception |
|---|---|---|
| `get_owned_team` | `team.captain_id == request.user.id` | none |
| `get_owned_player` | `player.team.captain_id == request.user.id` | none |
| `get_owned_tournament` | `tournament.organizer_id == request.user.id` | superuser allowed |
| `get_owned_registration` | `registration.tournament.organizer_id == request.user.id` | superuser allowed |

`enter_result` repeats the tournament check inline because the match is loaded, not the tournament:

```python
if match.tournament.organizer_id != request.user.id and not request.user.is_superuser:
    raise PermissionDenied
```

### 4.4 Display is not security

Templates hide buttons with `{% if is_owner %}`. That is a **convenience**, not a guard: a user can type the URL. Every such view also checks ownership on the server. Example: `tournament_detail` computes `is_owner`, and `tournament_edit` separately calls `get_owned_tournament`.

### 4.5 Role assignment

Only the admin site and `createsuperuser` can create an organizer. `SignupForm` declares only `username` and `email`, and the signal always creates `captain`. A POST containing `role=organizer` is ignored, because the form has no such field.

---

## 5. CSRF: forms from this site only

**Attack:** a page on another site makes your browser POST to ArenaZ using your session cookie.

**Defence:** `CsrfViewMiddleware` requires a token that the attacking site cannot read, because it is in the page body and the browser's same-origin policy blocks reading it.

```django
<form method="post" action="{% url 'logout' %}">{% csrf_token %}<button type="submit">Log out</button></form>
```

| Rule | Consequence |
|---|---|
| every POST form needs `{% csrf_token %}` | missing token → 403 |
| the token is tied to the session | an old page after a restart may fail |
| GET requests are not checked | so GET must never write |

ArenaZ puts the token in every POST form, including the logout button inside the navigation.

---

## 6. XSS: user text stays text

**Attack:** a captain names a team `<script>…</script>` and the name runs in another user's browser.

**Defence:** Django's template engine escapes `<`, `>`, `&`, `"` and `'` in every `{{ }}` unless the value is marked safe.

ArenaZ never uses `|safe`, `mark_safe` or `autoescape off`. A search for these three returns nothing. Team names, player names, tournament names and tie-break notes are therefore always escaped.

| Test | Result |
|---|---|
| team name `<b>Bold</b>` | displayed as the literal text |
| tie-break note with quotes | escaped, no attribute break-out |

⚠️ If you ever add `|safe` to a user-supplied value, you reopen this hole.

---

## 7. SQL injection: values are parameters

Django builds SQL with placeholders and passes values separately. A value like `' OR 1=1 --` stays a value.

| Condition | State |
|---|---|
| raw SQL (`connection.cursor`, `.raw()`, `.extra()`) | **absent** |
| `.annotate` / `.aggregate` with expressions | present but parameterised |
| user input used as a field name | absent |

ArenaZ has no place where a string is glued into SQL.

---

## 8. Setting-level protections

| Setting | ArenaZ value | Effect | Risk |
|---|---|---|---|
| `DEBUG` | `True` | detailed error pages with source, settings, SQL | ⚠️ leaks code and `SECRET_KEY` |
| `SECRET_KEY` | hardcoded in `settings.py` | signs sessions and messages | ⚠️ forged sessions if published |
| `ALLOWED_HOSTS` | `[]` | only localhost with `DEBUG=True` | fine locally, blocks deployment |
| `AUTH_PASSWORD_VALIDATORS` | `[]` | no strength checks | ⚠️ weak passwords |
| `SECURE_SSL_REDIRECT` | not set | no HTTPS | local only |
| `SESSION_COOKIE_SECURE` | not set | cookie sent over HTTP | local only |
| `CSRF_COOKIE_SECURE` | not set | cookie sent over HTTP | local only |
| `X_FRAME_OPTIONS` | Django default `DENY` via middleware | no framing | good |
| `SECURE_CONTENT_TYPE_NOSNIFF` | default on through `SecurityMiddleware` | no MIME sniffing | good |

`ALLOWED_HOSTS = []` plus `DEBUG = True` produces the familiar error when you open the site by machine name or IP: `Invalid HTTP_HOST header`. Use `127.0.0.1` or `localhost`.

---

## 9. Business-rule protection

These are not "security" in the classic sense, but they stop users from breaking the tournament.

| Rule | Enforced in | Bypassable by |
|---|---|---|
| roster exactly full before entry | `register_team` + `is_eligible` | admin edit |
| same game | `register_team` | admin |
| own team only | `register_team` + ownership helper | — |
| capacity | `approve_registration`, `register_team` | race condition, admin |
| no duplicate entry | view check + unique constraint | constraint holds |
| bracket only after close | `generate_bracket` | direct DB change |
| no second bracket | `generate_bracket` | direct DB change |
| no score on bye/completed | `record_result` + view | direct DB change |
| score non-negative | form `min_value=0` + `record_result` | — |
| tie needs a decision | `record_result` + form | — |

---

## 10. Real gaps, with the smallest fix

| # | Gap | Consequence | Fix |
|---|---|---|---|
| 1 | `DEBUG = True` | source and settings visible on error | read from an env var; `False` when public |
| 2 | hardcoded `SECRET_KEY` | session forgery if the code leaks | `os.environ['DJANGO_SECRET_KEY']` |
| 3 | no password validators | trivial passwords | enable `MinimumLengthValidator` etc. |
| 4 | no `PROTECT` on delete | admin delete cascades through teams, matches, tournaments | `on_delete=models.PROTECT` where history matters |
| 5 | capacity check not atomic | two simultaneous approvals can exceed the limit | `select_for_update()` inside `atomic()` |
| 6 | `record_result` ignores tournament status | a URL can add a score to a completed event | reject unless status is `ongoing` |
| 7 | `record_result` does not require `READY` | a pending match with both teams could be completed | require `status == Match.READY` |
| 8 | no login rate limit | password guessing is unlimited | add a throttle or a reverse proxy rule |
| 9 | `db.sqlite3.bak` in the project root | a second full copy of the data | move it out, keep it out of git |
| 10 | no audit trail | no record of who changed a score | add a `MatchLog` model or `django-admin` log review |

Gaps 5–7 are the ones a careful examiner will spot in `bracket.py`. State them before you are asked.

---

## 11. What is genuinely well done

Do not only list weaknesses. These choices are correct and deliberate:

1. **Hashed passwords** through Django, with no custom crypto.
2. **CSRF on every POST**, including logout.
3. **Auto-escaping everywhere**, no `|safe`.
4. **ORM only**, no raw SQL.
5. **Two-level authorisation**: role decorator plus object ownership.
6. **Server-side checks behind hidden buttons**, not display-only security.
7. **CSRF-protected logout by POST**, which most student projects get wrong.
8. **Unique constraints** in the database as a last line of defence.
9. **`transaction.atomic()`** around multi-row writes.
10. **Role cannot be chosen at signup**, so privilege escalation through the form is impossible.
11. **`get_object_or_404` everywhere**, so object ids cannot be probed without a 404.
12. **No secrets in templates**, and `ALLOWED_HOSTS` blocks host-header tricks locally.

---

## 12. How to test the security behaviour

All of these are read-only or use the test database.

| Test | Method | Expected |
|---|---|---|
| anonymous opens dashboard | browser, logged out | 302 to login |
| captain opens organizer page | logged in as captain | 403 |
| captain edits another team | URL with a foreign pk | 403 |
| POST without token | remove `{% csrf_token %}` on a copy | 403 |
| XSS in a team name | create a team named `<b>x</b>` on a copy | text, not bold |
| role in signup POST | add `role=organizer` with a tool | ignored, captain created |
| score on a bye | URL for a bye match | blocked by the view |

The project's own tests already cover the first three (`accounts/tests.py`, `teams/tests.py`, `tournaments/tests.py`).

---

## 13. Production checklist (not applied here)

If ArenaZ were deployed, all of these would be required:

- [ ] `DEBUG = False`
- [ ] `SECRET_KEY` from the environment
- [ ] `ALLOWED_HOSTS` set to the real domain
- [ ] HTTPS with `SECURE_SSL_REDIRECT = True`
- [ ] `SESSION_COOKIE_SECURE = True`, `CSRF_COOKIE_SECURE = True`
- [ ] `SECURE_HSTS_SECONDS` set
- [ ] password validators enabled
- [ ] `PROTECT` on historical relations
- [ ] backups of the database on a schedule
- [ ] `db.sqlite3.bak` removed from the project
- [ ] a real web server (gunicorn/waitress) behind a proxy

---

## 14. Revision summary

- Three assets: accounts, tournament integrity, team integrity.
- Five layers: middleware, decorator, ownership, form, database constraint.
- Passwords are hashed; sessions are server-side.
- CSRF on all POSTs; auto-escaping on all output; ORM only.
- Two-level authorisation: role, then object.
- Ten real gaps, of which `DEBUG`, the hardcoded key, no validators and no `PROTECT` are the main ones.
- Twelve things are done correctly and should be said aloud in a viva.

---

## Practice questions

1. Which middleware sets `request.user`?
2. Why is a hidden button not a security control?
3. What are the two levels of authorisation in ArenaZ?
4. Which attack does `{% csrf_token %}` stop?
5. Why can a team name containing `<script>` not run?
6. Why is SQL injection not possible here?
7. What does `AUTH_PASSWORD_VALIDATORS = []` allow?
8. Which two functions can raise `PermissionDenied` directly?
9. What is the smallest fix for the hardcoded `SECRET_KEY`?
10. Name two gaps in `record_result`.

---

## Answers

1. `AuthenticationMiddleware`.
2. The URL can be typed or sent directly; only a server-side check protects the action.
3. Role (decorator) and object ownership (helper function).
4. Cross-site request forgery.
5. Django escapes `<` and `>` in `{{ }}`, and ArenaZ never marks user text as safe.
6. Every query goes through the ORM, which parameterises values; there is no raw SQL.
7. Weak and short passwords, including all-numeric ones.
8. `organizer_required`/`captain_required` and the ownership helpers.
9. Read it from an environment variable with a safe default for local use.
10. It does not require `status == Match.READY`, and it does not check that the tournament is `ongoing`.
