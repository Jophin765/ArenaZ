# ArenaZ - Python Complete Guide

This file explains every handwritten Python file. For each part you get:

1. what it does,
2. why it exists,
3. its input and output,
4. who calls it,
5. the Python and Django ideas it uses.

Line numbers come from the real files. They can move if the file changes.

---

## 0. The Python ideas you meet in ArenaZ

| Idea | Real example in ArenaZ |
|---|---|
| Variable | `size = next_power_of_two(len(teams))` in `tournaments/bracket.py` |
| String | `'draft'`, `f'{self.team} in {self.tournament}'` |
| Integer | `maximum_teams`, `round_number`, `score_a` |
| Boolean | `is_full`, `is_authenticated`, `blocked` |
| List | `STATUS_CHOICES`, `GAME_ORDER`, `rounds` |
| Tuple | `('Apex Legends', 3)` in migration 0004 |
| Dictionary | `GAME_ART`, `totals`, `summary` |
| Set | ArenaZ does **not** use a set |
| Function | `game_order_key()` |
| Parameter and argument | `generate_bracket(tournament)` |
| Return value | `return 1, 1, 'Champion'` |
| Class and object | `class Tournament(models.Model)` |
| Inheritance | `class SignupForm(UserCreationForm)` |
| Property | `@property def approved_count` |
| Import | `from django.db import transaction` |
| Exception | `raise ValueError(...)` and `except ValueError as error` |
| if / elif / else | status checks in every view |
| for loop | `for match in matches:` |
| while loop | `while size < value:` in `next_power_of_two` |
| continue | inside `compute_standings` |
| break | ArenaZ does **not** use `break` |
| List comprehension | `[item.pk for item in open_tournaments]` |
| Lambda | `.sort(key=lambda game: game_order_key(game.name))` |
| Decorator | `@login_required`, `@property`, `@receiver` |
| Context manager | `with transaction.atomic():` |
| QuerySet | `Tournament.objects.filter(...)` |
| Aggregation | `Count('teams')`, `Max('round_number')` |

---

## 1. `manage.py`

```python
def main():
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(...) from exc
    execute_from_command_line(sys.argv)
```

- Input: the words you type after `python manage.py`, held in `sys.argv`.
- Output: runs one Django command.
- Concept: environment variable, `try/except`, `raise ... from`, function, `if __name__ == '__main__':`.
- `os.environ.setdefault` sets the settings module only if it is not set already.
- `execute_from_command_line` reads `sys.argv` and finds the matching command.

Django did not write this file by itself. `startproject` generated it.

---

## 2. `accounts/models.py`

### 2.1 `Profile` starts at line 7

```python
class Profile(models.Model):
    ORGANIZER = 'organizer'
    CAPTAIN = 'captain'
    ROLE_CHOICES = [
        (ORGANIZER, 'Organizer'),
        (CAPTAIN, 'Captain'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=CAPTAIN)
```

- Purpose: store one role for one user.
- Why: Django's `User` has no role field. ArenaZ needs captains and organizers.
- `ORGANIZER` and `CAPTAIN` are **class attributes** used as constants. Writing `Profile.ORGANIZER` avoids typing `'organizer'` again.
- `OneToOneField` means one user has exactly one profile and one profile belongs to exactly one user.
- `on_delete=models.CASCADE` means: delete the user, and Django deletes the profile too.
- `related_name='profile'` gives the reverse link: `user.profile`.
- `choices=ROLE_CHOICES` limits the stored values and makes `get_role_display()` possible.
- `__str__` at line 18 returns text for the admin and the shell.

```python
def __str__(self):
    return f'{self.user.username} ({self.get_role_display()})'
```

An f-string puts values inside text. `get_role_display()` is created by Django from `choices`.

### 2.2 `is_organizer()` at line 22

```python
def is_organizer(user):
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    return Profile.objects.filter(user=user, role=Profile.ORGANIZER).exists()
```

- Input: a user object, which may be an anonymous visitor.
- Output: `True` or `False`.
- Order matters. An anonymous user has no profile, so the check comes first and returns early.
- A superuser counts as an organizer even without a profile.
- `filter(...).exists()` asks the database only "is there at least one row?" and returns a Boolean. It does not load the row.

### 2.3 `is_captain()` at line 30

Same shape. It returns `False` for anonymous users, then checks for `role=Profile.CAPTAIN`.

Note: an organizer is not a captain, because the profile holds one role only. `captain_required` therefore blocks organizers unless their profile role is captain.

### 2.4 `create_captain_profile()` at line 37

```python
@receiver(post_save, sender=User)
def create_captain_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance, role=Profile.CAPTAIN)
```

- `@receiver(post_save, sender=User)` is a **signal**. Django sends a signal after a user is saved.
- `created` is `True` only on the first save.
- Result: every new user gets a captain profile automatically.
- `**kwargs` collects any extra signal arguments.
- Consequence: a superuser made with `createsuperuser` also gets a captain profile. `is_organizer()` still returns `True` because of `is_superuser`.

