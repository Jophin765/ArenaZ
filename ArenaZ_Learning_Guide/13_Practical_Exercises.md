# 13 — Practical Exercises

**34 exercises, increasing difficulty.**
Hints are in section 5. Full solutions are in section 6. Try first; the struggle is the learning.

---

## 1. Safety rules for every exercise

| Rule | Why |
|---|---|
| Copy `db.sqlite3` before any exercise that writes | the saved data is evidence of your work |
| Prefer `manage.py test` and `manage.py shell` for experiments | the test database is temporary |
| Never run `flush` | it deletes all data |
| Keep a copy of the project folder before Exercises 18+ | easy rollback |
| Do not change `config/settings.py` unless the exercise says so | other exercises depend on it |
| One change at a time, then check | you learn which change did what |

All exercises assume:

```bash
cd /c/ArenaZ
./env/Scripts/python.exe manage.py shell     # for shell exercises
./env/Scripts/python.exe manage.py test      # to confirm nothing broke
```

---

## 2. Level 1 — Read and understand (1–12)

**Exercise 1.** Open `config/urls.py` and write down every URL prefix it mounts, in order.

**Exercise 2.** Open `teams/urls.py`. List every route in order and say which one would break if it were moved to the bottom.

**Exercise 3.** In the shell, list all games ordered by name, and print each name with its team size.

**Exercise 4.** In the shell, count teams per game and print `game name → count`. Do it with one annotated query.

**Exercise 5.** Print all teams whose roster is exactly full.

**Exercise 6.** Print the number of approved registrations for the only tournament.

**Exercise 7.** Print every match of that tournament with round, match number, teams, scores and status.

**Exercise 8.** Call `compute_standings()` for that tournament and print rank, team, points, wins, losses and placement.

**Exercise 9.** Print the SQL for `Match.objects.filter(status='ready')` and identify the `WHERE` clause.

**Exercise 10.** Open `templates/partials/nav.html` and explain, in writing, how the active link is chosen for `/teams/games/`.

**Exercise 11.** Trace `GET /tournaments/champions/` from `config/urls.py` to the template, writing each file and function.

**Exercise 12.** Read `tournaments/standings.py` and write the placement band for a team eliminated in round 1 of a 3-round bracket.

---

## 3. Level 2 — Small changes (13–22)

**Exercise 13.** Add a read-only "Games" count to the captain dashboard context and show it in the template.

**Exercise 14.** On the tournament detail page, show the number of rejected registrations.

**Exercise 15.** Add a `title` block override to `tournaments/champion_archive.html` if it is missing, following the pattern of the other pages.

**Exercise 16.** Change the empty-state text on the standings page from "No standings yet" to a sentence of your own.

**Exercise 17.** Add a valid CSS class to the `.faint` placement text so that "In contention" appears in a different colour. Put the rule in `components.css`.

**Exercise 18.** Write a view `team_roster_size(request, pk)` that returns plain text with the team name and its player count. Add a URL named `team_roster_size`. (Do this on a copy of the project if you are not comfortable reverting.)

**Exercise 19.** Add a `Player.__str__`-independent property `Player.team_name` and use it in `team_detail.html`.

**Exercise 20.** Make `team_list` show teams alphabetically by captain name instead of by team name. Do it in the view, not the model.

**Exercise 21.** Add a `help_text` to `TournamentForm.maximum_teams` explaining the 2–128 limit. Confirm it appears through `form_fields.html`.

**Exercise 22.** Make the bracket page show the total number of matches in the tournament, above the bracket.

---

## 4. Level 3 — Logic and features (23–34)

**Exercise 23.** Write a standalone Python function `slots_for(team_count)` that returns `(slots, byes, rounds)` and test it for 2, 3, 5, 8 and 9 teams. Do not import Django.

**Exercise 24.** Using `next_power_of_two`, print the first-round pairing plan for 6 teams as a list of tuples, with `None` for byes, in the same style as `generate_bracket`.

**Exercise 25.** Write the standings sort key as a separate function `standings_key(row, final)` and verify it produces the same order as `compute_standings` for the saved tournament.

**Exercise 26.** Add a "wins minus losses" value to each standings row in a copy of `compute_standings`, and show it in the table. Do not change the sort.

**Exercise 27.** Add a view that lists all completed matches of a tournament in reverse round order, limited to 10, and a template for it. Reuse the existing styles.

