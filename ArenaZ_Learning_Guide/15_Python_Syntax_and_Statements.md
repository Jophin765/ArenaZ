# 15 — Python Syntax and Statements

**Purpose:** a working reference for every Python construct that appears in ArenaZ.
**How to use it:** read Chapter 02 first for the teaching version. Come back here when you meet a symbol and need a short answer.

---

## 1. Five languages, one project

| Language | Marker | Example | Runs |
|---|---|---|---|
| Python | indentation, `:` at the end of a block line | `for match in matches:` | on the server |
| Django template | `{% %}` and `{{ }}` | `{% for match in matches %}` | on the server, while building HTML |
| HTML | `<tag>` | `<td>{{ match.score_a }}</td>` | in the browser |
| CSS | `selector { property: value; }` | `.match__score { color: #fff; }` | in the browser |
| SQL | keywords in capitals | `SELECT * FROM tournaments_match;` | in SQLite |

Rule of thumb: if a line starts with `<`, it is HTML. If it contains `{%` or `{{`, it is Django template. If it ends with `:` and the next line is indented, it is Python.

---

## 2. Indentation

Python uses **indentation** (spaces at the start of a line) to show which lines belong together. ArenaZ uses **4 spaces** per level. Tabs would break it.

```python
if match.status == Match.BYE:
    raise ValueError('A bye match does not take a score.')
```

- The `if` line ends with `:`.
- The next line is indented 4 spaces. It runs only when the condition is true.

**Common mistakes**

- Mixing tabs and spaces: `TabError`.
- Forgetting the `:`: `SyntaxError: expected ':'`.
- Indenting after a line that does not open a block: `IndentationError: unexpected indent`.

---

## 3. Comments

```python
# This is a comment. Python ignores it.
```

ArenaZ's source files contain almost no comments; the code is meant to read clearly. This textbook, however, is full of comments — those live in Markdown, not in the project.

---

## 4. Variables and assignment

A **variable** is a name for a value.

```python
size = next_power_of_two(len(teams))   # tournaments/bracket.py:60
byes = size - len(teams)               # line 61
rounds = int(math.log2(size))          # line 62
```

| Part | Meaning |
|---|---|
| `size` | the name |
| `=` | assignment: "store the value on the right in the name on the left" |
| `next_power_of_two(len(teams))` | the value, here a function call |

Python has no type declaration. A name can hold any type, and can be rebound:

```python
teams = list(...)                                   # a list of Registration objects
teams = [registration.team for registration in teams]  # now a list of Team objects
```

`bracket.py` does exactly this at lines 55–58. The name is reused for a different kind of content. This works, but it makes the code harder to read; a clearer name would be `registrations` then `teams`.

**Naming rules**

- Letters, digits and underscores only; cannot start with a digit.
- Case-sensitive: `Team` (the class) is not `team` (a variable).
- Convention: `snake_case` for variables and functions, `CapWords` for classes, `UPPER_CASE` for constants (`GAME_ART`, `GAME_ORDER`, `STATUS_CHOICES`).

---

## 5. Data types used in ArenaZ

| Type | Example in ArenaZ | Notes |
|---|---|---|
| `int` | `maximum_teams = 8`, `round_number` | whole numbers |
| `str` | `'draft'`, `'Valorant'` | text, single or double quotes |
| `bool` | `True`, `False` | result of comparisons |
| `None` | `champion = None`, `team_b=None` | "no value" |
| `list` | `GAME_ORDER`, `teams = [...]` | ordered, changeable |
| `tuple` | `(team_a, None)`, `STATUS_CHOICES` items | ordered, unchangeable |
| `dict` | `GAME_ART`, `totals`, the template context | key → value |
| `set` | not used directly in ArenaZ | unordered, unique |
| model instance | `match`, `tournament`, `team` | a database row |
| QuerySet | `Match.objects.filter(...)` | lazy list of rows |

### 5.1 `None` is not `0` and not `''`

A bye match has `score_a = None` — no score has been entered. A real 0–0 score has `score_a = 0`. ArenaZ distinguishes them:

