# ArenaZ - Database and Models

This file explains the real tables and fields in `db.sqlite3`.

---

## 1. What SQLite is

SQLite is a database that lives in one file. ArenaZ uses `db.sqlite3` in the project folder.

- No server to start.
- No username or password for the database.
- Good for one user and small data.
- Not good for many writers at the same time.

Django talks to SQLite through `django.db.backends.sqlite3` from `config/settings.py`.

---

## 2. Tables in the database

ArenaZ tables, plus the tables Django adds:

| Table | Created by |
|---|---|
| `auth_user` | Django auth |
| `auth_group`, `auth_permission`, `auth_user_groups`, `auth_user_user_permissions` | Django auth |
| `django_admin_log` | Django admin |
| `django_content_type` | Django |
| `django_migrations` | Django |
| `django_session` | Django sessions |
| `accounts_profile` | ArenaZ |
| `teams_game`, `teams_team`, `teams_player` | ArenaZ |
| `tournaments_tournament`, `tournaments_registration`, `tournaments_match` | ArenaZ |

Django names a table `appname_modelname` in lowercase.

Current row counts in the saved database:

| Table | Rows |
|---|---|
| `auth_user` | 14 |
| `teams_team` | 13 |
| `teams_player` | 65 |
| `teams_game` | 10 |
| `tournaments_tournament` | 1 |
| `tournaments_registration` | 8 |
| `tournaments_match` | 7 |

---

## 3. `Profile` (`accounts/models.py:7`)

| Field | Type | Required | Default | Relationship |
|---|---|---|---|---|
| `id` | BigAutoField | auto | auto | primary key |
| `user` | OneToOneField → User | yes | none | CASCADE, `related_name='profile'` |
| `role` | CharField(20) | yes | `'captain'` | choices: organizer, captain |

- One user, one profile. Enforced by a unique index on `user_id`.
- `user.profile` gives the profile.
- `profile.user` gives the user.
- Delete the user: the profile row goes too.
- Validation: `choices` limits the text to two values.
- The only way a role changes today is the admin page, because no public form accepts a role.

---

## 4. `Game` (`teams/models.py:42`)

| Field | Type | Required | Default | Rules |
|---|---|---|---|---|
| `id` | BigAutoField | auto | auto | primary key |
| `name` | CharField(100) | yes | none | unique |
| `team_size` | PositiveIntegerField | yes | 5 | 0 or more |

- `unique=True` on `name` creates a unique index. Two games cannot share a name.
- `Meta.ordering = ['name']` means `Game.objects.all()` comes back alphabetical.
- `art` is not a database field. It is a Python property that reads `GAME_ART`.

The ten rows come from migrations `0002`, `0003` and `0004`.

---

## 5. `Team` (`teams/models.py:57`)

| Field | Type | Required | Default | Relationship |
|---|---|---|---|---|
| `id` | BigAutoField | auto | auto | primary key |
| `name` | CharField(100) | yes | none | none |
| `game` | ForeignKey → Game | yes | none | CASCADE, `related_name='teams'` |
| `captain` | ForeignKey → User | yes | none | CASCADE, `related_name='teams'` |
| `created_at` | DateTimeField | auto | now | `auto_now_add=True` |

Constraint: `unique_team_name_per_game` on `(name, game)`.

Why this constraint and not `unique=True` on `name`? Two different games can each have a team called "Titans". Inside one game, names must differ.

Reverse accessors:

- `game.teams.all()` - teams of one game.
- `user.teams.all()` - teams a user captains.
- `team.players.all()` - the roster.
- `team.registrations.all()` - tournament entries.

---

## 6. `Player` (`teams/models.py:83`)

| Field | Type | Required | Relationship |
|---|---|---|---|
| `id` | BigAutoField | auto | primary key |
| `team` | ForeignKey → Team | yes | CASCADE, `related_name='players'` |
| `in_game_name` | CharField(100) | yes | none |

Constraint: `unique_player_name_per_team` on `(team, in_game_name)`.

A player is not a login account. A player is just a name inside a roster. Only the captain logs in.

---

## 7. `Tournament` (`tournaments/models.py:7`)

