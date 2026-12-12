# 09 — Request and Response Flows

Twelve real requests, traced from the browser to the database and back.
Each trace has the same shape: **request → URL → view → queries → context → template → response → failure modes**.

Use one trace as a template for any page you need to explain.

---

## How to read a trace

- `GET` — the browser asks for a page.
- `POST` — the browser sends a form; the view may write.
- `302` — a redirect; the browser then issues a second request.
- `pk` — a primary key value from the URL.
- "queries" lists the ORM calls in the order they run, not the SQL text.
- "context" is the dictionary passed to `render()`.

Django runs the same middleware for every request: security, session, common, CSRF, authentication, messages, clickjacking. The traces below do not repeat that step.

---

## Trace 1 — Homepage

**Request**

```
GET / HTTP/1.1
Host: 127.0.0.1:8000
```

**URL** → `config/urls.py` tries `admin/`, `teams/`, `tournaments/`, then `''` → `accounts/urls.py` → `''` → `home`.

**View** → `accounts/views.py:16` `home(request)`.

**Queries**

| # | Query | Purpose |
|---|---|---|
| 1 | `Tournament.objects.filter(status=REGISTRATION_OPEN).select_related(...).order_by('-created_at')[:3]` | featured events |
| 2 | `Tournament.objects.exclude(status=DRAFT).exclude(pk__in=[...])[:3-len]` | fill up to three cards |
| 3 | `Team.objects.select_related('game').prefetch_related('players')[:6]` | teams to watch |
| 4 | `Game.objects.annotate(team_total=Count(...), tournament_total=Count(...))` then Python sort | game cards |
| 5 | `Tournament.objects.filter(status=COMPLETED, champion__isnull=False)...[:3]` | trophy room |
| 6 | `.count()` on completed | `champion_total` |
| 7 | `.count()` on open registration | `open_total` |
| 8 | `Team.objects.count()` | `team_total` |

**Context**

```python
{
  'tournaments': open_tournaments,
  'teams': teams,
  'games': games,
  'completed_tournaments': completed,
  'champion_total': ...,
  'open_total': ...,
  'team_total': ...,
}
```

**Template** → `home.html` → `base.html`, five sections, each with an `{% if %}`/`{% empty %}` pair.

**Response** → `200 OK`, full HTML, six CSS files, fonts, logo and game artwork requested next.

**Failure modes**

- Empty database: every section shows its empty state; no error.
- `open-total = 0` but tournaments exist: the "fill up to three" query still shows non-draft events.

---

## Trace 2 — Game list

**Request** `GET /teams/games/`

**URL** → `teams/urls.py` → `path('games/', views.game_list, name='game_list')`.

**View** → `teams/views.py:13`.

**Queries**

```python
games = Game.objects.annotate(
    team_total=Count('teams', distinct=True),
    tournament_total=Count('tournaments', distinct=True),
)
games = sorted(games, key=lambda game: game_order_key(game.name))
```

One SQL query with two `LEFT OUTER JOIN`s and `GROUP BY`. Then a Python sort by the curated `GAME_ORDER` list, with unknown games last, alphabetically.

**Context** `{'games': games}`

**Template** `teams/game_list.html` loops the list, prints `game.art`, `game.team_size`, `game.team_total`, `game.tournament_total`.

**Response** `200 OK`.

**Failure modes**

- A game whose name is not in `GAME_ART`: `game.art` returns `''`, and the template's `{% if game.art %}` hides the image instead of showing a broken icon.
- `distinct=True` missing: totals inflate because the two joins multiply rows.

---

## Trace 3 — Team detail

**Request** `GET /teams/3/`

**URL** → `teams/urls.py` → `path('<int:pk>/', views.team_detail, name='team_detail')` with `pk=3`.

**View** → `teams/views.py:38`.

**Queries**

| # | Query |
|---|---|
| 1 | `get_object_or_404(Team.objects.select_related('game', 'captain'), pk=3)` |
| 2 | `team.players.all()` |
| 3 | `team.registrations.select_related('tournament').order_by('-registered_at')` |
| 4 | (lazy) `team.player_count` in the template, if printed |

**Access logic**