**Exercise 28.** In the shell (on a copy of the database), create a 4-team tournament, approve all four, generate the bracket, and record results until a champion exists. Then print the final standings.

**Exercise 29.** Prove the tie rule: on the copy, create a match with equal scores and equal earlier points, and show that `record_result` raises `ValueError` without a tie-break team.

**Exercise 30.** Write a test that checks `next_power_of_two` for 1, 2, 3, 8 and 9. Put it in `tournaments/test_rules.py` style, but in a scratch file if you prefer not to touch the project.

**Exercise 31.** Write a template filter-free solution for showing "3rd-4th" bands as separate words: change nothing in Python, only the template, and explain why this is the wrong place to do it.

**Exercise 32.** Add an organizer-only page that shows all pending registrations across the organizer's tournaments, in one query set with `select_related`.

**Exercise 33.** Find every place in the code where a `ValueError` can be raised, and list the exact rule message for each.

**Exercise 34.** Audit the project for missing `PROTECT` relations and write one paragraph explaining which single `on_delete` change would most reduce the risk of data loss, and why.

---

## 5. Hints

**1.** Four entries: `admin/`, `teams/`, `tournaments/`, and the root include for `accounts`.

**2.** `'games/'` and `'create/'` must stay above `'<int:pk>/'`; otherwise `games` would be treated as an id and give 404.

**3.**

```python
from teams.models import Game
for g in Game.objects.order_by('name'):
    print(g.name, g.team_size)
```

**4.** `Game.objects.annotate(total=Count('teams'))` — import `Count` from `django.db.models`.

**5.** Loop and compare `team.player_count == team.game.team_size`. `is_eligible()` already does the comparison.

**6.** `tournament.approved_count` is a property. It is a number, not a method call.

**7.** Start from `tournament.matches.all()`; the model's `Meta.ordering` already sorts by round and match number.

**8.** `from tournaments.standings import compute_standings`; rows are dictionaries with keys `rank`, `team`, `points`, `wins`, `losses`, `placement`.

**9.** `print(qs.query)`; the `WHERE` names the column `status` and the value `ready`.

**10.** `/teams/games/` contains both `/games` and `/teams/`. The Teams link is written with `and '/games' not in request.path` to prevent two active links.

**12.** Highest round is 3. `2 ** (3 - 1) + 1 = 5`, so `placement_band(5)` gives `(5, 8, '5th-8th')`.

**13.** Import `Game` in `accounts/views.py`, add `'game_total': Game.objects.count()` to the context, then print `{{ game_total }}` in the dashboard template.

**14.** `registrations.filter(status=Registration.REJECTED).count()`; pass it as a context key.

**15.** Look at the first two lines of `bracket.html` for the pattern: `{% block title %}…{% endblock %}`.

**16.** Edit the text inside the `{% else %}` branch of the standings template. Keep the classes.

**17.** The template prints `<span class="faint">`. Add a more specific class such as `standings-table__placement` in the template and a rule for it in `components.css`. Remember `responsive.css` loads last.

**18.** Follow `team_detail`: `get_object_or_404`, build a string, return `HttpResponse(text)`. Import `HttpResponse` from `django.http`.

**19.** `@property` returning `self.team.name`; the template prints `{{ player.team_name }}`.

**20.** `Team.objects.select_related('game', 'captain').order_by('captain__username')`.

**21.** `help_text='Between 2 and 128 teams.'` on the field; the partial prints `{{ field.help_text }}`.

**22.** `{{ rounds|length }}` is rounds, not matches. Add a context value `match_total` in the view with `matches.count()`.

**23.** `slots = 1; while slots < team_count: slots *= 2`; `byes = slots - team_count`; `rounds = slots.bit_length() - 1` or `int(math.log2(slots))`.

**24.** First `byes` entries are `(team, None)`; the rest are paired two by two.

**25.** `return (row['placement_low'] or 99, -row['points'], -row['wins'], row['losses'], row['team'].name.lower())`.

**26.** Add `'diff': row['wins'] - row['losses']` where the row dict is created, and a `<th>`/`<td>` pair in the template.

**27.** Filter `status=Match.COMPLETED`, `order_by('-round_number', '-match_number')[:10]`. Reuse `results` from `tournament_detail`.

**28.** Use the same calls the views use: `Tournament.objects.create(...)`, `Registration.objects.create(..., status='approved')`, `generate_bracket(t)`, then `record_result(match, a, b)` for each ready match.

**29.** Call `record_result(match, 10, 10)` with no `tiebreak_team` where earlier points are equal; catch and print the `ValueError`.