| Field | Type | Required | Default | Relationship |
|---|---|---|---|---|
| `id` | BigAutoField | auto | auto | primary key |
| `name` | CharField(150) | yes | none | none |
| `game` | ForeignKey → Game | yes | none | CASCADE, `related_name='tournaments'` |
| `organizer` | ForeignKey → User | yes | none | CASCADE, `related_name='tournaments'` |
| `maximum_teams` | PositiveIntegerField | yes | 8 | none |
| `status` | CharField(20) | yes | `'draft'` | choices |
| `champion` | ForeignKey → Team | no | none | SET_NULL, `related_name='championships'` |
| `created_at` | DateTimeField | auto | now | `auto_now_add=True` |

Status values: `draft`, `registration_open`, `registration_closed`, `ongoing`, `completed`.

`champion` is the only field that can be empty by design. `null=True` allows `NULL` in SQLite. `blank=True` allows the admin form to leave it empty.

Generic relation names:

- `game.tournaments` - events for one game.
- `user.tournaments` - events run by one organizer.
- `team.championships` - titles won by one team.

---

## 8. `Registration` (`tournaments/models.py:58`)

| Field | Type | Required | Default | Relationship |
|---|---|---|---|---|
| `id` | BigAutoField | auto | auto | primary key |
| `tournament` | ForeignKey → Tournament | yes | none | CASCADE, `related_name='registrations'` |
| `team` | ForeignKey → Team | yes | none | CASCADE, `related_name='registrations'` |
| `status` | CharField(20) | yes | `'pending'` | choices |
| `registered_at` | DateTimeField | auto | now | `auto_now_add=True` |

Constraint: `unique_registration_per_tournament` on `(tournament, team)`.

This is the **join table** between teams and tournaments. A team enters many events. An event holds many teams. The `Registration` row carries extra data: the status and the entry time.

That makes it a join table with a payload, sometimes called an association object.

---

## 9. `Match` (`tournaments/models.py:86`)

| Field | Type | Required | Relationship |
|---|---|---|---|
| `id` | BigAutoField | auto | primary key |
| `tournament` | ForeignKey → Tournament | yes | CASCADE, `related_name='matches'` |
| `round_number` | PositiveIntegerField | yes | none |
| `match_number` | PositiveIntegerField | yes | none |
| `team_a` | ForeignKey → Team | no | SET_NULL, `matches_as_team_a` |
| `team_b` | ForeignKey → Team | no | SET_NULL, `matches_as_team_b` |
| `winner` | ForeignKey → Team | no | SET_NULL, `matches_won` |
| `score_a` | PositiveIntegerField | no | none |
| `score_b` | PositiveIntegerField | no | none |
| `status` | CharField(20) | yes | choices: pending, ready, bye, completed |
| `tiebreak_note` | CharField(200) | no | blank allowed |

Constraint: `unique_match_position_per_tournament` on `(tournament, round_number, match_number)`. This stops two matches from claiming the same slot in one bracket.

Three foreign keys to `teams_team` is why `related_name` is mandatory:

| From `Team` | Meaning |
|---|---|
| `matches_as_team_a` | matches where the team is in slot A |
| `matches_as_team_b` | matches where the team is in slot B |
| `matches_won` | matches the team won |

---

## 10. Relationship diagram

```
                 ┌──────────────┐
                 │ auth_user    │
                 │ (Django)     │
                 └──────┬───────┘
            1           │           1
        ┌───────────────┼────────────────┐
        │ 1:1           │ 1:many         │ 1:many
┌───────▼──────┐  ┌─────▼──────┐  ┌──────▼─────────┐
│ accounts_    │  │ teams_team │  │ tournaments_   │
│ profile      │  │ captain_id │  │ tournament     │
│ role         │  │ game_id    │  │ organizer_id   │
└──────────────┘  └─────┬──────┘  └──────┬─────────┘
                        │ 1:many         │ 1:many
                  ┌─────▼──────┐   ┌─────▼──────────────┐
                  │ teams_     │   │ tournaments_       │
                  │ player     │   │ registration       │
                  └────────────┘   │ team_id, status    │
                                   └─────┬──────────────┘
                                         │ many:1
                                   ┌─────▼──────┐
                                   │ teams_team │
                                   └────────────┘

┌────────────┐  1:many   ┌────────────────────┐  1:many  ┌───────────────┐
│ teams_game │──────────▶│ tournaments_       │─────────▶│ tournaments_  │
└─────┬──────┘           │ tournament         │          │ match         │
      │ 1:many           │ champion_id (0..1) │          │ team_a_id     │
      ▼                  └────────────────────┘          │ team_b_id     │
┌────────────┐                                           │ winner_id     │
│ teams_team │◀──────────────────────────────────────────┘
└────────────┘                   0..1 per slot
```