---

## 3. `accounts/views.py`

Every view takes `request` and returns an `HttpResponse`. Most return `render(...)`.

### 3.1 `home()` at line 16

```python
open_tournaments = list(
    Tournament.objects.filter(status=Tournament.REGISTRATION_OPEN)
    .select_related('game', 'organizer', 'champion')
    .order_by('-created_at')[:3]
)
```

- `list(...)` runs the query immediately so it can be extended later.
- `.select_related(...)` joins the game, organizer and champion tables in the same query. Without it, the template would run one extra query per card.
- `[:3]` becomes `LIMIT 3`.
- `-created_at` means newest first.

```python
if len(open_tournaments) < 3:
    extra = (
        Tournament.objects.exclude(status=Tournament.DRAFT)
        .exclude(pk__in=[item.pk for item in open_tournaments])
        .select_related('game', 'organizer', 'champion')
        .order_by('-created_at')[: 3 - len(open_tournaments)]
    )
    open_tournaments += list(extra)
```

- The `pk__in=[...]` list comprehension builds the ids to skip.
- `3 - len(...)` is the number of extra cards still needed.
- `+=` extends the same list.

```python
teams = Team.objects.select_related('game').prefetch_related('players').order_by('-created_at')[:6]
```

- `prefetch_related('players')` runs one extra query for all players, then groups them in Python. This avoids six small queries.

```python
games = list(
    Game.objects.annotate(
        team_total=Count('teams', distinct=True),
        tournament_total=Count('tournaments', distinct=True),
    )
)
games.sort(key=lambda game: game_order_key(game.name))
```

- `annotate` adds a calculated column to each row.
- `distinct=True` stops double counting when more than one join is in play.
- `sort` with a `lambda` uses a fixed game order defined in `teams/models.py`, not alphabetical order.

The homepage also builds counts:

```python
champion_total=completed_query.count()
open_total=Tournament.objects.filter(status=Tournament.REGISTRATION_OPEN).count()
team_total=Team.objects.count()
```

`render` gets a dictionary. Each key becomes a template variable.

### 3.2 `signup_view()` at line 62

```python
if request.user.is_authenticated:
    return redirect('dashboard')
form = SignupForm(request.POST or None)
if request.method == 'POST' and form.is_valid():
    user = form.save()
    login(request, user)
    messages.success(request, 'Your account is ready.')
    return redirect('dashboard')
return render(request, 'accounts/signup.html', {'form': form})
```

- `request.POST or None` gives the form the posted data, or `None` on a GET request.
- `method == 'POST' and form.is_valid()` uses short-circuit logic: `is_valid()` runs only on POST.
- `login(request, user)` writes the user id into the session.
- `redirect('dashboard')` uses the **name** of a URL, not a hard path.
- On a GET request the code falls through to `render`, so the empty form shows.

### 3.3 `login_view()` at line 74

`AuthenticationForm(request, data=request.POST or None)`. The form needs `request` because it checks the user account. `form.get_user()` returns the authenticated user after `is_valid()`.

No `messages` call here. A wrong password shows as a form error.

### 3.4 `logout_view()` at line 84

```python
if request.method == 'POST':
    logout(request)
return redirect('home')
```

Logout happens only on POST. The navigation bar sends a small form with a CSRF token. This stops a random link from logging you out.

### 3.5 `dashboard()` at line 91

`@login_required` first. Then:

```python
if is_organizer(request.user):
    return redirect('organizer_dashboard')
return redirect('captain_dashboard')
```

One address, two destinations, decided by role.

### 3.6 `organizer_dashboard()` at line 98

```python
if request.user.is_superuser:
    tournaments = Tournament.objects.select_related('game').all()
else:
    tournaments = Tournament.objects.select_related('game').filter(organizer=request.user)
```

- A superuser sees every tournament. A normal organizer sees only their own.
- `summary` is a plain dictionary of counts. Each `filter(...).count()` is one small query.
- `Registration.objects.filter(tournament__in=tournaments, status=Registration.PENDING).count()` counts pending requests across those tournaments. The double underscore `__in` follows the foreign key.
- `recent_matches` uses `.exclude(status=Match.PENDING)` and `order_by('-pk')[:6]`.

### 3.7 `captain_dashboard()` at line 135

```python
teams = (
    Team.objects.filter(captain=request.user)
    .select_related('game')
    .annotate(player_total=Count('players'))
)
roster_ready = sum(1 for team in teams if team.player_total == team.game.team_size)
```

- `annotate(player_total=Count('players'))` counts players per team in the database.
- `sum(1 for ...)` is a generator expression inside `sum`. It counts the teams that are exactly full.

```python
upcoming_matches = (
    Match.objects.filter(status=Match.READY)
    .filter(Q(team_a__captain=request.user) | Q(team_b__captain=request.user))
    ...
)
```

- `Q` objects allow OR. Without `Q`, two `filter` calls would mean AND.
- `Q(team_a__captain=...)` walks Match → team_a → captain in one condition.

---