**30.** `self.assertEqual(next_power_of_two(9), 16)` and so on.

**31.** A template `{% if %}` chain on the string would work, but the band text is produced by Python logic; duplicating it in the template splits one rule into two places.

**32.** `Registration.objects.filter(tournament__organizer=request.user, status=Registration.PENDING).select_related('tournament', 'team')`.

**33.** `grep` the word `raise` in `tournaments/`: five in `generate_bracket`, seven in `record_result`.

**34.** `Match.tournament` and `Registration.tournament` are the riskiest: changing `Tournament.champion` to `PROTECT` would block deleting a team that won an event, which is arguably correct history protection.

---

## 6. Solutions

### Solution 1

```python
urlpatterns = [
    path('admin/', admin.site.urls),
    path('teams/', include('teams.urls')),
    path('tournaments/', include('tournaments.urls')),
    path('', include('accounts.urls')),
]
```

Four entries. `admin/` first, then the two app prefixes, then the catch-all root include.

### Solution 2

```python
path('', views.team_list, name='team_list'),
path('games/', views.game_list, name='game_list'),
path('games/<int:pk>/', views.game_detail, name='game_detail'),
path('create/', views.team_create, name='team_create'),
path('players/<int:pk>/edit/', views.player_edit, name='player_edit'),
path('players/<int:pk>/delete/', views.player_delete, name='player_delete'),
path('<int:pk>/', views.team_detail, name='team_detail'),
path('<int:pk>/edit/', views.team_edit, name='team_edit'),
path('<int:pk>/delete/', views.team_delete, name='team_delete'),
path('<int:pk>/players/add/', views.player_add, name='player_add'),
```

If `'games/'` moved below `'<int:pk>/'`, `/teams/games/` would match `<int:pk>` first, fail to convert `games` to an integer, and return 404. The same applies to `create/` and `players/…`.

### Solution 3

```python
from teams.models import Game
for g in Game.objects.order_by('name'):
    print(f'{g.name} ({g.team_size}v{g.team_size})')
```

Output starts with: `Apex Legends (3v3)`, `Call of Duty (4v4)`, … and ends with `Valorant (5v5)`.

### Solution 4

```python
from django.db.models import Count
from teams.models import Game
for g in Game.objects.annotate(total=Count('teams')).order_by('name'):
    print(g.name, g.total)
```

One query, one row per game, including games with zero teams, because `annotate` uses a `LEFT OUTER JOIN`.

### Solution 5

```python
from teams.models import Team
for t in Team.objects.select_related('game'):
    if t.is_eligible():
        print(t.name, t.player_count, 'of', t.game.team_size)
```

`is_eligible()` reads `self.player_count == self.game.team_size`.

### Solution 6

```python
from tournaments.models import Tournament
t = Tournament.objects.first()
print(t.name, t.approved_count, 'of', t.maximum_teams)
```

`approved_count` is a property, so no brackets.

### Solution 7

```python
for m in t.matches.all():
    a = m.team_a.name if m.team_a else '—'
    b = m.team_b.name if m.team_b else '—'
    print(m.round_number, m.match_number, a, m.score_a, 'vs', m.score_b, b, m.status)
```

`Meta.ordering = ['round_number', 'match_number']` supplies the order.

### Solution 8

```python
from tournaments.standings import compute_standings
for row in compute_standings(t):
    print(row['rank'], row['team'].name, row['points'], row['wins'], row['losses'], row['placement'])
```

### Solution 9

```python
from tournaments.models import Match
print(Match.objects.filter(status='ready').query)
```

The `WHERE` clause is `WHERE "tournaments_match"."status" = ready`. The value is parameterised in the executed query; `.query` shows the template form.

### Solution 10

The Games link tests `{% if '/games' in request.path %}`. `/teams/games/` contains `/games`, so Games is active. The Teams link tests `{% if '/teams/' in request.path and '/games' not in request.path %}`, which is false here, so only one link is highlighted.

### Solution 11

```
config/urls.py        path('tournaments/', include('tournaments.urls'))
tournaments/urls.py   path('champions/', views.champion_archive, name='champion_archive')
tournaments/views.py  champion_archive(request)  → line 20
                      Tournament.objects.filter(status=COMPLETED, champion__isnull=False)
                      .select_related('game','champion').prefetch_related('champion__players')
                      Paginator(champions, 9).get_page(request.GET.get('page'))
templates/tournaments/champion_archive.html
```

