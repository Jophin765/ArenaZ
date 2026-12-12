# 17 — SQLite and SQL Basics

**Purpose:** understand the database file, the tables inside it, and the SQL that Django writes for you.
**Why it matters:** a Django developer who cannot read SQL cannot debug a slow page or a wrong count.

---

## 1. What a database is

A **database** is an organised store of data. A **relational database** stores data in **tables**.

| Word | Meaning | ArenaZ example |
|---|---|---|
| table | one kind of thing | all teams |
| row (record) | one thing | Team Alpha |
| column (field) | one property | `name` |
| primary key | the unique id of a row | `id = 7` |
| foreign key | a column that points to another table's primary key | `game_id = 3` |
| index | a lookup structure that makes searches fast | automatic index on foreign keys |
| constraint | a rule the data must obey | team name unique per game |

A **relational** database links tables with keys instead of repeating data. A team stores `game_id = 3`; the game's name lives once in `teams_game`.

---

## 2. SQLite

SQLite is a relational database engine that stores the whole database in **one file**: `db.sqlite3`.

| Property | Consequence for ArenaZ |
|---|---|
| one file | easy to copy, easy to back up, easy to lose |
| no server process | nothing to install or start |
| one writer at a time | writes queue; no two transactions write at once |
| type affinity | columns accept values that look like the declared type |
| built into Python | Django needs no extra driver |

The `DATABASES` setting points at it:

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}
```

`BASE_DIR` is the project folder, so the database is always the file next to `manage.py`, whatever folder you start the server from.

### 2.1 Why SQLite is right here, and where it stops

Right for: one developer, a demo, a viva, a few hundred rows.
Stops at: many simultaneous writers, large data, several servers. Then you move to PostgreSQL; the Django code barely changes because the ORM hides the SQL.

---

## 3. The tables in ArenaZ

Seven model tables, plus Django's own tables.

### 3.1 ArenaZ tables

| Table | Rows now | Purpose |
|---|---|---|
| `accounts_profile` | 14 | one role per user |
| `teams_game` | 10 | the game catalogue |
| `teams_team` | 13 | squads |
| `teams_player` | 65 | rosters |
| `tournaments_tournament` | 1 | events |
| `tournaments_registration` | 8 | team entries |
| `tournaments_match` | 7 | bracket matches |

### 3.2 Django's own tables

| Table | Holds |
|---|---|
| `auth_user` | accounts, password hashes |
| `auth_group`, `auth_permission`, `auth_user_groups`, `auth_user_user_permissions` | permissions |
| `django_session` | sessions (who is logged in) |
| `django_admin_log` | admin actions |
| `django_content_type` | model registry for permissions |
| `django_migrations` | which migrations have run |

`django_migrations` is how Django knows not to re-run a migration.

### 3.3 Shapes, in text

```
teams_game
  id            integer  primary key
  name          varchar(100)  unique
  team_size     integer  positive

teams_team
  id            integer  primary key
  name          varchar(100)
  game_id       integer  → teams_game.id
  captain_id    integer  → auth_user.id
  created_at    datetime
  UNIQUE (name, game_id)

teams_player
  id            integer  primary key
  team_id       integer  → teams_team.id
  in_game_name  varchar(100)
  UNIQUE (team_id, in_game_name)

accounts_profile
  id      integer  primary key
  user_id integer  → auth_user.id, unique
  role    varchar(20)   'captain' | 'organizer'

tournaments_tournament
  id             integer  primary key
  name           varchar(150)
  game_id        integer  → teams_game.id
  organizer_id   integer  → auth_user.id
  maximum_teams  integer  positive, default 8
  status         varchar(20)  default 'draft'
  champion_id    integer  → teams_team.id, nullable
  created_at     datetime

tournaments_registration
  id            integer  primary key
  tournament_id integer  → tournaments_tournament.id
  team_id       integer  → teams_team.id
  status        varchar(20)  default 'pending'
  registered_at datetime
  UNIQUE (tournament_id, team_id)

tournaments_match
  id            integer  primary key
  tournament_id integer  → tournaments_tournament.id
  round_number  integer  positive
  match_number  integer  positive
  team_a_id     integer  → teams_team.id, nullable
  team_b_id     integer  → teams_team.id, nullable
  winner_id     integer  → teams_team.id, nullable
  score_a       integer  positive, nullable
  score_b       integer  positive, nullable
  status        varchar(20)  default 'pending'
  tiebreak_note varchar(200)
  UNIQUE (tournament_id, round_number, match_number)