## 4. `accounts/forms.py`

```python
class SignupForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ('username', 'email')

    def clean_email(self):
        email = self.cleaned_data['email']
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('This email is already registered.')
        return email
```

- `UserCreationForm` already holds `password1` and `password2` and hashes the password in `save()`.
- `Meta.fields` adds the extra fields to the form.
- `email` is a **field override**. It replaces the default optional email with a required one.
- `clean_email` is a field cleaning method. Django calls it after the basic field check.
- `email__iexact` compares without letter case, so `A@x.com` and `a@x.com` are the same.
- `raise forms.ValidationError(...)` puts the message on the field.
- `return email` is required. A cleaner that returns `None` breaks the field.

Important: the form does not accept a role. A new account cannot choose organizer. `accounts/tests.py` even tests this.

---

## 5. `accounts/decorators.py`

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

- A decorator takes a function and returns a new function.
- `@wraps(view)` keeps the original name and docstring.
- `@login_required` runs first. An anonymous user is sent to the login page.
- A logged-in user without the role gets `PermissionDenied`, which Django turns into HTTP 403.
- `*args, **kwargs` pass the URL arguments, such as `pk`, through to the real view.
- `captain_required` at line 20 has the same shape.

How the two decorators apply: Python applies the lowest one first, so `@wraps(view)` prepares `wrapper`, and then `@login_required` wraps that result.

---

## 6. `teams/models.py`

### 6.1 `GAME_ART` at line 5 and `GAME_ORDER` at line 21

`GAME_ART` is a dictionary: lowercase game name → image path under `static/`.

It holds extra keys (`'counter strike 2'`, `'cs2'`, `'dota2'`) so a small spelling difference still finds the right picture.

`GAME_ORDER` is a list of the ten games in display order.

### 6.2 `game_order_key()` at line 35

```python
def game_order_key(name):
    key = name.strip().lower()
    if key in GAME_ORDER:
        return GAME_ORDER.index(key), key
    return len(GAME_ORDER), key
```

- Input: a game name as typed in the database.
- Output: a tuple used as a sort key.
- `strip().lower()` makes matching stable.
- `index()` finds the position. A tuple compares item by item: first the number, then the name.
- A game not in the list gets `len(GAME_ORDER)`, so it sorts after all known games, alphabetically among the unknown ones.

### 6.3 `Game` at line 42

| Field | Type | Required | Default | Rules |
|---|---|---|---|---|
| `id` | `BigAutoField` | auto | auto | primary key |
| `name` | `CharField(max_length=100)` | yes | none | `unique=True` |
| `team_size` | `PositiveIntegerField` | yes | `5` | cannot be negative |

- `Meta.ordering = ['name']` makes every plain query alphabetical.
- `art` at line 52 is a **property**: it looks like an attribute but runs a method. It returns the path or an empty string.

### 6.4 `Team` at line 57

| Field | Type | Required | Notes |
|---|---|---|---|
| `name` | `CharField(100)` | yes | unique only inside one game |
| `game` | `ForeignKey(Game)` | yes | `CASCADE`, `related_name='teams'` |
| `captain` | `ForeignKey(User)` | yes | `CASCADE`, `related_name='teams'` |
| `created_at` | `DateTimeField` | auto | `auto_now_add=True` |

`Meta.constraints` adds `unique_team_name_per_game` on `(name, game)`. Two games can both have a team called "Titans". One game cannot have two.

Methods:

```python
@property
def player_count(self):
    return self.players.count()

def is_eligible(self):
    return self.player_count == self.game.team_size

def is_full(self):
    return self.player_count >= self.game.team_size
```

- `is_eligible` needs an **exact** match. Five players for a three-player game is not eligible.
- `is_full` uses `>=` because it guards adding players.
- `self.players` works because of `related_name='players'`.

### 6.5 `Player` at line 83

Fields: `team` (foreign key, CASCADE, `related_name='players'`) and `in_game_name`.

`Meta.ordering = ['in_game_name']` and a unique constraint on `(team, in_game_name)`.

Important: the roster order in the template uses this ordering. `team_detail.html` marks the first player as "Captain" with `forloop.first`. That label is a display rule only. The captain is really the `Team.captain` user.

---

## 7. `teams/views.py`

### 7.1 `game_list()` at line 13

`annotate` with two `Count(..., distinct=True)` calls, then `sorted(games, key=lambda game: game_order_key(game.name))`.

`sorted` returns a new list and works on any iterable, not only QuerySets.

### 7.2 `game_detail()` at line 22

```python
game = get_object_or_404(Game, pk=pk)
teams = game.teams.select_related('captain').all()
tournaments = game.tournaments.select_related('organizer', 'champion').all()
```

- `get_object_or_404` returns the object or raises HTTP 404.
- `game.teams` and `game.tournaments` are reverse relations.

### 7.3 `team_list()` at line 33

`select_related('game', 'captain')` for the two foreign keys, `prefetch_related('players')` for the many side. The template then calls `team.player_count`, which does not hit the database again because the players are already loaded.