### Solution 12

Round 1 of 3 → `highest = 3`, `eliminated_round = 1` → `2 ** (3 - 1) + 1 = 5` → `placement_band(5)` → `(5, 8, '5th-8th')`.

### Solution 13

`accounts/views.py`, `captain_dashboard`, add to the context:

```python
'game_total': Game.objects.count(),
```

Template: `<span class="hero__stat-value">{{ game_total }}</span>` inside a suitable card. Import `Game` — it is already imported at the top of the file.

### Solution 14

```python
'rejected_total': registrations.filter(status=Registration.REJECTED).count(),
```

Print it in the event page's registration panel.

### Solution 15

```django
{% block title %}Champions / ArenaZ{% endblock %}
```

Placed after `{% extends %}` and `{% load static %}`, before `{% block content %}`.

### Solution 16

```django
<h2 class="empty__title">The table appears after the first result</h2>
<p class="empty__text">Approved teams enter the bracket, and points arrive with completed matches.</p>
```

### Solution 17

Template: `<span class="faint standings-table__placement">{{ row.placement }}</span>`.
CSS in `components.css`:

```css
.standings-table__placement { color: var(--amber); }
```

Specificity: a class beats `.faint` only if it comes later or is more specific; adding the rule after `.faint` in a later file is the reliable route.

### Solution 18

```python
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from teams.models import Team

def team_roster_size(request, pk):
    team = get_object_or_404(Team.objects.select_related('game'), pk=pk)
    return HttpResponse(f'{team.name}: {team.player_count} of {team.game.team_size} players')
```

URL: `path('<int:pk>/roster-size/', views.team_roster_size, name='team_roster_size'),` above the catch-all `<int:pk>/` route.

### Solution 19

```python
@property
def team_name(self):
    return self.team.name
```

Template: `{{ player.team_name }}`. This adds one query per player unless the view uses `select_related('team')`.

### Solution 20

```python
teams = Team.objects.select_related('game', 'captain').prefetch_related('players').order_by('captain__username')
```

`captain__username` is a join plus a column: one `__` per hop.

### Solution 21

```python
maximum_teams = forms.IntegerField(
    min_value=2,
    max_value=128,
    help_text='Between 2 and 128 teams. The bracket rounds follow automatically.',
)
```

With a `ModelForm` you can instead set `help_text` in `__init__` or use `Meta.widgets`. The partial prints `{{ field.help_text }}` under the input.

### Solution 22

View:

```python
'match_total': matches.count(),
```

Template above the bracket:

```django
<p class="bracket__hint">{{ match_total }} matches in this bracket. Scroll sideways to follow every round.</p>
```

### Solution 23

```python
import math

def slots_for(team_count):
    slots = 1
    while slots < team_count:
        slots *= 2
    byes = slots - team_count
    rounds = int(math.log2(slots)) if slots > 1 else 0
    return slots, byes, rounds

for n in (2, 3, 5, 8, 9):
    print(n, slots_for(n))
```

Output:

```
2 (2, 0, 1)
3 (4, 1, 2)
5 (8, 3, 3)
8 (8, 0, 3)
9 (16, 7, 4)
```

### Solution 24

```python
teams = ['A', 'B', 'C', 'D', 'E', 'F']
size = 1
while size < len(teams):
    size *= 2
byes = size - len(teams)
pairs = []
remaining = teams[byes:]
for index in range(size // 2):
    if index < byes:
        pairs.append((teams[index], None))
    else:
        pairs.append((remaining[0], remaining[1]))
        remaining = remaining[2:]
print(pairs)
```

Output: `[('A', None), ('B', None), ('C', 'D'), ('E', 'F')]`.

### Solution 25

```python
def standings_key(row, final):
    if final:
        return (row['placement_low'] or 99, -row['points'], -row['wins'],
                row['losses'], row['team'].name.lower())
    return (-row['points'], -row['wins'], row['losses'], row['team'].name.lower())
```

Sorting with this key gives the same order as `compute_standings` for the same `final` flag.

### Solution 26

Where rows are created:

```python
rows[team_id] = {..., 'diff': 0}
```

After the match loop:

```python
for row in rows.values():
    row['diff'] = row['wins'] - row['losses']
```

Template: add a `+/-` column. The sort key is unchanged, so ranks stay the same.

### Solution 27

