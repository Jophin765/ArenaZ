# ArenaZ - Algorithms and Formulas

Every calculation below is copied from the real source. Nothing is invented.

---

## 1. Bracket size

**File**: `tournaments/bracket.py`, `next_power_of_two()` at line 10.

```python
def next_power_of_two(value):
    size = 1
    while size < value:
        size *= 2
    return size
```

Plain language: double 1 until it is at least the number of teams.

| Teams | 1 | 2 | 3 | 5 | 6 | 8 | 9 | 16 | 20 |
|---|---|---|---|---|---|---|---|---|---|
| Bracket size | 1 | 2 | 4 | 8 | 8 | 8 | 16 | 16 | 32 |

Pseudocode:

```
size = 1
while size < teams:
    size = size * 2
return size
```

Why a power of two? A single-elimination round cuts the field in half. Only a power of two divides evenly into pairs at every round.

Time: O(log n). For 128 teams the loop runs seven times.

---

## 2. Byes

**File**: `tournaments/bracket.py:56`.

```python
byes = size - len(teams)
```

A bye fills the empty bracket slots.

Example: 5 approved teams → size 8 → 3 byes.

A bye is not a free win in the points table. It only moves the team to round 2.

---

## 3. Number of rounds

```python
rounds = int(math.log2(size))
```

`math.log2(8)` is 3.0. `int()` makes it 3.

| Size | Rounds |
|---|---|
| 2 | 1 |
| 4 | 2 |
| 8 | 3 |
| 16 | 4 |
| 32 | 5 |

For 5 teams: size 8, so 3 rounds. Round 3 is the final.

---

## 4. Matches per round

First round:

```python
first_round_matches = size // 2
```

Later rounds:

```python
matches_in_round = size // (2 ** round_number)
```

| Round | 8-team bracket |
|---|---|
| 1 | 8 // 2 = 4 matches |
| 2 | 8 // 4 = 2 matches |
| 3 | 8 // 8 = 1 match |

Total: 4 + 2 + 1 = 7 matches. In general a bracket of size N has N − 1 matches.

---

## 5. Placing teams into round 1

**File**: `tournaments/bracket.py:60-70`.

```python
remaining = teams[byes:]
first_round_pairs = []
for index in range(first_round_matches):
    if index < byes:
        first_round_pairs.append((teams[index], None))
    else:
        first_round_pairs.append((remaining[0], remaining[1]))
        remaining = remaining[2:]
```

Three facts:

1. Teams are ordered by `registered_at`, then `pk`. The earliest approved teams get the byes.
2. A bye pair is `(team, None)`.
3. The rest are paired in order, two by two.

### Worked example: 5 teams

Approved order: `[A, B, C, D, E]`.

- size = 8
- byes = 8 − 5 = 3
- rounds = 3
- first_round_matches = 4
- `remaining = teams[3:] = [D, E]`

| Match 1 | Match 2 | Match 3 | Match 4 |
|---|---|---|---|
| A vs bye | B vs bye | C vs bye | D vs E |

Round 2 has 2 matches. Round 3 has 1.

After the bye winners advance:

- Round 2 match 1: A vs B
- Round 2 match 2: C vs winner of D vs E

The extra rest for A, B and C follows from the seeding rule. It is not a random draw.

### Worked example: 6 teams

`[A, B, C, D, E, F]`

- size = 8, byes = 2
- `remaining = [C, D, E, F]`

| Match 1 | Match 2 | Match 3 | Match 4 |
|---|---|---|---|
| A vs bye | B vs bye | C vs D | E vs F |

---

## 6. Next-match mapping

**File**: `advance_winner()` at line 30.

```python
next_match = Match.objects.get(
    tournament=match.tournament,
    round_number=match.round_number + 1,
    match_number=(match.match_number + 1) // 2,
)
if match.match_number % 2 == 1:
    next_match.team_a = winner
else:
    next_match.team_b = winner
```

The formula `(n + 1) // 2`:

| This match | Feeds next match |
|---|---|
| 1 | 1 |
| 2 | 1 |
| 3 | 2 |
| 4 | 2 |
| 5 | 3 |
| 6 | 3 |

Odd match numbers go to slot A, even numbers to slot B. The modulo operator `%` decides:

```python
3 % 2 == 1   # odd
4 % 2 == 0   # even
```

Time: O(1) per advance, plus one query.

---

## 7. Round labels

**File**: `tournaments/views.py`, inside `bracket()`.

```python
remaining = 2 ** (total_rounds - index)
```

`index` starts at 0 for the first round.

For a 3-round bracket:

| index | remaining | label |
|---|---|---|
| 0 | 2³ = 8 | Quarterfinal |
| 1 | 2² = 4 | Semifinal |
| 2 | 2¹ = 2 | Final |