```python
{% if match.score_a is not None %}{{ match.score_a }}{% else %}&ndash;{% endif %}
```

If you tested `{% if match.score_a %}` the 0 would show as a dash, which is a real bug. Chapter 16 explains `is not None`.

---

## 6. Operators

### 6.1 Arithmetic

| Operator | Meaning | Example | Result |
|---|---|---|---|
| `+` | add / concatenate | `2 + 3` | `5` |
| `-` | subtract | `size - len(teams)` | byes count |
| `*` | multiply / repeat | `size *= 2` | doubles |
| `/` | true division (float) | `7 / 2` | `3.5` |
| `//` | floor division | `size // 2` | `4` |
| `%` | remainder (modulo) | `match.match_number % 2` | `1` for odd |
| `**` | power | `2 ** round_number` | 2, 4, 8 … |

The `%` operator drives two key ideas:

- `match_number % 2 == 1` → odd match numbers feed `team_a` of the next match (`bracket.py:34`).
- `10 <= number % 100 <= 20` → the "teen" exception in `ordinal()` (`standings.py:7`).

### 6.2 Comparison

`==` equal, `!=` not equal, `<` `>` `<=` `>=`.

```python
if tournament.status != Tournament.REGISTRATION_OPEN:
```

One `=` assigns. Two `==` compare. Writing `if x = 1:` is a `SyntaxError`.

### 6.3 Boolean

`and`, `or`, `not`. Short-circuit: `and` stops at the first `False`.

```python
if next_match.team_a is not None and next_match.team_b is not None:
```

If `team_a` is `None`, Python never evaluates the second test. Safe.

### 6.4 Membership

`in` tests membership: `if key in GAME_ORDER`, `if '/games' in request.path`. `not in` is the opposite.

### 6.5 Identity

`is` and `is not` compare **object identity**, not value.

- `x is None` — correct and idiomatic.
- `x == None` — works but is discouraged.
- `match.winner.pk == match.team_a.pk` — compare **values** with `==`, because `pk` is an integer.

### 6.6 Chained comparison

`10 <= number % 100 <= 20` means `10 <= n` **and** `n <= 20`. Python allows this; most languages do not.

---

## 7. Strings

### 7.1 Quotes and f-strings

```python
name = 'ArenaZ'
message = f'This team already has {team.game.team_size} players.'
```

An **f-string** starts with `f` and puts expressions inside `{ }`. ArenaZ uses f-strings in messages and in `__str__`:

```python
return f'{self.team} in {self.tournament}'      # tournaments/models.py:83
```

### 7.2 String methods used in ArenaZ

| Method | What it does | ArenaZ use |
|---|---|---|
| `.strip()` | remove spaces at both ends | `name.strip().lower()` |
| `.lower()` | make lower case | `GAME_ART.get(self.name.strip().lower(), '')` |
| `.exists()` | (QuerySet, not string) | duplicate checks |
| `.format()` | older substitution | not used |
| `.join()` | glue a list | not used |

`GAME_ART` is keyed in lower case, so `'Valorant'.strip().lower()` becomes `'valorant'` and finds the artwork. That single line explains why the dictionary keys are lower case.

### 7.3 Slicing

```python
teams[byes:]        # from index `byes` to the end
{{ team.name|slice:":2" }}   # template filter: first two characters
```

`[start:stop]` takes characters or items. `[2:]` means "from index 2 onward".

---

## 8. Conditions

```python
if match.status == Match.COMPLETED:
    raise ValueError('This match already has a result.')
elif match.status == Match.BYE:
    raise ValueError('A bye match does not take a score.')
else:
    ...
```

`if` / `elif` / `else` chain, evaluated top to bottom; the first true branch runs.

### 8.1 Truthiness

These are **falsy**: `False`, `None`, `0`, `0.0`, `''`, `[]`, `{}`, empty QuerySet (when tested with `if queryset:`).

These are **truthy**: everything else, including `'0'` and `[0]`.

```python
if not teams:
    return []
```

This is short for `if len(teams) == 0:`. It runs for an empty list, empty dict or empty QuerySet.