```python
'is_owner': request.user.is_authenticated and team.captain_id == request.user.id,
```

No decorator: the page is public, and `is_owner` only decides whether edit buttons appear.

**Template** `teams/team_detail.html`: header, roster, registration history, edit/delete controls.

**Response** `200 OK`, or `404` when the pk does not exist.

**Failure modes**

- Deleted team: `404`.
- Anonymous visitor: page renders, `is_owner` is `False`.
- The view shows buttons based on `is_owner`, but the views behind them check ownership again. Display is not security.

---

## Trace 4 — Sign up (POST)

**Request**

```
POST /signup/
Content-Type: application/x-www-form-urlencoded

csrfmiddlewaretoken=...&username=neo&email=neo%40example.com&password1=...&password2=...
```

**URL** → `accounts/urls.py` → `signup_view` (line 62).

**View logic**

```python
if request.user.is_authenticated:
    return redirect('dashboard')
form = SignupForm(request.POST or None)
if request.method == 'POST' and form.is_valid():
    user = form.save()
    login(request, user)
    messages.success(request, 'Your account is ready.')
    return redirect('dashboard')
```

**Queries**

1. `User.objects.filter(email__iexact=...)` in `clean_email`.
2. `User.objects.filter(username=...)` inside `UserCreationForm`.
3. `INSERT INTO auth_user`.
4. `post_save` signal → `INSERT INTO accounts_profile`.
5. Session write for `login()`.

**Response** `302` to `/dashboard/`; the browser then does Trace 5's GET.

**Failure modes**

| Case | Result |
|---|---|
| duplicate username | form error, page re-rendered, `200` |
| duplicate email | `'This email is already registered.'` |
| passwords differ | error from `UserCreationForm` |
| missing CSRF token | `403` |
| already logged in | `302` to dashboard |

---

## Trace 5 — Dashboard redirect

**Request** `GET /dashboard/`

**Read** → `accounts/views.py:91`, decorated `@login_required`.

**Logic**

```python
if is_organizer(request.user):
    return redirect('organizer_dashboard')
return redirect('captain_dashboard')
```

**Queries** `Profile.objects.filter(user=..., role='organizer').exists()`.

**Response**

- anonymous → `302 /login/?next=/dashboard/`
- organizer or superuser → `302 /dashboard/organizer/`
- captain → `302 /dashboard/captain/`

Then the browser requests the target page, which runs a second view with its own queries.

**Why a redirect instead of rendering?** One URL, two different pages, and each page keeps its own address that can be bookmarked.

---

## Trace 6 — Add a player (POST)

**Request** `POST /teams/3/players/add/` with `in_game_name=Shadow`.

**URL** → `teams/urls.py` → `player_add`, pk=3.

**Access**

1. `@captain_required`
2. `get_owned_team(request, 3)` → 403 if the captain differs.

**View logic**

```python
if team.is_full():
    messages.error(request, f'This team already has {team.game.team_size} players.')
    return redirect('team_detail', pk=team.pk)
form = PlayerForm(request.POST or None, team=team)
if request.method == 'POST' and form.is_valid():
    player = form.save(commit=False)
    player.team = team
    player.save()
```

**Queries**

1. `SELECT team + game`
2. `SELECT COUNT(*) FROM players WHERE team_id=3`
3. `SELECT 1 FROM players WHERE team_id=3 AND lower(in_game_name)=lower('Shadow')`
4. `INSERT INTO teams_player`

**Response** `302` to `/teams/3/`.

**Failure modes**

- roster full → red notice, no write
- duplicate name (case-insensitive) → field error
- blank name → field error
- wrong captain → `403`

`commit=False` is needed because `PlayerForm` has no `team` field; the view sets the owner before saving.

---

## Trace 7 — Register a team (POST)

**Request** `POST /tournaments/1/register/` with `team=3`.

**View** `tournaments/views.py:199`.

**Sequence**