Read it like this:

- One game has many teams.
- One game has many tournaments.
- One user captains many teams.
- One user organizes many tournaments.
- One team has many players.
- One team has many registrations.
- One tournament has many registrations.
- One tournament has many matches.
- One team can be team_a, team_b or winner in many matches.
- One team can be champion of many tournaments.

There is **no** many-to-many field anywhere. `Registration` does the many-to-many job in an explicit table. There is **no** one-to-one other than `Profile.user`.

---

## 11. Primary keys, foreign keys, indexes

**Primary key**: the column that identifies a row. Every ArenaZ table has `id`, a `BigAutoField`, added automatically.

**Foreign key**: a column that stores the primary key of another table. `Team.game_id` stores a `game.id`.

**Index**: a lookup structure that makes searches fast. SQLite creates an index for:

- every primary key,
- every `unique=True` field,
- every `ForeignKey`,
- every `UniqueConstraint`.

So `Team.game_id`, `Team.captain_id`, `Registration.tournament_id`, `Match.tournament_id` and the match team columns all have indexes.

There is no extra `indexes = [...]` block in any model.

---

## 12. `null`, `blank` and empty strings

Two different ideas:

- `null=True` - the database may store `NULL`.
- `blank=True` - a form may leave the field empty.

On text fields Django prefers an empty string over `NULL`. That is why `Match.tiebreak_note` uses `blank=True` only.

On a `ForeignKey`, `blank=True` alone is not enough, because the database needs a value. That is why `team_a`, `team_b`, `winner` and `champion` use both `null=True` and `blank=True`.

---

## 13. `on_delete` in ArenaZ

| Relation | Rule | What it means |
|---|---|---|
| `Profile.user` | CASCADE | delete user → delete profile |
| `Team.game` | CASCADE | delete game → delete its teams |
| `Team.captain` | CASCADE | delete user → delete their teams |
| `Player.team` | CASCADE | delete team → delete its players |
| `Tournament.game` | CASCADE | delete game → delete its tournaments |
| `Tournament.organizer` | CASCADE | delete user → delete their tournaments |
| `Tournament.champion` | SET_NULL | delete team → champion becomes empty |
| `Registration.tournament` | CASCADE | delete event → delete its entries |
| `Registration.team` | CASCADE | delete team → delete its entries |
| `Match.tournament` | CASCADE | delete event → delete its matches |
| `Match.team_a`, `team_b`, `winner` | SET_NULL | delete team → the slot becomes empty |

`PROTECT` is not used anywhere in ArenaZ. Deletion is blocked in `team_delete()` by a Python check, not by a database rule.

That has a consequence worth knowing: an organizer deleting a tournament through the admin removes its registrations and matches. Deleting a team through the admin removes its registrations and empties its match slots.

---

## 14. How the data is queried

### Reading

```python
Game.objects.all()                      # every row, ordered by name
Game.objects.get(pk=3)                  # one row or Game.DoesNotExist
get_object_or_404(Game, pk=pk)          # one row or HTTP 404
Team.objects.filter(game=game)          # a QuerySet
Tournament.objects.exclude(status='draft')
Tournament.objects.filter(champion__isnull=False)
```

`__isnull=False` means "the champion is not empty".

### Following relations

```python
game.teams.all()
team.players.count()
registration.tournament.name
Tournament.objects.filter(game__name='Valorant')
```

The double underscore in `game__name` means "go through the game relation, then read name".

### Writing

```python
Registration.objects.create(tournament=tournament, team=team)
tournament.status = Tournament.REGISTRATION_OPEN
tournament.save(update_fields=['status'])
team.delete()
```

`create()` inserts and saves in one step. `save(update_fields=[...])` updates only those columns.

### Counting and aggregation

```python
Count('teams', distinct=True)
Max('round_number')
Tournament.objects.count()
```