### 8.2 Ternary expression

```python
row['placement'] = text if final else 'Eliminated'
```

Read as: "use `text` when `final` is true, otherwise `'Eliminated'`". One line instead of four.

### 8.3 `in` with a tuple

```python
if tournament.status not in (Tournament.DRAFT, Tournament.REGISTRATION_CLOSED):
    raise ValueError('The bracket can start only after registration closes.')
```

This is `tournaments/bracket.py:50`. Membership in a tuple is the compact way to write "not one of these values".

---

## 9. Loops

### 9.1 `for` over a list

```python
for match in bye_winners:
    advance_winner(match, match.team_a)
```

### 9.2 `for` with `range()`

```python
for index in range(first_round_matches):
```

`range(n)` gives `0, 1, …, n-1`. That is why the code tests `if index < byes` and later adds 1 when storing `match_number`:

```python
for index, (team_a, team_b) in enumerate(first_round_pairs, start=1):
```

### 9.3 `enumerate()`

`enumerate(iterable, start=1)` gives pairs of `(number, item)`. ArenaZ uses it to number matches from 1, which matches how a bracket is read by humans.

### 9.4 `for` with unpacking

```python
for index, (team_a, team_b) in enumerate(first_round_pairs, start=1):
```

Each item is a tuple of two teams, unpacked into two names in one step.

### 9.5 `while`

```python
size = 1
while size < value:
    size *= 2
```

`next_power_of_two(5)` → 1, 2, 4, 8. Stops when `size >= 5`. Chapter 06 works this through.

### 9.6 `break` / `continue`

ArenaZ uses **neither**. Every loop runs to its natural end. (`continue` does appear in `compute_standings`, at `if match.winner_id is None: continue` — it skips the rest of that iteration.)

### 9.7 Nested loops

```python
for round_number in range(2, rounds + 1):
    matches_in_round = size // (2 ** round_number)
    for match_number in range(1, matches_in_round + 1):
        Match.objects.create(...)
```

Outer loop: rounds. Inner loop: matches in that round. The count halves each round: 4, 2, 1 for an 8-team bracket.

---

## 10. Functions

```python
def placement_band(lowest):
    if lowest == 1:
        return 1, 1, 'Champion'
    ...
```

| Part | Meaning |
|---|---|
| `def` | "define a function" |
| `placement_band` | the name |
| `(lowest)` | the parameter list |
| `:` | start of the body |
| `return 1, 1, 'Champion'` | gives back a **tuple** of three values |

### 10.1 Default parameters

```python
def earned_points(tournament, exclude_match=None):
```

Callers may omit `exclude_match`. If omitted, it is `None`, and the `if exclude_match is not None:` branch is skipped.

⚠️ Never use a mutable default such as `def f(items=[])`. The list is created once and shared between calls. ArenaZ avoids this; `None` is used as the default and replaced inside.

### 10.2 Keyword arguments

```python
points = earned_points(match.tournament, exclude_match=match.pk)
```

`exclude_match=match.pk` is a keyword argument: the name is written at the call site, so the order does not matter and the code reads clearly.

### 10.3 Multiple return values

```python
return 1, 1, 'Champion'
```

Python packs this into one tuple. The caller unpacks it:

```python
low, high, text = placement_band(...)
```

### 10.4 Returning early

`advance_winner` returns early for the final match:

```python
if match.round_number >= total_rounds:
    ...
    return
```

This avoids a deep `else` block. Early returns keep functions flat and readable.

### 10.5 `*args` and `**kwargs`

```python
def wrapper(request, *args, **kwargs):
    ...
    return view(request, *args, **kwargs)
```

`*args` collects extra positional arguments into a tuple; `**kwargs` collects extra keyword arguments into a dict. The decorator must pass along any URL parameters it did not name itself.

### 10.6 Lambda

```python
games.sort(key=lambda game: game_order_key(game.name))
```

A **lambda** is a tiny unnamed function. Here it tells `sort` which value to sort by. Equivalent to:

```python
def by_order(game):
    return game_order_key(game.name)
games.sort(key=by_order)
```

---

## 11. Classes