```

Read `→` as "is a foreign key to".

`_id` is the column name Django gives a foreign key. The field is called `game` in Python; the column is `game_id`. This is why `compute_standings` uses `match.team_a_id` — it reads the raw number without loading the related team object.

---

## 4. The five SQL verbs

| Verb | Job | Django equivalent |
|---|---|---|
| `SELECT` | read rows | `filter()`, `get()`, `all()` |
| `INSERT` | add a row | `create()`, `save()` on a new object |
| `UPDATE` | change a row | `save()` on an existing object, `update()` |
| `DELETE` | remove a row | `delete()` |
| `CREATE` / `ALTER` / `DROP` | change structure | migrations |

ArenaZ writes no SQL by hand. Every query comes from the ORM.

---

## 5. `SELECT` in detail

### 5.1 Read everything

```sql
SELECT * FROM teams_game;
```

`*` means "all columns". Django: `Game.objects.all()`.

### 5.2 Choose columns

```sql
SELECT name, team_size FROM teams_game;
```

Django: `Game.objects.values_list('name', 'team_size')`.

### 5.3 Filter rows

```sql
SELECT * FROM tournaments_match WHERE status = 'ready';
```

Django: `Match.objects.filter(status=Match.READY)`.

### 5.4 Combine conditions

```sql
SELECT * FROM tournaments_tournament
WHERE status = 'registration_open' AND champion_id IS NULL;
```

Django: `Tournament.objects.filter(status=Tournament.REGISTRATION_OPEN, champion__isnull=True)`.

Conditions in `filter()` separated by commas mean **AND**. For OR you need `Q` objects — `accounts/views.py` uses `Q(team_a__captain=request.user) | Q(team_b__captain=request.user)`.

### 5.5 Sort

```sql
SELECT * FROM tournaments_match ORDER BY round_number, match_number;
```

Django: `Match.objects.order_by('round_number', 'match_number')`, or the model's `Meta.ordering`.

`ORDER BY x DESC` is newest/highest first. Django: `.order_by('-created_at')` — a leading minus means descending.

### 5.6 Limit

```sql
SELECT * FROM teams_team ORDER BY created_at DESC LIMIT 6;
```

Django: `Team.objects.order_by('-created_at')[:6]`.

### 5.7 Count

```sql
SELECT COUNT(*) FROM teams_team;
```

Django: `Team.objects.count()`. This is also what `approved_count` runs.

### 5.8 Aggregate with a name

```sql
SELECT MAX(round_number) AS highest FROM tournaments_match WHERE tournament_id = 1;
```

Django: `tournament.matches.aggregate(highest=Max('round_number'))['highest']`.

This is how `advance_winner` learns how many rounds the tournament has.

### 5.9 Search with a pattern

```sql
SELECT * FROM auth_user WHERE username LIKE 'jo%';
```

Django: `User.objects.filter(username__startswith='jo')`. Case-insensitive: `__istartswith`. Contains: `__contains` / `__icontains`.

### 5.10 Range checks

```sql
SELECT * FROM tournaments_tournament WHERE maximum_teams >= 8 AND maximum_teams <= 32;
```

Django: `Tournament.objects.filter(maximum_teams__range=(8, 32))`.
Also `__gt`, `__gte`, `__lt`, `__lte`, `__in`, `__isnull`.

---

## 6. `JOIN`: reading two tables at once

ArenaZ's captain dashboard needs matches where the captain owns team A or team B. In SQL:

```sql
SELECT m.*
FROM tournaments_match AS m
JOIN teams_team AS a ON a.id = m.team_a_id
JOIN teams_team AS b ON b.id = m.team_b_id
WHERE m.status = 'ready'
  AND (a.captain_id = 4 OR b.captain_id = 4);