For a 5-round bracket, index 0 gives 32 and the label becomes `Round of 32`. The code has no separate label for the round of 16 or 32, so it uses that general text.

---

## 8. Placement bands

**File**: `tournaments/standings.py`, `placement_band()` at line 14.

The function maps the **lowest** possible placement to a range and a label.

| Lowest | low | high | Text |
|---|---|---|---|
| 1 | 1 | 1 | Champion |
| 2 | 2 | 2 | Runner-up |
| 3 or 4 | 3 | 4 | 3rd-4th |
| 5 to 8 | 5 | 8 | 5th-8th |
| 9 to 16 | 9 | 16 | 9th-16th |
| 17 to 32 | 17 | 32 | 17th-32nd |
| other | lowest | lowest | ordinal(lowest) |

### The formula that feeds it

In `compute_standings`:

```python
low, high, text = placement_band(2 ** (highest - row['eliminated_round']) + 1)
```

- `highest` is the last round number in the tournament.
- `eliminated_round` is the round in which the team lost.
- `highest - eliminated_round` counts how far from the final the loss was.

### Worked example: 8 teams, 3 rounds

| Team | Lost in round | Formula | Lowest | Band |
|---|---|---|---|---|
| Champion | never | special case | 1 | Champion |
| Finalist | 3 | 2⁰ + 1 = 2 | 2 | Runner-up |
| Semifinalist | 2 | 2¹ + 1 = 3 | 3 | 3rd-4th |
| Quarterfinalist | 1 | 2² + 1 = 5 | 5 | 5th-8th |

Two semifinal losers share 3rd-4th. Four quarterfinal losers share 5th-8th. That is exactly a real single-elimination result.

The champion is handled before the formula:

```python
if tournament.champion_id and row['team'].pk == tournament.champion_id:
    row['placement_low'] = 1
    row['placement'] = 'Champion'
```

---

## 9. Match points

**File**: `tournaments/standings.py`, `earned_points()` at line 30 and `compute_standings()` at line 43.

```python
if match.team_a_id:
    rows[match.team_a_id]['points'] += match.score_a or 0
    rows[match.team_a_id]['played'] += 1
```

Rules that follow from the code:

- Points equal the recorded score, not a fixed 3 or 1.
- A team earns its score even in a loss.
- `played` rises by one for each completed match that lists the team.
- Byes are excluded, because the query filters `status=Match.COMPLETED` and a bye has status `bye`.
- An unplayed match is excluded for the same reason.
- A match with a `None` score cannot add points, and `or 0` protects the sum.

### Worked example

| Match | Score | Points A | Points B |
|---|---|---|---|
| A vs B | 3–1 | A +3 | B +1 |
| A vs C | 2–2 | A +2 | C +2 |
| B vs C | 0–4 | B +0 | C +4 |

Totals: A = 5, B = 1, C = 6. Played: A 2, B 2, C 2.

B lost both matches but still has 1 point. That is correct for this project.

---

## 10. Wins, losses and elimination round

```python
rows[match.winner_id]['wins'] += 1
loser_id = match.team_b_id if match.winner_id == match.team_a_id else match.team_a_id
rows[loser_id]['losses'] += 1
prior = rows[loser_id]['eliminated_round']
if prior is None or match.round_number > prior:
    rows[loser_id]['eliminated_round'] = match.round_number
```

- A win is counted for the stored winner.
- The loser is the other slot.
- `eliminated_round` keeps the **latest** loss. A team that loses in round 1 cannot play round 2 in a correct bracket, but the `max` rule keeps the code safe if data is edited.

A guard before this block:

```python
if match.winner_id is None:
    continue
```

This skips a completed match with no winner, such as a draw saved by hand in the admin.

---

## 11. Sorting the table

**File**: `compute_standings()` at line ~90.

Final tournament:

```python
standings.sort(key=lambda item: (
    item['placement_low'] or 99,
    -item['points'],
    -item['wins'],
    item['losses'],
    item['team'].name.lower(),
))
```

Provisional tournament:

```python
standings.sort(key=lambda item: (
    -item['points'],
    -item['wins'],
    item['losses'],
    item['team'].name.lower(),
))
```

How a tuple key sorts: compare the first item; if equal, compare the second; and so on.

- `placement_low or 99`: a team with no placement sorts last. `None or 99` is `99`.
- `-points`: higher points come first, because smaller numbers sort first.
- `-wins`: more wins first.
- `losses`: fewer losses first.
- `name.lower()`: alphabetical, ignoring case, as the last tie-breaker.

Then:

```python
for index, row in enumerate(standings, start=1):
    row['rank'] = index
```

The rank is just the position in the sorted list.

### Worked example

Two teams with 6 points each:

| Team | Points | Wins | Losses | Name |
|---|---|---|---|---|
| Alpha | 6 | 2 | 1 | alpha |
| Bravo | 6 | 2 | 1 | bravo |

They tie on every number, so the name decides: Alpha is above Bravo.

### Time complexity

With `t` teams and `m` completed matches:

- reading and counting: O(m)
- sorting: O(t log t)

The whole calculation is linear in the number of matches plus a sort. That is fine for hundreds of matches.

---

## 12. Ordinal suffix

**File**: `tournaments/standings.py:6`.

```python
if 10 <= number % 100 <= 20:
    suffix = 'th'
else:
    suffix = {1: 'st', 2: 'nd', 3: 'rd'}.get(number % 10, 'th')
```

| Number | `% 100` | `% 10` | Result |
|---|---|---|---|
| 1 | 1 | 1 | 1st |
| 2 | 2 | 2 | 2nd |
| 3 | 3 | 3 | 3rd |
| 4 | 4 | 4 | 4th |
| 11 | 11 | 1 | 11th |
| 21 | 21 | 1 | 21st |

The `%` operator gives the remainder. `number % 100` catches 11, 12 and 13 before the `% 10` rule can wrongly say 11st.

---

## 13. Tie-break inside a match

**File**: `tournaments/bracket.py:108`, `record_result()`.

```
if score_a > score_b: winner = team_a
elif score_b > score_a: winner = team_b
else:
    totals = earned_points(tournament, exclude_match=this match)
    if points_a != points_b: winner = higher points
    else:
        if no valid tiebreak_team: raise ValueError
        winner = tiebreak_team
```

Two separate ties are handled:

1. the score in this match is equal;
2. the earlier tournament points of both teams are also equal.

`exclude_match=match.pk` matters. Without it, the new score would count itself twice in the comparison.

---

## 14. Homepage fill rule

**File**: `accounts/views.py:16`.

```python
open_tournaments = ...[:3]
if len(open_tournaments) < 3:
    extra = (... )[: 3 - len(open_tournaments)]
    open_tournaments += list(extra)
```

The rule: show up to three open events. If fewer than three are open, fill the row with the newest other events that are not drafts.

Example: two open events and four other events → two open first, then one other.

Example: one open event and no other events → one card only. The template's `{% if tournaments %}` handles the empty case.

---

## 15. Capacity and approval counting

```python
@property
def approved_count(self):
    return self.registrations.filter(status=Registration.APPROVED).count()

@property
def is_full(self):
    return self.approved_count >= self.maximum_teams
```

- Only `approved` rows count.
- `pending` and `rejected` rows do not take a place.
- `>=` means a full event cannot accept one more.

The capacity progress bar uses a template tag, not Python:

```html
<span style="width: {% widthratio tournament.approved_count tournament.maximum_teams 100 %}%"></span>
```

`widthratio` computes `approved / maximum * 100` and rounds to a whole number. It is a Django template tag, so there is no formula in `views.py` for it.

---

## 16. Game ordering

**File**: `teams/models.py:35`.

```python
def game_order_key(name):
    key = name.strip().lower()
    if key in GAME_ORDER:
        return GAME_ORDER.index(key), key
    return len(GAME_ORDER), key
```

The tuple `(position, name)` sorts known games first, in the curated order, then unknown games alphabetically.

Example: `'Overwatch'` → `(8, 'overwatch')`. `'Chess'` → `(10, 'chess')`. Overwatch comes first even though C is before O, because 8 < 10.

---

## 17. What the project does **not** calculate

To keep this honest, these common tournament features do **not** exist in the source:

- no round-robin schedule,
- no double elimination or loser bracket,
- no third-place playoff,
- no map or game-by-game detail,
- no match date or time,
- no seed numbers chosen by hand,
- no streak or head-to-head tie-breaker,
- no score difference column,
- no prize or points formula with fixed values,
- no caching of standings.

If a viva question assumes one of these, the correct answer is that the project does not implement it.

---

## Worked example: a full six-team tournament

This section runs one tournament from entry to champion by hand, so you can check every formula.

### Step 1 — entries

Six teams are approved, in registration order:

`A, B, C, D, E, F`

### Step 2 — bracket size

| Formula | Working | Result |
|---|---|---|
| slots | next power of two ≥ 6 | 8 |
| byes | 8 − 6 | 2 |
| rounds | log2(8) | 3 |
| round-1 matches | 8 ÷ 2 | 4 |

### Step 3 — round 1 pairing

`remaining = teams[byes:]` = `C, D, E, F`. Then for index 0..3:

| index | index < byes? | pair |
|---|---|---|
| 0 | yes | (A, None) — bye |
| 1 | yes | (B, None) — bye |
| 2 | no | (C, D) |
| 3 | no | (E, F) |