### 7.4 `team_detail()` at line 38

Loads one team, its players and its registrations. Computes `is_owner`:

```python
'is_owner': request.user.is_authenticated and team.captain_id == request.user.id
```

`captain_id` reads the stored id without loading the user object.

### 7.5 `get_owned_team()` at line 54

A helper, not a view list entry. It fetches a team and raises `PermissionDenied` if the logged-in user is not the captain.

### 7.6 `team_create()` at line 62

```python
form = TeamForm(request.POST or None)
if request.method == 'POST' and form.is_valid():
    team = form.save(commit=False)
    team.captain = request.user
    team.save()
```

- `commit=False` builds the object but does not write it.
- The captain is set from the session, never from the form. A user cannot send another captain id.
- `messages.success` stores a one-time message for the next page.

### 7.7 `team_edit()` at line 74

`TeamForm(request.POST or None, instance=team)` binds the form to an existing row. `form.save()` updates that row.

### 7.8 `team_delete()` at line 85

```python
active = team.registrations.filter(
    status__in=[Registration.PENDING, Registration.APPROVED],
).select_related('tournament')
```

- `status__in=[...]` matches either status.
- On GET the page shows a warning when `blocked` is true.
- On POST, if active registrations exist, the team is not deleted.
- `team.delete()` also deletes its players, because `Player.team` is CASCADE.

### 7.9 `get_owned_player()` at line 104

Checks `player.team.captain_id` against `request.user.id`.

### 7.10 `player_add()` at line 112

```python
if team.is_full():
    messages.error(request, f'This team already has {team.game.team_size} players.')
    return redirect('team_detail', pk=team.pk)
```

The limit check happens before the form is shown, so a full team never sees the add form.

`PlayerForm(request.POST or None, team=team)` passes the team into the form so duplicate-name checking is limited to that team.

### 7.11 `player_edit()` at line 132

`instance=player` plus `team=player.team`. The form's duplicate check excludes the player being edited:

```python
if self.instance.pk:
    others = others.exclude(pk=self.instance.pk)
```

### 7.12 `player_delete()` at line 147

Shows `confirm_delete.html`. On POST it deletes and returns to the team page.

---

## 8. `teams/forms.py`

### 8.1 `TeamForm` at line 6

`ModelForm` for `Team` with fields `name` and `game`. `clean()` blocks a game change once players exist:

```python
if self.instance.pk and game and game != self.instance.game:
    if self.instance.players.exists():
        raise forms.ValidationError('You cannot change the game of a team that has players.')
```

`self.instance.pk` is truthy only when editing. On create there is no row yet.

### 8.2 `PlayerForm` at line 20

`__init__` stores the team, then calls `super().__init__`. The team is used by `clean_in_game_name`:

- `strip()` removes spaces at both ends.
- An empty result raises an error.
- `in_game_name__iexact` catches `"Ghost"` and `"ghost"` as the same name.

The unique constraint on `(team, in_game_name)` is the last safety net. The form gives the friendly error first.

---

## 9. `tournaments/models.py`

### 9.1 `Tournament` at line 7

Status constants and `STATUS_CHOICES`:

```
draft, registration_open, registration_closed, ongoing, completed
```

| Field | Type | Required | Default | Notes |
|---|---|---|---|---|
| `name` | `CharField(150)` | yes | none | |
| `game` | `ForeignKey(Game)` | yes | none | CASCADE, `related_name='tournaments'` |
| `organizer` | `ForeignKey(User)` | yes | none | CASCADE, `related_name='tournaments'` |
| `maximum_teams` | `PositiveIntegerField` | yes | `8` | form limits 2 to 128 |
| `status` | `CharField(20)` | yes | `draft` | choices |
| `champion` | `ForeignKey(Team)` | no | none | `null=True`, `blank=True`, `SET_NULL` |
| `created_at` | `DateTimeField` | auto | | `auto_now_add=True` |

Why `SET_NULL` for the champion? A champion record should not stop an old team from being deleted. If the team goes away, the tournament keeps its history and the champion becomes empty.

Properties at lines 42, 46, 50 and 54:

```python
@property
def approved_registrations(self):
    return self.registrations.filter(status=Registration.APPROVED)

@property
def approved_count(self):
    return self.registrations.filter(status=Registration.APPROVED).count()

@property
def is_full(self):
    return self.approved_count >= self.maximum_teams

@property
def has_bracket(self):
    return self.matches.exists()
```

`has_bracket` tests for any match row. It is used in many templates to hide or show buttons.

### 9.2 `Registration` at line 58

Fields: `tournament` (CASCADE), `team` (CASCADE), `status` (pending, approved, rejected), `registered_at`.

Constraint: `unique_registration_per_tournament` on `(tournament, team)`. A team cannot register twice for one event, even after a rejection.

### 9.3 `Match` at line 86

