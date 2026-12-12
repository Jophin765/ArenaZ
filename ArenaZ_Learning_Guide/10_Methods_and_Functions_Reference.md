# 10 — Methods and Functions Reference

A reference for every method, function and helper that ArenaZ really uses.
Each entry: **syntax**, **what it returns**, **purpose**, **where ArenaZ uses it**.

Nothing here is invented. If a method is common in Django but absent from ArenaZ, it is marked **not used** and kept only for contrast.

---

## 1. Project functions written by hand

### 1.1 `game_order_key(name)`

```python
key = name.strip().lower()
if key in GAME_ORDER:
    return GAME_ORDER.index(key), key
return len(GAME_ORDER), key
```

| Item | Detail |
|---|---|
| File | `teams/models.py:35` |
| Takes | a game name, any case, with spaces |
| Returns | a tuple `(position, name)` |
| Purpose | sort games by a curated order, unknown games last |
| Used by | `teams/views.py:17`, `accounts/views.py:32` via `sorted(..., key=lambda g: game_order_key(g.name))` |

Why a tuple? Python compares tuples element by element: position first, then name. Unknown games all get position `len(GAME_ORDER)` = 10, then sort alphabetically among themselves.

### 1.2 `is_organizer(user)` / `is_captain(user)`

| File | `accounts/models.py:22`, `:30` |
|---|---|
| Takes | a `User` or `AnonymousUser` |
| Returns | `bool` |
| Logic | anonymous → `False`; superuser → `True` for organizer; else a `Profile` lookup with `.exists()` |
| Used by | the decorators, `dashboard`, `organizer_dashboard` |

### 1.3 `create_captain_profile(sender, instance, created, **kwargs)`

A `post_save` receiver on `User` (`accounts/models.py:37`). Creates the profile only when `created` is `True`.

### 1.4 `next_power_of_two(value)`

`tournaments/bracket.py:10`. Doubles until `size >= value`. Returns `int`.

### 1.5 `advance_winner(match, winner)`

`tournaments/bracket.py:17`. Returns `None`. Side effects: saves the next match, or sets champion and completes the tournament.

### 1.6 `generate_bracket(tournament)`

`tournaments/bracket.py:40`. Returns `None`. Creates matches inside a transaction and sets status `ongoing`. Raises `ValueError` on rule violations.

### 1.7 `record_result(match, score_a, score_b, tiebreak_team=None, tiebreak_note='')`

`tournaments/bracket.py:108`. Returns the saved `match`. Raises `ValueError`.

### 1.8 `ordinal(number)`

`tournaments/standings.py:6`. Returns a string: `1st`, `2nd`, `3rd`, `4th`, `11th`, `21st`.

Logic: the 11–13 exception (`10 <= number % 100 <= 20`) gives `th`; otherwise the last digit picks `st`/`nd`/`rd`/`th`.

### 1.9 `placement_band(lowest)`

`tournaments/standings.py:14`. Returns `(low, high, text)`.

| Input | Output |
|---|---|
| 1 | `(1, 1, 'Champion')` |
| 2 | `(2, 2, 'Runner-up')` |
| 3 or 4 | `(3, 4, '3rd-4th')` |
| 5–8 | `(5, 8, '5th-8th')` |
| 9–16 | `(9, 16, '9th-16th')` |
| 17–32 | `(17, 32, '17th-32nd')` |
| larger | `(n, n, ordinal(n))` |

### 1.10 `earned_points(tournament, exclude_match=None)`

`tournaments/standings.py:30`. Returns a dict `{team_id: total_score}` for completed matches.

### 1.11 `compute_standings(tournament)`

`tournaments/standings.py:43`. Returns a list of dicts, each with:
`team`, `points`, `wins`, `losses`, `played`, `eliminated_round`, `placement_low`, `placement`, `rank`.

### 1.12 Ownership helpers

| Helper | File and line | Returns | Raises |
|---|---|---|---|
| `get_owned_team(request, pk)` | `teams/views.py:62` | `Team` | 404, 403 |
| `get_owned_player(request, pk)` | `teams/views.py:106` | `Player` | 404, 403 |
| `get_owned_tournament(request, pk)` | `tournaments/views.py:74` | `Tournament` | 404, 403 |
| `get_owned_registration(request, pk)` | `tournaments/views.py:156` | `Registration` | 404, 403 |

The tournament helper also allows superusers.

---

## 2. QuerySet methods used