```python
class Team(models.Model):
    name = models.CharField(max_length=100)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name
```

| Part | Meaning |
|---|---|
| `class Team(models.Model)` | a class named `Team` that inherits from `models.Model` |
| `name = models.CharField(...)` | a class attribute; Django turns it into a column |
| `class Meta:` | configuration for the model (ordering, constraints, table name) |
| `def __str__(self):` | a method; `self` is the object it is called on |

### 11.1 `self`

`self` is the object. When you write `team.is_eligible()`, Python calls `Team.is_eligible(team)`, so `self` is that team.

### 11.2 `@property`

```python
@property
def approved_count(self):
    return self.registrations.filter(status=Registration.APPROVED).count()
```

`@property` lets you read `tournament.approved_count` without brackets. It looks like a field but runs a query each time. That matters: a template that prints `approved_count` three times runs three `COUNT` queries.

### 11.3 `__init__`

```python
def __init__(self, *args, team=None, **kwargs):
    self.team = team
    super().__init__(*args, **kwargs)
```

`__init__` runs when the object is built. Here it accepts an extra `team=` argument and calls the parent constructor. `super()` means "the class I inherit from".

### 11.4 Inheritance

| Child | Parent | Gains |
|---|---|---|
| `Profile(models.Model)` | `Model` | save, query, fields |
| `SignupForm(UserCreationForm)` | `UserCreationForm` | username, password1, password2 fields and validation |
| `TournamentAdmin(admin.ModelAdmin)` | `ModelAdmin` | the admin page |

---

## 12. Imports

```python
from django.db import models
from teams.models import Game, Team
from .models import Match, Tournament
from .standings import earned_points
```

| Form | Meaning |
|---|---|
| `import math` | load the module; use `math.log2` |
| `from django.db import models` | load one name from a module |
| `from .models import Match` | `.` = the current package (here, `tournaments`) |
| `from . import views` | load the sibling module `views` |

Absolute imports (`from teams.models import ...`) start from the project root. Relative imports (`from .models import ...`) start from the current app folder.

⚠️ Circular imports: `tournaments/models.py` imports `teams.models`, and `teams/views.py` imports `tournaments.models`. The second one is safe only because views are imported after the app registry is ready.

---

## 13. Exceptions

```python
try:
    generate_bracket(tournament)
except ValueError as error:
    messages.error(request, str(error))
else:
    messages.success(request, 'Bracket generated. The tournament is live.')
```

| Part | Meaning |
|---|---|
| `try` | run this code |
| `except ValueError as error` | catch only that error type, and name it |
| `else` | runs when no exception happened |
| `raise ValueError('...')` | create and throw an error |

ArenaZ uses `ValueError` for **rule violations** ("at least two approved teams are needed") and lets Django's `PermissionDenied` produce HTTP 403 for access failures.

Why catch here? Because the browser must not see a crash. The rule message becomes a red notice on the page instead of a 500 error.

`str(error)` turns the exception into its message text.

---

## 14. Comprehensions and generators

```python
teams = [registration.team for registration in teams]
```

A **list comprehension** builds a list in one line. Same as:

```python
result = []
for registration in teams:
    result.append(registration.team)
teams = result
```

A **generator expression** with `sum()`:

```python
roster_ready = sum(1 for team in teams if team.player_total == team.game.team_size)
```

This counts ready teams without building a list. `1` is produced for each match, then summed.

---

## 15. Sorting with a key

```python
standings.sort(
    key=lambda item: (
        item['placement_low'] or 99,
        -item['points'],
        -item['wins'],
        item['losses'],
        item['team'].name.lower(),
    )
)
```

- `sort` is stable and in place.
- The key is a **tuple**: Python compares the first element, then the second on ties, and so on.
- `-item['points']` puts higher points first.
- `item['losses']` without a minus puts fewer losses first.
- `item['placement_low'] or 99` means "use the placement, or 99 when it is `None`".

`sorted()` returns a new list; `.sort()` changes the list in place. `teams/views.py` uses `sorted(...)` for games; `standings.py` uses `games.sort(...)` style in place.