```

Django writes the same thing from:

```python
Match.objects.filter(status=Match.READY).filter(
    Q(team_a__captain=request.user) | Q(team_b__captain=request.user)
)
```

The double underscore `team_a__captain` means "follow the `team_a` foreign key, then its `captain` column". Each `__` is one hop.

### 6.1 `select_related` makes the join eager

```python
Tournament.objects.select_related('game', 'organizer', 'champion')
```

`select_related` adds the joined tables to the **same** query, so `tournament.game.name` needs no extra query. Without it, printing 10 tournaments and their games would run 11 queries (one for the list, ten for the games). This is the "N+1 query problem".

### 6.2 `prefetch_related` for many rows

```python
completed_query.select_related('game', 'champion').prefetch_related('champion__players')
```

`champion__players` is a reverse relation with **many** rows per champion. `select_related` cannot do that; `prefetch_related` runs one extra query and stitches the results in Python. Two queries instead of 1 + N.

---

## 7. `INSERT`

```sql
INSERT INTO teams_player (team_id, in_game_name) VALUES (3, 'Shadow');
```

Django, two ways:

```python
Player.objects.create(team=team, in_game_name='Shadow')   # build + save in one call

player = Player(team=team, in_game_name='Shadow')          # build
player.save()                                              # insert
```

`bracket.py` uses the second form because it sets nine fields and reads the result:

```python
Match.objects.create(
    tournament=tournament,
    round_number=1,
    match_number=index,
    team_a=team_a,
    team_b=None,
    winner=team_a,
    status=Match.BYE,
)
```

---

## 8. `UPDATE`

```sql
UPDATE tournaments_tournament SET status = 'ongoing' WHERE id = 1;
```

Django:

```python
tournament.status = Tournament.ONGOING
tournament.save(update_fields=['status'])
```

`update_fields` writes **only** that column. Without it, Django writes every column of the row. The narrow version is faster and avoids overwriting a field that another request changed at the same moment.

Bulk form:

```python
Match.objects.filter(tournament=t).update(status='pending')
```

This runs one SQL statement for all matching rows and does **not** call `save()` or send signals. ArenaZ does not use it.

---

## 9. `DELETE`

```sql
DELETE FROM teams_team WHERE id = 7;
```

Django: `team.delete()`.

What happens to related rows is decided by `on_delete`:

| Rule | Effect | In ArenaZ |
|---|---|---|
| `CASCADE` | delete the children too | `Team.game`, `Team.captain`, `Player.team`, `Registration.*`, `Match.tournament` |
| `SET_NULL` | set the column to `NULL` | `Tournament.champion`, `Match.team_a/team_b/winner` |
| `PROTECT` | refuse the delete | **not used** |
| `SET_DEFAULT`, `DO_NOTHING` | other behaviours | not used |

So `game.delete()` deletes its teams → their players → their registrations → their matches → and the tournaments of that game. `team.delete()` deletes its players, registrations and matches, and any tournament it had won keeps the row but `champion_id` becomes `NULL`.

`team_delete` blocks the view when an active registration exists, because otherwise the team would vanish from a live tournament:

```python
active = team.registrations.filter(status__in=[Registration.PENDING, Registration.APPROVED])
```

This is an application-level guard, not a database rule. The admin can still delete such a team.

---

## 10. Transactions

A **transaction** groups writes so that all succeed or none do.

```python
with transaction.atomic():
    match.score_a = score_a
    ...
    match.save(update_fields=[...])
    advance_winner(match, winner)
```

Why here? Recording a result touches the match row **and** the next match row, and possibly the tournament row. If the process died between the two writes, the bracket would show a score with no winner advanced — an inconsistent bracket. `atomic()` prevents that.

SQLite supports transactions, and Django uses them by default for each request too.

---

## 11. Constraints and indexes

### 11.1 Unique constraints in ArenaZ

| Constraint name | Columns | Stops |
|---|---|---|
| `unique_team_name_per_game` | `(name, game_id)` | two "Falcons" in Valorant |
| `unique_player_name_per_team` | `(team_id, in_game_name)` | the same nickname twice in one team |
| `unique_registration_per_tournament` | `(tournament_id, team_id)` | registering the same team twice |
| `unique_match_position_per_tournament` | `(tournament_id, round_number, match_number)` | two matches in the same slot |

Two teams with the same name in **different** games are allowed, because the constraint includes `game_id`.

A constraint is enforced by the database, so it holds even if code forgets to check. Forms and views check first to give a friendly message; the constraint is the last line of defence.

### 11.2 Indexes

Django creates an index on every foreign key and on every unique constraint. It does not index `status` or `created_at` by default. With 7 matches this is irrelevant. With 100,000 matches, `filter(status='ready')` would want an index.

---

## 12. Reading SQL that Django generates

Two safe ways, without changing the project:

```bash
./env/Scripts/python.exe manage.py shell
```

```python
from teams.models import Game
print(Game.objects.filter(team_size=5).query)
```

`str(queryset.query)` shows the SQL. It is read-only.

The SQL for `game_list`'s annotation is roughly:

```sql
SELECT teams_game.id, teams_game.name, teams_game.team_size,
       COUNT(DISTINCT teams_team.id) AS team_total,
       COUNT(DISTINCT tournaments_tournament.id) AS tournament_total