| Method | Syntax | Returns | ArenaZ use |
|---|---|---|---|
| `all()` | `Model.objects.all()` | QuerySet | `tournament_list`, `team_list` |
| `filter()` | `.filter(**conditions)` | QuerySet | everywhere |
| `exclude()` | `.exclude(**conditions)` | QuerySet | `home`, `organizer_dashboard` |
| `get()` | `.get(**conditions)` | one object | `advance_winner` |
| `first()` | `.first()` | object or `None` | not used in source (tests only) |
| `exists()` | `.exists()` | `bool` | `is_organizer`, `can_register` |
| `count()` | `.count()` | `int` | properties, dashboards |
| `order_by()` | `.order_by('field', '-field')` | QuerySet | every list |
| `select_related()` | `.select_related('fk1','fk2')` | QuerySet | home, archive, detail |
| `prefetch_related()` | `.prefetch_related('reverse')` | QuerySet | champion rosters |
| `annotate()` | `.annotate(name=Count(...))` | QuerySet | game cards, captain teams |
| `aggregate()` | `.aggregate(highest=Max('round_number'))` | dict | `advance_winner`, standings |
| `create()` | `Model.objects.create(**fields)` | object | registrations, matches |
| `update()` | `.update(field=value)` | `int` rows | **not used** |
| `delete()` | `.delete()` | tuple | `team.delete()`, `player.delete()` |
| `filter(...__in=)` | `.filter(status__in=[...])` | QuerySet | `team_delete`, `approve` |
| `filter(...__isnull=)` | `.filter(champion__isnull=False)` | QuerySet | archive, home |
| `filter(...__iexact=)` | `.filter(email__iexact=...)` | QuerySet | `SignupForm` |
| `values()` / `values_list()` | — | dicts/tuples | **not used** |
| `distinct()` | — | QuerySet | **not used** (only `Count(distinct=True)`) |
| `iterator()` | — | generator | **not used** |

### 2.1 Lookups worth memorising

| Lookup | SQL | Example |
|---|---|---|
| `__exact` (default) | `=` | `status=Match.READY` |
| `__iexact` | `LIKE` lower | `email__iexact=email` |
| `__in` | `IN (...)` | `status__in=[PENDING, APPROVED]` |
| `__isnull` | `IS NULL` | `champion__isnull=False` |
| `__gt` / `__gte` / `__lt` / `__lte` | comparisons | `maximum_teams__gte=8` |
| `__contains` / `__icontains` | `LIKE '%x%'` | not used |
| `__startswith` | `LIKE 'x%'` | not used |
| `__range` | `BETWEEN` | not used |

---

## 3. Model field types and options used

| Field type | Where | Notes |
|---|---|---|
| `CharField(max_length=n)` | names, statuses, notes | requires `max_length` |
| `PositiveIntegerField` | scores, rounds, capacity, team size | rejects negatives |
| `DateTimeField(auto_now_add=True)` | `created_at`, `registered_at` | set once on insert |
| `ForeignKey(Model, on_delete=..., related_name=...)` | all relations | required `on_delete` |
| `OneToOneField(User, ...)` | `Profile.user` | unique link |

| Option | Meaning | ArenaZ example |
|---|---|---|
| `null=True` | `NULL` allowed in the database | `champion`, `team_a` |
| `blank=True` | empty allowed in forms | `tiebreak_note` |
| `default=` | value when omitted | `maximum_teams=8`, `status=DRAFT` |
| `choices=` | allowed values + display names | every status field |
| `unique=True` | one row per value | `Game.name` |
| `related_name=` | reverse accessor | `players`, `matches`, `tournaments` |
| `on_delete=` | delete behaviour | `CASCADE`, `SET_NULL` |
| `ordering=` | default sort | `['-created_at']` |
| `constraints=` | table rules | four unique constraints |

### 3.1 `get_FOO_display()`

A method Django adds for every field with `choices`. `tournament.get_status_display()` returns `'Registration Open'`, while `tournament.status` is `'registration_open'`. Templates use the display version.

---

## 4. View helpers

| Helper | Signature | Returns | ArenaZ use |
|---|---|---|---|
| `render()` | `render(request, template, context)` | `HttpResponse` | every page |
| `redirect()` | `redirect('name', pk=...)` | `HttpResponseRedirect` (302) | every successful write |
| `get_object_or_404()` | `(Model, **lookups)` or `(queryset, **lookups)` | object or `Http404` | all detail views |
| `messages.success/error()` | `(request, text)` | `None` | every write view |
| `login()` | `(request, user)` | `None` | signup, login |
| `logout()` | `(request)` | `None` | logout |
| `Paginator` | `Paginator(queryset, per_page)` | paginator | archive |
| `paginator.get_page()` | `(number)` | `Page` | archive |
| `transaction.atomic()` | context manager | — | bracket, result |