| Field | Type | Required | Notes |
|---|---|---|---|
| `tournament` | `ForeignKey` | yes | CASCADE, `related_name='matches'` |
| `round_number` | `PositiveIntegerField` | yes | 1 is the first round |
| `match_number` | `PositiveIntegerField` | yes | position inside the round |
| `team_a` | `ForeignKey(Team)` | no | SET_NULL, `matches_as_team_a` |
| `team_b` | `ForeignKey(Team)` | no | SET_NULL, `matches_as_team_b` |
| `winner` | `ForeignKey(Team)` | no | SET_NULL, `matches_won` |
| `score_a` | `PositiveIntegerField` | no | `null=True` |
| `score_b` | `PositiveIntegerField` | no | `null=True` |
| `status` | `CharField(20)` | yes | pending, ready, bye, completed |
| `tiebreak_note` | `CharField(200)` | no | blank allowed |

Three foreign keys point to the same table `Team`. Django needs three different `related_name` values, otherwise the reverse names would clash.

Constraint: `unique_match_position_per_tournament` on `(tournament, round_number, match_number)`.

---

## 10. `tournaments/views.py`

### 10.1 `tournament_list()` at line 15

One query with `select_related('game', 'champion')`. Order comes from `Tournament.Meta.ordering = ['-created_at']`.

### 10.2 `champion_archive()` at line 20

```python
paginator = Paginator(champions, 9)
page_obj = paginator.get_page(request.GET.get('page'))
```

- `Paginator` splits a QuerySet into pages of nine.
- `get_page` is safe: a bad or missing page number gives page 1 or the last page, never an error.
- The context passes both `page_obj` and `tournaments`, because the template loops over `tournaments`.

### 10.3 `tournament_detail()` at line 39

```python
own_team_registered = registrations.filter(team__captain=request.user).exists()
can_register = (
    tournament.status == Tournament.REGISTRATION_OPEN
    and not tournament.is_full
    and not own_team_registered
    and Team.objects.filter(captain=request.user, game=tournament.game).exists()
)
```

`and` stops at the first false value. A closed tournament never runs the last query.

`is_owner` is also computed here so the template can show organizer buttons without extra queries in HTML.

### 10.4 `get_owned_tournament()` at line 74

Fetches the tournament, then raises `PermissionDenied` unless the user is the organizer or a superuser.

### 10.5 `tournament_create()` at line 82

`form.save(commit=False)`, set `organizer = request.user`, then `save()`. The owner always comes from the session.

### 10.6 `tournament_edit()` at line 98

First guard:

```python
if tournament.has_bracket:
    messages.error(request, 'You cannot edit a tournament that has a bracket.')
    return redirect('tournament_detail', pk=tournament.pk)
```

Then the normal `ModelForm` update.

### 10.7 `open_registration()` at line 116 and `close_registration()` at line 129

Both are POST-only in effect: the status changes inside `if request.method == 'POST'`. Any other method just redirects.

```python
tournament.save(update_fields=['status'])
```

`update_fields` writes only that column. It is faster and avoids touching other columns.

### 10.8 `registration_list()` at line 142

Loads registrations with team and team captain, and prefetches players. The template shows the roster count without extra queries.

### 10.9 `get_owned_registration()` at line 156

Same ownership check, one level deeper: the registration's tournament must belong to the user.

### 10.10 `approve_registration()` at line 167

Order of checks:

1. tournament status must be `draft` or `registration_open`;
2. the registration must not be approved already;
3. the tournament must not be full.

Only then `status = approved`.

### 10.11 `reject_registration()` at line 185

Only the status check. A rejection frees capacity, because `approved_count` counts approved rows only.

### 10.12 `register_team()` at line 199

The form limits the team choices, then the view checks again:

```python
if team.captain_id != request.user.id:      ...
elif team.game_id != tournament.game_id:    ...
elif not team.is_eligible():                ...
elif tournament.is_full:                    ...
elif Registration.objects.filter(...).exists(): ...
else:
    Registration.objects.create(tournament=tournament, team=team)
```

Server-side checks are essential. A user can post any id, even one the form never showed.

The new registration starts as `pending`, because that is the model default.

### 10.13 `generate_tournament_bracket()` at line 233

```python
try:
    generate_bracket(tournament)
except ValueError as error:
    messages.error(request, str(error))
else:
    messages.success(request, 'Bracket generated. The tournament is live.')
```

`try/except/else` is used here. The `else` block runs only when no exception occurred. `str(error)` turns the exception into readable text for the message.

### 10.14 `bracket()` at line 245

The grouping loop:

```python
rounds = []
for match in matches:
    if not rounds or rounds[-1]['number'] != match.round_number:
        rounds.append({'number': match.round_number, 'matches': []})
    rounds[-1]['matches'].append(match)
```

`rounds` is a list of dictionaries. `rounds[-1]` is the last dictionary. This builds one group per round in one pass, because the query is already ordered by round.

Round labels:

```python
total_rounds = len(rounds)
for index, round_item in enumerate(rounds):
    remaining = 2 ** (total_rounds - index)
    if remaining == 2:     label = 'Final'
    elif remaining == 4:   label = 'Semifinal'
    elif remaining == 8:   label = 'Quarterfinal'
    else:                  label = f'Round of {remaining}'
```