So A and B skip round 1, and C plays D, E plays F.

### Step 4 — round 2 seeding

Before any result, round 2 has two empty matches:

| Round 2 match | team_a comes from | team_b comes from |
|---|---|---|
| 1 | round 1 match 1 winner (A) | round 1 match 2 winner (B) |
| 2 | round 1 match 3 winner | round 1 match 4 winner |

The chain: round 2 match 1 ← round 1 matches 1 and 2, because `(1+1)//2 = 1` and `(2+1)//2 = 1`.

After the byes advance, round 2 match 1 already has A and B, so it is `ready` immediately.

### Step 5 — results

| Match | Score | Winner | Effect |
|---|---|---|---|
| R1M3 C–D | 13–9 | C | into R2M2 slot A |
| R1M4 E–F | 7–13 | F | into R2M2 slot B |
| R2M1 A–B | 10–12 | B | into R3M1 slot A |
| R2M2 C–F | 16–14 | C | into R3M1 slot B |
| R3M1 B–C (final) | 15–11 | B | champion = B, tournament completed |

### Step 6 — points and placements

Only **completed** matches count. A bye is a match with status `bye`, so it adds no points, no played match and no win to A or B.

| Team | Completed matches | Points | Wins | Losses | Eliminated round | Band low | Placement |
|---|---|---|---|---|---|---|---|
| A | 1 | 10 | 0 | 1 | 2 | 2^(3−2)+1 = 3 | 3rd-4th |
| B | 2 | 12 + 15 = 27 | 2 | 0 | — | 1 (champion) | Champion |
| C | 3 | 13 + 16 + 11 = 40 | 2 | 1 | 3 | 2^(3−3)+1 = 2 | Runner-up |
| D | 1 | 9 | 0 | 1 | 1 | 2^(3−1)+1 = 5 | 5th-8th |
| E | 1 | 7 | 0 | 1 | 1 | 5 | 5th-8th |
| F | 2 | 13 + 14 = 27 | 1 | 1 | 2 | 3 | 3rd-4th |

### Step 7 — final ranking

Sort key: `(placement_low or 99, -points, -wins, losses, name.lower())`.

| Step | Remaining tie | Decided by |
|---|---|---|
| B first | only band 1 | band |
| C second | only band 2 | band |
| A and F | both band 3 | points: F 27 > A 10 |
| D and E | both band 5 | points: D 9 > E 7 |

Result: **B, C, F, A, D, E**.

### Step 8 — what the code would print

| rank | team | points | wins | losses | placement |
|---|---|---|---|---|---|
| 1 | B | 27 | 2 | 0 | Champion |
| 2 | C | 40 | 2 | 1 | Runner-up |
| 3 | F | 27 | 1 | 1 | 3rd-4th |
| 4 | A | 10 | 0 | 1 | 3rd-4th |
| 5 | D | 9 | 0 | 1 | 5th-8th |
| 6 | E | 7 | 0 | 1 | 5th-8th |

Two facts to notice:

1. The **runner-up has more points than the champion** (40 vs 27). Points are raw scores; placement comes from bracket survival. Chapter 12, Q86–Q88 covers this.
2. A and F are both 3rd–4th even though F won a match and A did not, because both lost in the same round. Within the band, points break the tie.

## Worked example: a tie

Match: X 14 – 14 Y. Earlier completed matches give X 30 points and Y 30 points.

1. `score_a == score_b` → go to the tie rule.
2. `earned_points(tournament, exclude_match=match.pk)` → X 30, Y 30.
3. Equal → `tiebreak_team` is required.
4. The organizer picks Y and writes "Y won the map count".
5. Winner = Y, `tiebreak_note = 'Y won the map count'`.

If the organizer leaves the choice empty, the function raises `ValueError` and nothing is written.

---

## Practice questions for Chapter 06

1. How many matches does an 11-team bracket contain?
2. How many byes?
3. In a 4-round bracket, a team loses in round 2. What band does it get?
4. Why can the champion have fewer points than another team?
5. What is the next match number for match 6 in round 2?
6. What happens if two teams have identical placement, points, wins, losses and name?
7. Why does `generate_bracket` create later rounds as `pending`?
8. What does `advance_winner` do when the final is recorded?

### Answers

1. 16 slots → 15 matches.
2. 16 − 11 = 5.
3. `2^(4−2)+1 = 5` → 5th-8th.
4. Points are raw scores; placement comes from bracket survival.
5. `(6+1)//2 = 3`, and since 6 is even the winner goes to `team_b`.
6. The last key is the lower-cased name, so names separate them in practice; if names also matched, Python's stable sort keeps their original order.
7. Their teams are not known yet; they become `ready` when both slots are filled.
8. Sets `tournament.champion`, sets status `COMPLETED`, saves both fields, and returns.