| Step | Code | Failure message |
|---|---|---|
| 1 | tournament loaded, `select_related('game')` | 404 |
| 2 | `status != REGISTRATION_OPEN` | "Registration is not open for this tournament." |
| 3 | `teams = Team.objects.filter(captain=user, game=tournament.game)` | — |
| 4 | form valid, `team` from `cleaned_data` | field error |
| 5 | `team.captain_id != request.user.id` | "You can register only your own team." |
| 6 | `team.game_id != tournament.game_id` | "The team must play the same game as the tournament." |
| 7 | `not team.is_eligible()` | "This team needs exactly N players to register." |
| 8 | `tournament.is_full` | "The tournament is full." |
| 9 | duplicate exists | "This team is already registered." |
| 10 | create | success message |

**Queries**: tournament + game, the captain's teams, `is_eligible` count, `approved_count`, duplicate `EXISTS`, insert.

**Response** `302` to the tournament page on success; `200` with errors otherwise.

**Note** Step 5 can never fail in normal use, because the form's queryset already contains only the captain's teams. It protects against a forged POST with another team's pk.

---

## Trace 8 — Approve a registration (POST)

**Request** `POST /tournaments/registrations/5/approve/`

**View** `tournaments/views.py:167`, `@organizer_required` + `get_owned_registration`.

**Guards, in order**

1. Tournament status must be `draft` or `registration_open`.
2. Registration must not already be `approved`.
3. `tournament.is_full` must be false.

Then:

```python
registration.status = Registration.APPROVED
registration.save(update_fields=['status'])
```

**Response** `302` to `/tournaments/1/registrations/`.

**Failure modes**

| Case | Message |
|---|---|
| registration closed | "You cannot change registrations after registration closes." |
| already approved | "This registration is already approved." |
| capacity reached | "The tournament is full." |
| not the owner | `403` |

A GET on this URL does nothing and redirects — the guard is `if request.method == 'POST'`.

---

## Trace 9 — Generate the bracket (POST)

**Request** `POST /tournaments/1/bracket/generate/`

**View** `tournaments/views.py:233` calls `bracket.generate_bracket`.

**Inside `generate_bracket`**

| Step | Check / action |
|---|---|
| 1 | any match exists → `ValueError` |
| 2 | status `registration_open` → `ValueError` |
| 3 | status not draft/closed → `ValueError` |
| 4 | fewer than 2 approved teams → `ValueError` |
| 5 | `transaction.atomic()` opens |
| 6 | slots, byes, rounds computed |
| 7 | round-1 matches created (byes marked) |
| 8 | later rounds created as `pending` |
| 9 | byes advanced via `advance_winner` |
| 10 | tournament status `ongoing` |
| 11 | transaction commits |

**Queries**: match exists, approved registrations joined to teams, insert 4, insert 2, insert 1 (for 8 slots), update next matches, update tournament.

**Response** `302` to `/tournaments/1/bracket/`.

**Failure modes**: the `ValueError` is caught and shown as a red notice; nothing is written because the exception happens before or inside the atomic block, which rolls back.

---

## Trace 10 — Enter a match result (POST)

**Request** `POST /tournaments/matches/4/result/` with `score_a=16&score_b=14`.

**View** `tournaments/views.py:295`.

**Guards**

1. `@organizer_required`
2. organizer owns the tournament, or is superuser
3. match not `completed` and not `bye`

**Form**: `MatchResultForm(match=match)` — both scores, optional tie-break team limited to the two teams, optional note.

**Inside `record_result`**

| Step | Detail |
|---|---|
| 1 | scores present and ≥ 0 |
| 2 | not completed, not bye, both teams known |
| 3 | higher score wins, else earlier points, else the chosen tie-break |
| 4 | `transaction.atomic()` |
| 5 | save score, winner, status, note |
| 6 | `advance_winner(match, winner)` |
| 7 | commit |

**`advance_winner`** finds the highest round. If this is the final, it sets `champion` and status `completed`. Otherwise it finds `(round+1, (match_number+1)//2)` and fills slot A or B; when both slots are full it sets the next match to `ready`.

**Response** `302` to the bracket.

**Failure modes**: `ValueError` → red notice on the form page, match unchanged; tie without a choice → the specific tie message.

---

## Trace 11 — Standings page

**Request** `GET /tournaments/1/standings/`

**View** `tournaments/views.py:282`.

```python
return render(request, 'tournaments/standings.html', {
    'tournament': tournament,
    'standings': compute_standings(tournament),
})
```