`annotate` adds these values to each row. `aggregate` returns one value for the whole set.

### Transactions

Two writes that must succeed together:

```python
with transaction.atomic():
    match.save(...)
    advance_winner(match, winner)
```

If `advance_winner` raises an error, the match save is undone. `generate_bracket` uses the same block for all its inserts.

---

## 15. Stored value or calculated value?

This is a very common viva question.

| Value | Stored in the database? | Calculated where |
|---|---|---|
| team name, game, captain | yes | - |
| player name | yes | - |
| tournament status, capacity | yes | - |
| registration status | yes | - |
| match score and winner | yes | - |
| champion team | yes | - |
| approved team count | **no** | `Tournament.approved_count` |
| tournament full | **no** | `Tournament.is_full` |
| bracket exists | **no** | `Tournament.has_bracket` |
| team player count | **no** | `Team.player_count` |
| team roster ready | **no** | `Team.is_eligible()` |
| standings points, wins, losses | **no** | `compute_standings()` |
| placement and rank | **no** | `compute_standings()` |

The advantage of calculating standings: the table always matches the matches. There is no stale table to repair.

The cost: the calculation runs on every page view. With the current data size, that is cheap. With thousands of matches it would need caching.

---

## 16. Data integrity in ArenaZ

Rules enforced by the **database**:

- unique game name,
- unique team name inside one game,
- unique player name inside one team,
- one registration per team per tournament,
- one match per round and position in a tournament,
- non-negative team size, scores, rounds and match numbers.

Rules enforced by **Python views and forms**:

- capacity of 2 to 128,
- capacity not below the approved count,
- game cannot change after entries or players exist,
- exact roster size before entry,
- one entry per team, checked before the unique error could fire,
- approval only while registration is open or in draft,
- approval stops at capacity,
- bracket only after registration closes,
- no score on a bye or a completed match,
- scores needed for both teams,
- tie-break winner needed when scores and points are equal.

Both layers matter. The database cannot understand the tournament rules. The views alone cannot stop two identical rows written at the same moment.

---

## Concept clinic: `filter()` from zero

This section takes one method and explains it completely. Use the same pattern for every other method you meet.

### 1. What a database query is

A **query** is a question asked of the database: "which rows match this description?" The database reads its tables and returns the matching rows. A query never changes data when it is a `SELECT`.

### 2. What a QuerySet is

A **QuerySet** is Django's object that represents a query. It is not a list of rows. It is a *description* of rows, plus the ability to fetch them.

Three properties to remember:

| Property | Meaning | Consequence |
|---|---|---|
| lazy | no SQL runs until the result is needed | you can build a query in several steps for free |
| chainable | each method returns a new QuerySet | `filter().exclude().order_by()` reads left to right |
| cacheable | after it runs, the result is kept on that object | looping twice over the same variable runs SQL once |

### 3. What `filter()` does

`filter()` adds a `WHERE` condition to the query. It keeps only the rows that satisfy **all** conditions you give it.

### 4. Why it exists

Without it you would fetch every row and test them in Python. That moves work from the database (fast, indexed) to Python (slow, memory-heavy). With 7 matches it does not matter; with 70,000 it decides whether the page loads.

### 5. Syntax

```python
Model.objects.filter(field=value)
Model.objects.filter(field__lookup=value, other_field=value2)
```

| Part | Meaning |
|---|---|
| `Model` | the model class, e.g. `Match` |
| `.objects` | the default **manager**: the entry point for queries |
| `.filter(` | start the method call |
| `field=value` | a condition: column equals value |
| `field__lookup=value` | a condition with an operator: `__gt`, `__in`, `__contains`, `__isnull` |
| `,` | separates conditions; all must be true (AND) |
| `)` | end of the call; the result is a new QuerySet |

### 6. What it returns

A **QuerySet**, never a single object and never `None`. If nothing matches, you get an **empty QuerySet**. It is still a valid object: you can loop over it zero times, call `.count()` and get `0`, or call `.exists()` and get `False`.

### 7. A small independent example

Additional example, not from ArenaZ:

```python
class Book(models.Model):
    title = models.CharField(max_length=100)
    pages = models.IntegerField()

long_books = Book.objects.filter(pages__gt=300)
print(long_books.count())        # 3
for book in long_books:
    print(book.title)
```