`enumerate` gives the position and the item. `2 ** n` is a power.

### 10.15 `standings()` at line 282

A small view: one tournament, then `compute_standings(tournament)`.

### 10.16 `enter_result()` at line 295

```python
if match.status in (Match.COMPLETED, Match.BYE):
    messages.error(...)
```

Then the form is built with `match=match` so the tie-break choices are the two real teams.

Inside the save:

```python
record_result(
    match,
    form.cleaned_data['score_a'],
    form.cleaned_data['score_b'],
    form.tiebreak_team(),
    form.cleaned_data['tiebreak_note'],
)
```

`cleaned_data` holds the checked values. The form method `tiebreak_team()` turns the posted id into a `Team` object or `None`.

The earlier points shown on the page come from:

```python
points = earned_points(match.tournament, exclude_match=match.pk)
```

---

## 11. `tournaments/bracket.py`

### 11.1 `next_power_of_two()` at line 10

```python
def next_power_of_two(value):
    size = 1
    while size < value:
        size *= 2
    return size
```

- Input: a count of teams.
- Output: 1, 2, 4, 8, 16, 32, 64 or 128.
- `while` repeats until the number is big enough.
- `size *= 2` is `size = size * 2`.
- For 5 teams the loop runs three times: 1 → 2 → 4 → 8.

### 11.2 `advance_winner()` at line 17

```python
total_rounds = Match.objects.filter(tournament=match.tournament).aggregate(
    highest=Max('round_number'),
)['highest']
```

- `aggregate` returns one dictionary for the whole set. `Max` reads the highest round.
- If the match is in the last round, the winner becomes the champion and the tournament is completed.

```python
next_match = Match.objects.get(
    tournament=match.tournament,
    round_number=match.round_number + 1,
    match_number=(match.match_number + 1) // 2,
)
```

- `//` is integer division.
- Match 1 and match 2 both feed next match 1. Match 3 and match 4 feed next match 2.
- Odd match numbers write to `team_a`; even numbers write to `team_b`.

```python
if next_match.team_a is not None and next_match.team_b is not None:
    next_match.status = Match.READY
```

A match becomes playable only when both teams are known.

### 11.3 `generate_bracket()` at line 40

Guards first:

- a bracket must not exist;
- the status must not be `registration_open`;
- the status must be `draft` or `registration_closed`;
- at least two approved teams are needed.

Then the whole write happens inside `with transaction.atomic():`. If any insert fails, every insert is rolled back. No half-built bracket is left behind.

Teams are read in registration order:

```python
teams = list(
    tournament.approved_registrations.select_related('team').order_by('registered_at', 'pk'),
)
teams = [registration.team for registration in teams]
```

The first approved teams get the byes.

### 11.4 `record_result()` at line 108

Validation:

- both scores must exist;
- scores cannot be negative;
- the match must not be completed or a bye;
- both teams must be known.

Winner logic:

```python
if score_a > score_b:        winner = match.team_a
elif score_b > score_a:      winner = match.team_b
else:
    totals = earned_points(match.tournament, exclude_match=match.pk)
    points_a = totals.get(match.team_a_id, 0)
    points_b = totals.get(match.team_b_id, 0)
    if points_a != points_b:
        winner = match.team_a if points_a > points_b else match.team_b
        note = f'Score tied. Earlier match points decided it: {points_a}-{points_b}.'
    else:
        if tiebreak_team is None or tiebreak_team.pk not in (match.team_a_id, match.team_b_id):
            raise ValueError(...)
        winner = tiebreak_team
        note = tiebreak_note.strip() or 'Score tied. The organizer resolved the tie.'
```

- `dict.get(key, 0)` gives zero for a team with no points.
- The current match is excluded so the tie-break uses earlier matches only.
- `tiebreak_team.pk not in (a, b)` proves the chosen team really plays this match.

The save block:

```python
match.save(update_fields=['score_a', 'score_b', 'winner', 'status', 'tiebreak_note'])
advance_winner(match, winner)
```

Both happen in one transaction. Either the result and the advance are saved, or neither.

---

## 12. `tournaments/standings.py`

### 12.1 `ordinal()` at line 6

```python
if 10 <= number % 100 <= 20:
    suffix = 'th'
else:
    suffix = {1: 'st', 2: 'nd', 3: 'rd'}.get(number % 10, 'th')
return f'{number}{suffix}'
```

- `10 <= number % 100 <= 20` is a chained comparison. It catches 11th, 12th and 13th.
- The dictionary `.get(..., 'th')` gives the default when the key is missing.

### 12.2 `placement_band()` at line 14

Returns `(low, high, text)` for a lowest possible placement:

| Lowest | Returns |
|---|---|
| 1 | `(1, 1, 'Champion')` |
| 2 | `(2, 2, 'Runner-up')` |
| 3 or 4 | `(3, 4, '3rd-4th')` |
| 5 to 8 | `(5, 8, '5th-8th')` |
| 9 to 16 | `(9, 16, '9th-16th')` |
| 17 to 32 | `(17, 32, '17th-32nd')` |
| other | `(lowest, lowest, ordinal(lowest))` |

### 12.3 `earned_points()` at line 30

```python
totals = {}
for match in matches:
    if match.team_a_id and match.score_a is not None:
        totals[match.team_a_id] = totals.get(match.team_a_id, 0) + match.score_a
```

A dictionary accumulates points per team id. The guard skips empty slots and unplayed matches.

### 12.4 `compute_standings()` at line 43

Steps:

1. Load completed matches.
2. Build the team set from approved registrations, then add any team that appears in a match.
3. If there are no teams, return an empty list.
4. Find the highest round with `Max`.
5. Create one row dictionary per team.
6. Loop matches: add points and played, add a win, add a loss, record the elimination round.
7. Decide the placement per team.
8. Sort with a key.
9. Add `rank` from 1.

The elimination record keeps the latest round:

```python
prior = rows[loser_id]['eliminated_round']
if prior is None or match.round_number > prior:
    rows[loser_id]['eliminated_round'] = match.round_number
```

The placement rule:

```python
low, high, text = placement_band(2 ** (highest - row['eliminated_round']) + 1)
row['placement'] = text if final else 'Eliminated'
```

`final` is `True` only when the tournament is completed and has a champion.

The sort:

```python
standings.sort(key=lambda item: (
    item['placement_low'] or 99,
    -item['points'],
    -item['wins'],
    item['losses'],
    item['team'].name.lower(),
))
```

- The minus sign reverses the order: higher points first.
- `or 99` replaces `None` with 99 so it can be compared.
- Name is the last tie-breaker, lowercased for a fair alphabetical order.

When the event is not final, a different key is used: points, wins, losses, name.

---

## 13. `tournaments/forms.py`

### 13.1 `TournamentForm` at line 8

`clean_maximum_teams` checks three things: at least 2, at most 128, and not below the number already approved.

`clean` checks a game change while registrations exist.

### 13.2 `RegistrationForm` at line 36

One field: `team`. The queryset starts as `Team.objects.none()` — empty on purpose — and `__init__` fills it:

```python
def __init__(self, *args, teams=None, **kwargs):
    super().__init__(*args, **kwargs)
    if teams is not None:
        self.fields['team'].queryset = teams
```

This stops the form from listing every team in the database.

### 13.3 `MatchResultForm` at line 45

Fields: `score_a`, `score_b` (both integers, minimum 0), `tiebreak` (choice, optional), `tiebreak_note` (text, optional).

`__init__` builds the tie-break choices from the two real teams, with an empty "Automatic" option first.

`clean` rejects a tie-break choice when the scores are not equal.

`tiebreak_team()` converts the posted string id back to a `Team` object. If it finds no match it returns `None`.

---

## 14. `admin.py` files

They do not change behaviour. They change the staff screens.

- `accounts/admin.py` uses `ProfileInline` to show the role inside the user page. It unregisters the plain `User` admin and registers `ArenaUserAdmin`.
- `teams/admin.py` puts players inside the team page with `TabularInline`.
- `tournaments/admin.py` puts registrations inside the tournament page.

`@admin.register(Model)` is a decorator that registers the admin class in one line.

---

## 15. Migrations as Python

A migration is a normal Python file with a `Migration` class.

- `dependencies` says which migration must run first.
- `operations` is a list of steps.
- `migrations.CreateModel`, `AddField`, `AlterField` change the structure.
- `migrations.RunPython(add_games, migrations.RunPython.noop)` runs Python. The second argument is the reverse step. Here reversing does nothing.

The seed functions use `apps.get_model('teams', 'Game')` rather than importing `Game` directly. This is the correct migration style: it uses the model as it was at that point in history.

---

## 16. Concept clinic: `@property`

### 1. Topic name

`@property`: a method that is read like an attribute.

### 2. What it means

A decorator that turns a method into a **computed attribute**. You write `def approved_count(self):` but read `tournament.approved_count`, with no brackets.

### 3. Why it exists

Some values are not stored but can always be calculated: how many players a team has, how many approved entries a tournament has, which image belongs to a game. A property gives that calculation a name, so templates and views read naturally and the rule lives in one place.

### 4. Beginner explanation

A normal attribute is a box with a value in it. A property is a small machine that looks like a box. Each time you open it, the machine runs and gives you a fresh value.

### 5. Syntax

```python
@property
def name(self):
    return expression
```

### 6. Each part

| Part | Meaning |
|---|---|
| `@property` | the decorator that changes how the method is used |
| `def` | still an ordinary method definition |
| `self` | the instance |
| the body | must `return` a value |

### 7. Small independent example

Additional example, not from ArenaZ:

```python
class Rectangle:
    def __init__(self, width, height):
        self.width = width
        self.height = height

    @property
    def area(self):
        return self.width * self.height

r = Rectangle(3, 4)
print(r.area)      # 12, no brackets
```