```python
@login_required
def recent_results(request, pk):
    tournament = get_object_or_404(Tournament, pk=pk)
    matches = (tournament.matches.filter(status=Match.COMPLETED)
               .select_related('team_a', 'team_b', 'winner')
               .order_by('-round_number', '-match_number')[:10])
    return render(request, 'tournaments/recent_results.html',
                  {'tournament': tournament, 'matches': matches})
```

Template: extend `base.html`, loop `matches`, print teams and scores. URL: `path('<int:pk>/results/', views.recent_results, name='recent_results'),`.

### Solution 28

```python
from django.contrib.auth.models import User
from teams.models import Game, Team
from tournaments.models import Tournament, Registration, Match
from tournaments.bracket import generate_bracket, record_result

game = Game.objects.first()
organizer = User.objects.filter(profile__role='organizer').first() or User.objects.first()
t = Tournament.objects.create(name='Practice Cup', game=game, organizer=organizer,
                              maximum_teams=4, status=Tournament.REGISTRATION_CLOSED)
for i in range(4):
    team = Team.objects.create(name=f'Practice {i}', game=game, captain=organizer)
    Registration.objects.create(tournament=t, team=team, status=Registration.APPROVED)
generate_bracket(t)
while True:
    match = t.matches.filter(status=Match.READY).first()
    if not match:
        break
    record_result(match, 3, 1)
print(t.status, t.champion)
```

Run this only on a **copy** of the database. Note that team names must be unique per game.

### Solution 29

```python
match = ...  # a ready match with equal earlier points
try:
    record_result(match, 5, 5)
except ValueError as e:
    print('Blocked:', e)
```

Message: `Scores are tied and earlier match points are equal. Choose the tie-break winner.`

### Solution 30

```python
from django.test import SimpleTestCase
from tournaments.bracket import next_power_of_two

class PowerTests(SimpleTestCase):
    def test_values(self):
        self.assertEqual(next_power_of_two(1), 1)
        self.assertEqual(next_power_of_two(2), 2)
        self.assertEqual(next_power_of_two(3), 4)
        self.assertEqual(next_power_of_two(8), 8)
        self.assertEqual(next_power_of_two(9), 16)
```

`SimpleTestCase` needs no database.

### Solution 31

```django
{% if 'Champion' in row.placement %}<span class="status status--completed">…
{% elif 'Runner' in row.placement %}…
{% elif '-' in row.placement %}<span class="faint">{{ row.placement }}</span>
```

It works, but it copies the band rules into the template. If Python changes the wording, the template silently shows the wrong style. Display logic belongs in Python when it encodes a rule.

### Solution 32

```python
@organizer_required
def pending_desk(request):
    pending = (Registration.objects
               .filter(tournament__organizer=request.user, status=Registration.PENDING)
               .select_related('tournament', 'team', 'team__captain')
               .order_by('tournament__created_at', 'registered_at'))
    return render(request, 'tournaments/pending_desk.html',
                  {'pending': pending})
```

Superusers would need the same bypass used in `organizer_dashboard` to see everything.

### Solution 33

`generate_bracket`:
1. `'This tournament already has a bracket.'`
2. `'Close registration before you generate the bracket.'`
3. `'The bracket can start only after registration closes.'`
4. `'At least two approved teams are needed.'`

`record_result`:
5. `'Enter both scores.'`
6. `'Scores cannot be negative.'`
7. `'This match already has a result.'`
8. `'A bye match does not take a score.'`
9. `'Both teams must be known before you enter a score.'`
10. `'Scores are tied and earlier match points are equal. Choose the tie-break winner.'`

### Solution 34

The riskiest relations are `Match.tournament` and `Registration.tournament` for history, and `Team.game` for structure. Changing `Team.game` to `PROTECT` stops an admin from deleting a game that still has teams, which prevents the largest cascade in the schema (game → teams → players → registrations → matches → tournaments). `Tournament.champion` as `PROTECT` would protect champion history but would block deleting a past champion team. The single highest-value change is `Team.game` → `PROTECT`.

---

## 7. Self-assessment

| Score | Meaning |
|---|---|
| 1–12 done | you can read the project |
| 13–22 done | you can change the project safely |
| 23–34 done | you can reason about the logic and its risks |

If Exercise 28 felt easy, you understand the model layer. If Exercise 25 felt easy, you understand the standings algorithm.

---

## 8. What to do next

1. Re-do the exercises you needed hints for, with the book closed.
2. Then answer Chapter 12 aloud.
3. Then run the demo from Chapter 19.