### 4.1 `Messages` levels used

`messages.success` (green) and `messages.error` (red). Django also offers `info`, `warning`, `debug`; ArenaZ uses neither. `message.tags` becomes the CSS modifier.

---

## 5. Decorators used

| Decorator | Applied to | Effect |
|---|---|---|
| `@login_required` | inside both custom decorators | anonymous → 302 to `LOGIN_URL` |
| `@organizer_required` | tournament admin views | 403 unless organizer or superuser |
| `@captain_required` | team and player views, `register_team` | 403 unless captain |
| `@wraps(view)` | inside the custom decorators | keeps the wrapped function's name and docstring |
| `@property` | models, `Game.art` etc. | read without brackets |
| `@receiver(post_save, sender=User)` | `create_captain_profile` | connects the signal |
| `@admin.register(Model)` | admin classes | registers the admin page |

Note the order inside `accounts/decorators.py`:

```python
@login_required
@wraps(view)
def wrapper(request, *args, **kwargs):
```

`login_required` runs first; `wraps` preserves metadata. The role check happens inside the function body.

---

## 6. Request and response objects

| Attribute | Type | ArenaZ use |
|---|---|---|
| `request.method` | `'GET'` / `'POST'` | every write view |
| `request.user` | `User` or `AnonymousUser` | ownership, templates |
| `request.GET` | dict-like | `page` in the archive |
| `request.POST` | dict-like | passed to forms via `request.POST or None` |
| `request.path` | `str` | active nav link |
| `request.is_authenticated` | via `user` | `tournament_detail` context |

| Response | Meaning | ArenaZ use |
|---|---|---|
| `HttpResponse` | raw content | not used directly |
| `render()` result | `HttpResponse` with HTML | every page |
| `redirect()` result | 302 | after writes |
| `Http404` | 404 | via `get_object_or_404` |
| `PermissionDenied` | 403 | ownership helpers |

---

## 7. Form methods and hooks

| Name | Returns | Purpose | ArenaZ use |
|---|---|---|---|
| `form.is_valid()` | `bool` | runs validation and builds `cleaned_data` | every view with a form |
| `form.cleaned_data` | dict | validated values | `register_team`, `enter_result` |
| `form.save()` | object | saves a `ModelForm` | team, player, tournament, signup |
| `form.save(commit=False)` | unsaved object | set extra fields first | `team_create`, `player_add` |
| `clean_<field>()` | value | per-field validation | `clean_email`, `clean_maximum_teams`, `clean_in_game_name` |
| `clean()` | dict | cross-field validation | `TeamForm`, `TournamentForm`, `MatchResultForm` |
| `super().clean()` | dict | run parent validation first | every custom `clean` |
| `forms.ValidationError` | exception | field or form error | all clean methods |
| `self.add_error()` | — | attach a message to a field | **not used** |
| `field.errors` | list | template display | `form_fields.html` |
| `form.non_field_errors` | list | errors not tied to a field | `form_fields.html` |

### 7.1 `__init__` overrides

| Form | Extra argument | Purpose |
|---|---|---|
| `RegistrationForm` | `teams=` | limit the dropdown to the captain's teams |
| `MatchResultForm` | `match=` | build tie-break choices from the two teams |
| `PlayerForm` | `team=` | check duplicates inside the right team |

Pattern used in all three:

```python
def __init__(self, *args, team=None, **kwargs):
    self.team = team
    super().__init__(*args, **kwargs)
```

---

## 8. Template tags and filters

| Name | Kind | ArenaZ use |
|---|---|---|
| `{% extends %}` | tag | every page |
| `{% block %}` | tag | title, content |
| `{% include %}` | tag | nav, footer, form fields |
| `{% load static %}` | tag | base, nav, home |
| `{% static %}` | tag | CSS, images |
| `{% url %}` | tag | every link and form action |
| `{% csrf_token %}` | tag | every POST form |
| `{% if %}` / `{% elif %}` / `{% else %}` | tag | all conditional display |
| `{% for %}` / `{% empty %}` | tag | all lists |
| `{% widthratio %}` | tag | capacity meter |
| `default` | filter | message tag fallback |
| `length` | filter | counters |
| `pluralize` | filter | "1 team" / "2 teams" |
| `date` | filter | `d M Y` |
| `slice` | filter | first two letters, top three rows |

See Chapter 16 for syntax details.