### 8. The real ArenaZ example

`tournaments/standings.py:31`:

```python
matches = tournament.matches.filter(status=Match.COMPLETED)
```

`tournaments/views.py:46`:

```python
approved = registrations.filter(status=Registration.APPROVED)
```

`accounts/views.py:127`:

```python
Match.objects.filter(status=Match.READY)
.filter(Q(team_a__captain=request.user) | Q(team_b__captain=request.user))
```

### 9. Line by line

1. `tournament.matches` — the **reverse manager** created by `Match.tournament`'s `related_name='matches'`. It already means "all matches of this tournament".
2. `.filter(status=Match.COMPLETED)` — keep only completed ones. `Match.COMPLETED` is the string `'completed'`; the constant is used so a typo is impossible.
3. The result is assigned to `matches`. No SQL has run yet in a meaningful sense; it runs when the loop below iterates.

### 10. Expected behaviour

For the saved tournament, `filter(status=Match.COMPLETED)` returns only the completed matches. If none are completed, the loop body never runs and `totals` stays `{}`. `compute_standings` then returns rows with zero points, not an error.

### 11. Where it is used in ArenaZ

| File and line | Query | Purpose |
|---|---|---|
| `accounts/views.py:18` | `filter(status=REGISTRATION_OPEN)` | homepage featured events |
| `accounts/views.py:28` | `exclude(status=DRAFT)` | fill up to three cards |
| `accounts/views.py:127` | `filter(status=READY)` plus `Q` | captain's upcoming matches |
| `accounts/views.py:106` | `filter(organizer=request.user)` | organizer's own events |
| `tournaments/views.py:21` | `filter(status=COMPLETED, champion__isnull=False)` | champions archive |
| `tournaments/views.py:202` | `filter(captain=request.user, game=tournament.game)` | teams a captain may enter |
| `tournaments/standings.py:31` | `filter(status=COMPLETED)` | point totals |
| `tournaments/standings.py:46` | `filter(status=COMPLETED)` | standings rows |
| `tournaments/bracket.py:18` | `filter(tournament=match.tournament)` | highest round |

### 12. Common mistakes

| Mistake | Result | Fix |
|---|---|---|
| `filter(status='Completed')` | zero rows, no error | use the constant, values are lower case |
| `filter()` then `[0]` on an empty set | `IndexError` | test first, or use `first()` |
| expecting one object | you get a QuerySet | use `get()` for one row |
| `filter(x=1, y=2)` expecting OR | it means AND | use `Q(x=1) | Q(y=2)` |
| `filter(team=None)` | matches nothing as intended? no — warns | use `team__isnull=True` |
| filtering in Python after `.all()` | slow, loads everything | filter in the query |

### 13. `filter()` versus `get()`

| | `filter()` | `get()` |
|---|---|---|
| returns | QuerySet | one model instance |
| no match | empty QuerySet | `DoesNotExist` |
| many matches | all of them | `MultipleObjectsReturned` |
| typical use | lists, counts, loops | one known row |
| in ArenaZ | standings, dashboards | `advance_winner`'s next match |

### 14. Revision points

- A QuerySet is lazy; SQL runs on iteration.
- `filter()` is AND; `Q` objects give OR.
- Empty QuerySet is valid, not an error.
- `get()` is for exactly one row.
- Double underscore (`__`) reaches into relations and operators.

### 15. Practice

1. Write a query for all *ready* matches of one tournament.
2. Write a query for teams that have no players.
3. What does `Tournament.objects.filter(champion__isnull=True).count()` return?
4. Why is `filter(status='completed')` safer as `filter(status=Match.COMPLETED)`?
5. Rewrite `Match.objects.filter(status=Match.READY)` to include only matches with both teams known.

### 16. Answers

1. `Match.objects.filter(tournament=t, status=Match.READY)`.
2. `Team.objects.filter(players__isnull=True)` (or `annotate(Count('players')).filter(players__count=0)`).
3. The number of tournaments without a champion — including drafts and ongoing events.
4. The constant cannot be misspelled silently; a typo in a string returns zero rows without an error.
5. `Match.objects.filter(status=Match.READY, team_a__isnull=False, team_b__isnull=False)`.