### 8. The ArenaZ example

`teams/models.py:73`:

```python
@property
def player_count(self):
    return self.players.count()
```

`tournaments/models.py:46`:

```python
@property
def approved_count(self):
    return self.registrations.filter(status=Registration.APPROVED).count()
```

### 9. Line by line

1. `self.players` — the reverse manager from `Player.team`'s `related_name='players'`.
2. `.count()` — a SQL `COUNT(*)` for that team only.
3. The value is returned fresh each time the property is read.

### 10. Expected behaviour

Reading `team.player_count` runs one query. Reading it three times in one template runs three queries. That is the cost of the convenience.

### 11. Where it is used in ArenaZ

| Property | File | Used by |
|---|---|---|
| `player_count` | `teams/models.py:73` | team cards, champion cards, `is_eligible`, `is_full` |
| `is_eligible` (method) | `teams/models.py:76` | `register_team` |
| `is_full` (method) | `teams/models.py:79` | `player_add` |
| `art` | `teams/models.py:53` | every game card |
| `approved_registrations` | `tournaments/models.py:42` | bracket generation setup |
| `approved_count` | `tournaments/models.py:46` | capacity meter, pages |
| `is_full` | `tournaments/models.py:50` | `register_team`, `approve_registration` |
| `has_bracket` | `tournaments/models.py:54` | edit guard, template flags |

### 12. Common mistakes

| Mistake | Result |
|---|---|
| `team.player_count()` | `TypeError: 'int' object is not callable` |
| forgetting `@property` | templates print a bound method |
| a property that saves data | side effects hidden in a read |
| a property used in a loop over 1,000 rows | 1,000 queries |

### 13. Related concepts

`@cached_property` (Django) stores the value after the first read; `select_related`/`prefetch_related` reduce the cost before the property runs.

### 14. Revision points

- A property is read without brackets.
- It runs every time it is read.
- It must return a value.
- It is for calculation, not for writing.

### 15. Practice

1. Write a property `win_rate` that returns wins divided by played, or `0` when played is `0`.
2. Why can a property not be used in `filter()`?
3. What does `{{ tournament.is_full }}` print?

### 16. Answers

1. `@property def win_rate(self): return self.wins / self.played if self.played else 0` (values would come from elsewhere).
2. `filter()` becomes SQL; a Python property does not exist in SQL. Use `annotate` instead.
3. `True` or `False`, because Django prints booleans as text in templates.

---

## 17. Concept clinic: exceptions and the rule layer

ArenaZ throws `ValueError` in `bracket.py` and catches it in `views.py`. Why this pair?

1. **The rule belongs to the logic.** Anyone can call `record_result`: a view, a test, the shell. The rule must hold for all of them.
2. **The message belongs to the user.** Only the view knows about `messages` and redirects.
3. **The type is deliberate.** `ValueError` means "the value is not acceptable". `PermissionDenied` would mean "you may not". `DoesNotExist` comes from the database.

```python
try:
    record_result(match, a, b, tiebreak, note)
except ValueError as error:
    messages.error(request, str(error))
else:
    messages.success(request, 'Result saved.')
    return redirect('bracket', pk=match.tournament_id)
```

Three outcomes:

| Outcome | What the user sees |
|---|---|
| success | green notice, bracket page |
| rule violation | red notice with the exact rule, form still open |
| unexpected error | HTTP 500 and a traceback in the server window |

---

## 18. Practice questions for Chapter 02

1. What is the difference between `return` and `print`?
2. What does `f'{self.team} in {self.tournament}'` produce?
3. Why does `is_organizer` check `is_authenticated` first?
4. What does `**kwargs` collect in `create_captain_profile`?
5. Why is `created` needed in that signal?
6. What does `super().clean()` do in a form?
7. Why can `teams = [r.team for r in teams]` be confusing?
8. What is the difference between `range(1, 5)` and `range(1, 5 + 1)`?
9. What does a `for ... else` do? Does ArenaZ use it?
10. Why is `None` a better default than `[]` for a parameter?

### Answers

1. `return` gives a value to the caller and ends the function; `print` writes text to the screen and the function continues.
2. The team name, the word "in", and the tournament name, e.g. `Falcons in Winter Cup`.
3. An anonymous user has no `Profile`, and the check is cheap and clear; also `AnonymousUser.is_superuser` is `False`.
4. The extra keyword arguments Django passes to every signal receiver, such as `raw` and `using`.
5. The signal fires on **every** save; without `created`, each edit would try to create a second profile.
6. It runs the parent's validation and returns the cleaned data, so the subclass adds rules without losing the parent's.
7. The name `teams` first holds registrations, then teams; a reader must track the change.
8. `range(1, 5)` gives 1–4; `range(1, 6)` gives 1–5, which is why the code writes `range(2, rounds + 1)`.
9. It runs the `else` block only if the loop finished without `break`. ArenaZ does not use it.
10. A list default is created once and shared by every call, so appends leak between calls.