---

## 9. Python built-ins and standard library used

| Name | ArenaZ use |
|---|---|
| `len()` | `len(teams)` in bracket, `len(rounds)` |
| `list()` | `list(queryset)`, `list(...)` in `home` |
| `sorted()` | games by curated order |
| `sum()` | `roster_ready` count with a generator |
| `int()` | `int(math.log2(size))` |
| `str()` | `str(error)` in messages |
| `enumerate()` | numbering matches from 1 |
| `range()` | round and match loops |
| `len()` in `{% if %}`? | no; templates use `|length` |
| `math.log2()` | `rounds = int(math.log2(size))` |
| `functools.wraps` | decorators |
| `pathlib.Path` | `BASE_DIR` in settings |
| `dict.get()` | `GAME_ART.get(...)`, `totals.get(id, 0)` |
| `min()` / `max()` | not used directly; SQL `Max` is used |

---

## 10. Methods that look useful but are not used

Knowing what is absent is part of knowing the project.

| Method / feature | Status | Consequence |
|---|---|---|
| `update()` | not used | every change goes through `save()` |
| `bulk_create()` | not used | bracket inserts one row at a time |
| `values()` / `values_list()` | not used | full objects are loaded |
| `select_for_update()` | not used | no row locking; last write wins |
| `F()` expressions | not used | no atomic increment |
| `Q()` | used once, in `captain_dashboard` | OR only there |
| `prefetch_related_objects` | not used | — |
| `reverse()` | tests only | views use `redirect()` |
| `get_absolute_url()` | not defined | links built in templates |
| `cached_property` | not used | properties query every read |
| `PROTECT` | not used | deletes cascade |
| `ManyToManyField` | not used | `Registration` is a manual join |

---

## 11. Quick reference by task

| I want to… | Use |
|---|---|
| fetch one row or 404 | `get_object_or_404(Model, pk=pk)` |
| fetch many rows | `Model.objects.filter(...)` |
| check existence | `.exists()` |
| count | `.count()` |
| sort | `.order_by('-created_at')` |
| join a foreign key | `.select_related('game')` |
| load a reverse list | `.prefetch_related('players')` |
| add a count column | `.annotate(total=Count('teams'))` |
| one summary value | `.aggregate(highest=Max('round_number'))` |
| create a row | `Model.objects.create(...)` |
| change one column | `obj.save(update_fields=['status'])` |
| group writes | `with transaction.atomic():` |
| show a message | `messages.error(request, '...')` |
| send the user onward | `redirect('name', pk=...)` |
| guard a page | `@organizer_required` |
| guard one object | ownership helper |
| render a page | `render(request, 'x.html', {...})` |

---

## 12. Revision summary

- 16 hand-written functions: 12 domain functions (4 in `bracket.py`, 4 in `standings.py`, plus `game_order_key`, `is_organizer`, `is_captain` and the signal receiver) and 4 ownership helpers.
- `filter` returns a QuerySet; `get` returns one row or raises.
- `select_related` joins; `prefetch_related` runs a second query.
- `annotate` adds a column per row; `aggregate` returns one dict.
- Forms validate through `clean_<field>` and `clean`.
- Eight QuerySet capabilities are absent by design, and each absence has a consequence.

---

## Practice questions

1. What does `game_order_key` return for `'Valorant'`?
2. What is the difference between `annotate` and `aggregate`, with one ArenaZ example of each?
3. Which method turns a missing row into a 404?
4. Which two message levels does ArenaZ use?
5. What does `save(update_fields=['status'])` do differently from `save()`?
6. Which form hook validates one field, and which validates several together?
7. Which decorator preserves a function's name when wrapped?
8. Name three methods that are absent and one consequence of each absence.
9. What does `get_status_display()` return for `'registration_open'`?
10. Which function computes the dict of points per team?

---

## Answers

1. `(0, 'valorant')` — Valorant is first in `GAME_ORDER`.
2. `annotate` adds a value to each row (`game_list` counts teams per game); `aggregate` returns one dict for the whole query (`advance_winner` gets the highest round).
3. `get_object_or_404`.
4. `messages.success` and `messages.error`.
5. It writes only that column instead of every column.
6. `clean_<field>()` for one field; `clean()` for several together.
7. `functools.wraps`.
8. `update()` — no bulk updates, every write passes through `save()`; `select_for_update()` — no row lock, so the last write wins; `PROTECT` — deletes cascade instead of being blocked.
9. `'Registration Open'`.
10. `earned_points()` in `tournaments/standings.py`.