FROM teams_game
LEFT OUTER JOIN teams_team ON teams_team.game_id = teams_game.id
LEFT OUTER JOIN tournaments_tournament ON tournaments_tournament.game_id = teams_game.id
GROUP BY teams_game.id
ORDER BY teams_game.name;
```

- `LEFT OUTER JOIN` keeps games that have no teams (a plain `JOIN` would drop them).
- `COUNT(DISTINCT ...)` avoids double counting when both joins multiply rows.
- `GROUP BY` collapses each game to one row.

That single query replaces what would otherwise be 1 + 2×10 queries.

---

## 13. SQL versus ORM: when to use which

| Task | ORM | SQL |
|---|---|---|
| normal reads and writes | yes | no |
| complex reports | possible | often clearer |
| bulk update of many rows | `.update()` | `UPDATE` |
| schema change | migrations | avoid |

Rule for this project: **always the ORM**. ArenaZ never executes raw SQL, and that keeps it portable to another database.

---

## 14. Common mistakes

| Mistake | Symptom | Cause |
|---|---|---|
| comparing a field to `None` with `=` | no rows | SQL needs `IS NULL`; Django's `__isnull` writes it |
| forgetting `select_related` | slow pages, many queries | N+1 queries |
| double counting after a join | inflated totals | missing `distinct=True` |
| `get()` on many rows | `MultipleObjectsReturned` | should be `filter()` |
| `get()` on no rows | `DoesNotExist` | should be `get_object_or_404` |
| deleting without a guard | orphaned bracket | no `PROTECT` |
| editing `db.sqlite3` by hand | broken schema | migrations own the schema |
| assuming `save()` writes one column | overwritten concurrent change | use `update_fields` |

---

## 15. Revision summary

- SQLite = one file, no server, one writer at a time.
- 7 ArenaZ tables + Django's own tables.
- `id` is the primary key; `x_id` is a foreign key column.
- `SELECT` reads; `WHERE` filters; `ORDER BY` sorts; `LIMIT` cuts.
- `JOIN` combines tables; `__` in Django follows a relation.
- `select_related` = join; `prefetch_related` = second query.
- `CASCADE` deletes children; `SET_NULL` clears the link; `PROTECT` is absent.
- Four unique constraints protect the data.
- `transaction.atomic()` keeps related writes together.

---

## 16. Practice questions

1. What is the difference between a primary key and a foreign key?
2. Which file holds the whole database?
3. How many rows are in `teams_player` right now?
4. Write the Django query for "all matches with status ready".
5. What does `team_a__captain` mean in a filter?
6. What is the difference between `select_related` and `prefetch_related`?
7. What happens to `Match.score_a` when its tournament is deleted?
8. Which constraint stops a team registering twice in one tournament?
9. Why does `record_result` use `transaction.atomic()`?
10. What does `save(update_fields=['status'])` change?

---

## 17. Answers

1. A primary key uniquely identifies a row in its own table; a foreign key holds another table's primary key to create a link.
2. `db.sqlite3`, in the project root.
3. 65.
4. `Match.objects.filter(status=Match.READY)`.
5. Follow the `team_a` relation, then its `captain` field — two hops, joined by SQL.
6. `select_related` joins in the same query for single-value relations; `prefetch_related` runs a separate query for multi-row relations.
7. The whole match row is deleted, because `Match.tournament` uses `CASCADE`; `score_a` goes with it.
8. `unique_registration_per_tournament` on `(tournament_id, team_id)`.
9. Because it writes the match and then advances the winner to the next match or the champion field; the block keeps both writes consistent.
10. Only the `status` column of that row.