**`compute_standings` workload**

| Step | Work |
|---|---|
| 1 | completed matches, with teams and winner joined |
| 2 | approved registrations, joined to teams |
| 3 | build the team set, add teams seen in matches |
| 4 | highest round via `Max` |
| 5 | one row dict per team |
| 6 | loop matches: points, played, wins, losses, elimination round |
| 7 | champion, band, placement text |
| 8 | sort with the final or provisional key |
| 9 | assign ranks 1..n |

**Template**: podium for the top three when completed, a table of all rows, and the rules panel.

**Response** `200 OK`.

**Failure modes**: no approved teams and no matches → `[]` → the empty state. Ongoing event → "Provisional standings" notice.

**Performance note**: the function runs on every request and does the placement work in Python. That is fine at this size; a larger event would move the ranking into SQL or store a snapshot.

---

## Trace 12 — Champions archive

**Request** `GET /tournaments/champions/?page=1`

**View** `tournaments/views.py:20`.

```python
champions = (Tournament.objects
    .filter(status=COMPLETED, champion__isnull=False)
    .select_related('game', 'champion')
    .prefetch_related('champion__players')
    .order_by('-created_at'))
paginator = Paginator(champions, 9)
page_obj = paginator.get_page(request.GET.get('page'))
```

**Behaviour of `get_page`**

| Input | Result |
|---|---|
| no `page` | page 1 |
| `page=2` valid | page 2 |
| `page=0`, `page=abc`, `page=99` | last valid page or 1; never an error |

**Context** `{'page_obj': page_obj, 'tournaments': page_obj, 'total': paginator.count}`. Both `page_obj` and `tournaments` point at the page, because templates use either name.

**Response** `200 OK`, with pagination controls when there is more than one page.

**Failure modes**: one completed tournament → one page, no controls. Zero → empty state.

---

## Patterns you can now name

| Pattern | Seen in | Why |
|---|---|---|
| `get_object_or_404` | every detail view | missing row → 404, not 500 |
| decorator + ownership helper | every write view | role, then object |
| `if request.method == 'POST'` | every write view | GET must not change data |
| form validation then business rules | register, result | friendly errors first, hard rules second |
| `try/except ValueError` + `messages` | bracket, result | rule text reaches the user |
| POST → redirect → GET | every successful write | refresh-safe |
| `select_related` / `prefetch_related` | home, archive, detail | avoids N+1 queries |
| compute, do not store | standings | no stale data |

---

## Revision summary

- Every request: middleware → URL → view → ORM → template → response.
- Writes follow the same eight steps in every app.
- Guards run in a fixed order: role, ownership, status, capacity, duplicates.
- `ValueError` from `bracket.py` becomes a red notice; nothing is half-written.
- Standings are computed per request; the archive is paginated 9 per page.

---

## Practice questions

1. Which view answers `GET /teams/games/`, and how many SQL queries does it run?
2. What is the response code after a successful signup?
3. Why does `player_add` use `commit=False`?
4. Which check in Trace 7 looks redundant, and why is it kept?
5. What happens to the database if `generate_bracket` raises at step 4?
6. In `advance_winner`, how is the next match number computed?
7. What does `Paginator.get_page('abc')` return?
8. Why are there two keys for the same page object in the archive context?
9. Which trace runs the most queries, and why?
10. Where is the "Provisional standings" notice decided?

---

## Answers

1. `teams/views.py:13` `game_list`; one query for the games with two joins, plus the artwork lookups in Python.
2. `302` to `/dashboard/`.
3. `PlayerForm` does not include `team`, so the object cannot be saved until the view sets the owner.
4. The ownership test at step 5; the form queryset already restricts teams, but a forged POST could send any pk.
5. Nothing. The exception is raised before the `atomic()` block begins.
6. `(match_number + 1) // 2`; odd numbers fill `team_a`, even fill `team_b`.
7. A valid page: the last page, or page 1 when there are no results.
8. Templates and views were written at different times; providing both names avoids breaking either.
9. Trace 1 (home): eight query groups, because the page shows five different lists and three counters.
10. In `standings.html`, with `{% if tournament.status != 'completed' %}`.