---

## 16. `with` blocks

```python
with transaction.atomic():
    size = next_power_of_two(len(teams))
    ...
```

`with` runs a **context manager**. `transaction.atomic()` opens a transaction and commits at the end of the block, or rolls everything back if an exception escapes. Either all matches are created, or none are.

---

## 17. Decorators

```python
@organizer_required
def tournament_create(request):
```

`@organizer_required` wraps the function. Before `tournament_create` runs, the wrapper checks login and role. This is explained in Chapter 03 and Chapter 11.

---

## 18. Modules, `if __name__ == '__main__'`

`manage.py` ends with:

```python
if __name__ == '__main__':
    main()
```

This means "run `main()` only when this file is executed directly, not when it is imported". Django's test runner imports modules constantly; without this guard, every import would start a command.

---

## 19. Syntax quick table

| Symbol | Name | Example |
|---|---|---|
| `#` | comment | `# note` |
| `:` | block start | `if x:` |
| `=` | assign | `x = 1` |
| `==` | equal | `x == 1` |
| `!=` | not equal | `x != 1` |
| `%` | remainder | `x % 2` |
| `**` | power | `2 ** 3` |
| `//` | floor divide | `7 // 2` |
| `f'...'` | f-string | `f'{x}'` |
| `[a:b]` | slice | `teams[2:]` |
| `,` | tuple | `(a, b)` |
| `{ }` | dict / set | `{'a': 1}` |
| `@` | decorator | `@property` |
| `->` | (not used) type hint | — |
| `...` | Ellipsis | not used |

---

## 20. Common mistakes in this project

| Mistake | What you see | Fix |
|---|---|---|
| `if score_a = 0` | `SyntaxError` | use `==` |
| `{% if score_a %}` with a real 0 | dash shown instead of 0 | `{% if score_a is not None %}` |
| `team.players` used as a count | a manager, not a number | `team.player_count` |
| `match.team_a.name` when `team_a` is `None` | `AttributeError` | test `if match.team_a` first |
| forgetting `update_fields` | all columns rewritten | `save(update_fields=['status'])` |
| `filter().get()` confusion | `DoesNotExist` | `get_object_or_404` |
| mutating a list while looping | skipped items | build a new list |

---

## 21. Revision summary

- Blocks are defined by indentation and a colon.
- `=` assigns, `==` compares, `is` checks identity.
- f-strings insert values into text.
- `for` loops over lists, `range`, `enumerate`.
- `%` and `//` power the bracket code.
- `@property` reads like a field but runs code.
- `try/except ValueError` turns a rule violation into a message.
- Sorting uses tuple keys to break ties.

---

## 22. Practice questions

1. What is the difference between `=` and `==`?
2. What does `size // 2` give when `size = 7`?
3. What does `5 % 2` give, and where is that used?
4. Why is `x is None` preferred over `x == None`?
5. What does `enumerate(items, start=1)` produce?
6. What does `@property` change about how a method is used?
7. What is the difference between `.sort()` and `sorted()`?
8. Why is `if not teams:` better than `if teams == []:`?
9. What does `with transaction.atomic():` guarantee?
10. Which exception type does ArenaZ raise for rule violations?

---

## 23. Answers

1. `=` stores a value in a name. `==` compares two values and gives `True` or `False`.
2. `3` — floor division drops the remainder.
3. `1`, the remainder of 5 ÷ 2. It is used in `advance_winner` to decide whether the winner goes to `team_a` (odd match number) or `team_b` (even).
4. `is` compares identity, which cannot be faked by a custom `__eq__`; `None` is a single object, so identity is exact.
5. Pairs `(1, first_item)`, `(2, second_item)`, … — a counter plus the item.
6. You read it without brackets: `tournament.approved_count`, not `tournament.approved_count()`.
7. `.sort()` changes the list in place and returns `None`; `sorted()` returns a new list.
8. `if not teams:` also handles an empty QuerySet, empty dict or `None`, and it reads as plain English.
9. All writes inside the block succeed together, or none of them are kept.
10. `ValueError`, caught by the view and shown as a message.
