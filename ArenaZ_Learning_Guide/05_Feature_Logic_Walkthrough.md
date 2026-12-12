# ArenaZ - Feature Logic Walkthrough

Every major feature, traced through the real files.

All pages use the six stylesheets loaded by `templates/base.html`. The "CSS" line names the selectors that style the feature, not a separate page stylesheet.

---

## 1. Registration (signup)

| Item | Value |
|---|---|
| URL | `/signup/` (name `signup`) |
| View | `signup_view` - `accounts/views.py:62` |
| Form | `SignupForm` - `accounts/forms.py:6` |
| Models | `User`, `Profile` |
| Template | `templates/accounts/signup.html` |
| CSS | `.auth`, `.auth__panel`, `.form`, `.field` |

Conditions:

1. If the user is already logged in, send them to `dashboard`.
2. On POST, `form.is_valid()` checks the username, the email and the two passwords.
3. `clean_email` rejects an email that already exists, ignoring case.

Pass: `form.save()` inserts the `auth_user` row with a hashed password. The `post_save` signal creates the `accounts_profile` row with role `captain`. `login()` starts the session. A success message is queued. The user lands on `dashboard`.

Fail: the same page renders with the form errors. Nothing is written.

Important: the form has no role field. A new user can never make themselves an organizer.

---

## 2. Login and logout

Login:

| Item | Value |
|---|---|
| URL | `/login/` |
| View | `login_view` - `accounts/views.py:74` |
| Form | Django's `AuthenticationForm` |
| Template | `templates/accounts/login.html` |

`AuthenticationForm` checks the username and the hashed password. On success, `login(request, form.get_user())` writes the session. The user goes to `dashboard`.

On failure, one generic error appears. The form does not say whether the username or the password was wrong.

Logout:

| Item | Value |
|---|---|
| URL | `/logout/` |
| View | `logout_view` - `accounts/views.py:84` |

The view logs out only on POST. The nav sends a POST form with a CSRF token. Then `logout()` clears the session and the browser returns to the homepage.

---

## 3. User roles and permissions

Roles live in `accounts_profile.role` with two values: `captain` and `organizer`.

Checks:

- `is_organizer(user)` - `accounts/models.py:22`. Anonymous users get `False`. A superuser gets `True`.
- `is_captain(user)` - `accounts/models.py:30`.
- `organizer_required` - `accounts/decorators.py:9`.
- `captain_required` - `accounts/decorators.py:20`.

`/dashboard/` sends each role to its own page:

- organizer → `organizer_dashboard`
- everyone else → `captain_dashboard`

The organizer dashboard is also open to superusers, and a superuser sees every tournament. A normal organizer sees only their own.

There is no public page to change a role. Only the admin can do it.

---

## 4. Organizer management

| Item | Value |
|---|---|
| URL | `/dashboard/organizer/` |
| View | `organizer_dashboard` - `accounts/views.py:98` |
| Template | `templates/accounts/organizer_dashboard.html` |
| CSS | `.dash-head`, `.stat-grid`, `.stat`, `.data-table`, `.match-list` |

The view collects:

- the tournaments of this organizer (or all for a superuser),
- a `summary` dictionary of counts per status and pending registrations,
- the six latest non-pending matches.

The template shows five stat boxes, a tournament table, and a match activity list.

---

## 5. Game management

Public pages:

| URL | View | Template |
|---|---|---|
| `/teams/games/` | `game_list` - `teams/views.py:13` | `templates/teams/game_list.html` |
| `/teams/games/<pk>/` | `game_detail` - `teams/views.py:22` | `templates/teams/game_detail.html` |

Games are **not** created on the public site. There is no game form and no game view that writes. Games come from the three data migrations and can be added later in `/admin/`.

`game_list` annotates each game with a team count and a tournament count, then sorts with `game_order_key`.

`game_detail` shows the game artwork, the squad size, its teams and its tournaments.

Behaviour on failure: an unknown `pk` gives HTTP 404 from `get_object_or_404`.

---

## 6. Team creation

| Item | Value |
|---|---|
| URL | `/teams/create/` |
| View | `team_create` - `teams/views.py:62` |
| Form | `TeamForm` - `teams/forms.py:6` |
| Models | `Team`, `Game`, `User` |
| Template | `templates/teams/team_form.html` |
| CSS | `.panel--form`, `.form`, `.field`, `.btn--primary` |

Conditions:

1. `@captain_required`: must be logged in and have the captain role.
2. On POST, `TeamForm` checks the name length and the game choice.
3. The unique constraint `(name, game)` gives an error for a duplicate name in the same game.

Pass: `form.save(commit=False)` builds the team. The view sets `captain = request.user`. `save()` inserts the row. A success message is queued and the browser opens the new team page.

Fail: the form returns with errors. No row is written.

Nothing stops a captain from creating several teams. The dashboard lists them all. Only one team per event can be entered.

---

## 7. Player management

| Action | URL | View | Form |
|---|---|---|---|
| Add | `/teams/<pk>/players/add/` | `player_add` - `teams/views.py:112` | `PlayerForm` |
| Edit | `/teams/players/<pk>/edit/` | `player_edit` - `teams/views.py:132` | `PlayerForm` |
| Remove | `/teams/players/<pk>/delete/` | `player_delete` - `teams/views.py:147` | none |

Shared rules:

- only the team captain may change the roster (`get_owned_team`, `get_owned_player`),
- a name must be unique inside the team, ignoring case,
- names are trimmed,
- the team size limit is checked before the add form opens.

The limit check for add:

```python
if team.is_full():
    messages.error(request, f'This team already has {team.game.team_size} players.')
```

`is_full()` is `player_count >= game.team_size`. A team can be full but not eligible, for example when the game size is reduced later.

Deletion asks for confirmation in `templates/teams/confirm_delete.html`, then removes the row.

---

## 8. Tournament creation

| Item | Value |
|---|---|
| URL | `/tournaments/create/` |
| View | `tournament_create` - `tournaments/views.py:82` |
| Form | `TournamentForm` - `tournaments/forms.py:8` |
| Template | `templates/tournaments/tournament_form.html` |

Checks:

- capacity of at least 2 and at most 128,
- a game must be chosen,
- the organizer is taken from the session, not from the form.

Pass: the row is created with status `draft`. The organizer sees the event page and a success message that tells them to open registration.

A new event starts as `draft` on purpose. Captains cannot enter before the organizer opens the desk.

---

## 9. Tournament registration (captain side)

| Item | Value |
|---|---|
| URL | `/tournaments/<pk>/register/` |
| View | `register_team` - `tournaments/views.py:199` |
| Form | `RegistrationForm` - `tournaments/forms.py:36` |
| Models | `Tournament`, `Team`, `Registration` |
| Template | `templates/tournaments/register.html` |

Checks in order:

1. view decorator: captain role only;
2. the tournament status must be `registration_open`;
3. the form only lists **your** teams for **this** game;
4. the chosen team must belong to you;
5. the chosen team must play the same game;
6. the roster must be exactly the game's team size;
7. the tournament must not be full;
8. no earlier registration may exist for this team and event.

Pass: `Registration.objects.create(...)` inserts a row with status `pending`. The captain sees "Registration sent. Wait for organizer approval." and returns to the event page.

Fail: a message explains the first broken rule. The form page renders again.

Note: the checks in the view repeat what the form already limits. That is deliberate. The form protects the browser; the view protects the database.

---

## 10. Registration approval and rejection

| Action | URL | View |
|---|---|---|
| Approve | `/tournaments/registrations/<pk>/approve/` | `approve_registration` - line 167 |
| Reject | `/tournaments/registrations/<pk>/reject/` | `reject_registration` - line 185 |
| Desk | `/tournaments/<pk>/registrations/` | `registration_list` - line 142 |

Approve checks:

1. organizer role;
2. the registration belongs to one of your tournaments;
3. tournament status is `draft` or `registration_open`;
4. the registration is not already approved;
5. the tournament is not full.

Pass: `status = approved`, saved with `update_fields=['status']`. The approved count rises by one.

Reject checks the ownership and the status window. Pass: `status = rejected`.

A rejection does not delete the row. That is why the unique constraint still stops the same team from registering again for the same event.

---

## 11. Closing registration

| Action | URL | View |
|---|---|---|
| Open | `/tournaments/<pk>/open/` | `open_registration` - line 116 |
| Close | `/tournaments/<pk>/close/` | `close_registration` - line 129 |

Open works only from `draft` or `registration_closed`. The status becomes `registration_open`.

Close works only from `registration_open`. The status becomes `registration_closed`.

Both views change the status only on POST. Buttons in the template are wrapped in small POST forms with CSRF tokens.

After closing, approve and reject stop working, because their status window is closed. Existing approved teams stay.

---

## 12. Bracket generation

| Item | Value |
|---|---|
| URL | `/tournaments/<pk>/bracket/generate/` |
| View | `generate_tournament_bracket` - line 233 |
| Logic | `generate_bracket` - `tournaments/bracket.py:40` |
| Template | after success, redirect to `bracket` |

The view is a thin wrapper. It calls the function, catches `ValueError`, and turns the text into an error message.

`generate_bracket` checks:

1. no bracket may exist yet (`Match.objects.filter(...).exists()`);
2. status must not be `registration_open`;
3. status must be `draft` or `registration_closed`;
4. at least two approved teams.

Then, inside one transaction:

1. compute the bracket size,
2. create round 1 matches, with byes where needed,
3. create empty matches for every later round,
4. advance every bye winner,
5. set the status to `ongoing`.

If any step fails, the transaction rolls back and no partial bracket remains.

---

## 13. Byes

A bye is a first-round slot with one team and no opponent.

In `generate_bracket`:

```python
size = next_power_of_two(len(teams))
byes = size - len(teams)
```

The earliest approved teams take the byes. A bye match is stored as a `Match` row with:

- `team_a` set,
- `team_b = None`,
- `winner = team_a`,
- `status = bye`.

Then `advance_winner()` sends that team forward.

Byes do **not** add points. `earned_points` and `compute_standings` read only matches with status `completed`.

---

## 14. Match representation and scheduling

ArenaZ has no date or time field on `Match`. There is no scheduler.

A match is represented by:

- its tournament,
- its round number,
- its match number,
- its two team slots,
- its scores,
- its winner,
- its status.

The bracket page groups matches by round and shows them in order. A match becomes `ready` when both slots are filled. That is the only "scheduling" the project does.

---

## 15. Score entry

| Item | Value |
|---|---|
| URL | `/tournaments/matches/<pk>/result/` |
| View | `enter_result` - line 295 |
| Form | `MatchResultForm` - `tournaments/forms.py:45` |
| Logic | `record_result` - `tournaments/bracket.py:108` |
| Template | `templates/tournaments/match_result.html` |
| CSS | `.scoreboard`, `.score-form`, `.field` |

View checks:

1. organizer role;
2. the match belongs to your tournament (or you are a superuser);
3. the match is not completed and not a bye.

The page shows both earlier point totals, computed with `earned_points(tournament, exclude_match=match.pk)`.

The form checks:

- both scores are integers, 0 or more;
- a tie-break choice is allowed only when the scores are equal.

`record_result` then:

1. re-checks the scores and the match state;
2. picks the winner;
3. on a tie, compares earlier points;
4. on a full tie, uses the organizer's choice;
5. saves the scores, winner, status and note;
6. advances the winner, in the same transaction.

A bye match never takes a score.

---

## 16. Winner determination

Order of rules in `record_result`:

1. more goals wins;
2. equal goals → higher earlier match points wins;
3. equal points → the organizer picks the winner;
4. if the organizer did not pick, a `ValueError` is raised and nothing is saved.

A note is stored in `tiebreak_note` in cases 2 and 3, so the bracket page can explain the result later.

---

## 17. Advancing winners

`advance_winner` at `tournaments/bracket.py:17`:

1. find the highest round number in this tournament;
2. if the match is in that round, the winner is the champion and the tournament is `completed`;
3. otherwise, find the next match with `(match_number + 1) // 2`;
4. odd match numbers write `team_a`, even numbers write `team_b`;
5. if both slots are now filled, set the next match to `ready`.

Nothing else moves. Later rounds stay `pending` until both feeders finish.

---

## 18. Tournament completion and champion selection

Completion happens in exactly one place: the final match of the last round.

```python
match.tournament.champion = winner
match.tournament.status = Tournament.COMPLETED
match.tournament.save(update_fields=['champion', 'status'])
```

So the champion is the winner of the last match, and it is stored in the `champion_id` column.

The status change also changes what the site shows:

- tournament cards print "Champion: name",
- the event page shows the champion band with the trophy,
- the standings table switches from provisional to final placements,
- the archive starts to include the event.

---

## 19. Champions archive

| Item | Value |
|---|---|
| URL | `/tournaments/champions/` |
| View | `champion_archive` - line 20 |
| Template | `templates/tournaments/champion_archive.html` |
| CSS | `.trophy-grid--archive`, `.trophy-card`, `.pagination` |

Query:

```python
Tournament.objects.filter(
    status=Tournament.COMPLETED,
    champion__isnull=False,
).select_related('game', 'champion').prefetch_related('champion__players').order_by('-created_at')
```

So an event appears only when it is completed **and** has a champion. The archive shows nine cards per page.

The homepage shows only the three newest and links to the archive with "All champions (count)".

---

## 20. Team standings

| Item | Value |
|---|---|
| URLs | `/tournaments/<pk>/standings/` and a panel on the event page |
| Views | `standings`, `tournament_detail`, `bracket` |
| Logic | `compute_standings` - `tournaments/standings.py:43` |
| Template | `templates/tournaments/standings.html` |
| CSS | `.data-table`, `.standings-table`, `.podium`, `.status` |

The table columns are Rank, Team, Points, Played, Wins, Losses, Placement.

Points and played count completed matches. Wins and losses come from the winner column. Placement comes from the round in which a team lost.

Full details are in `06_Algorithms_and_Formulas.md`.

Before any completed match, the page shows the "No standings yet" panel instead of an empty table.

---

## 21. Homepage

| Item | Value |
|---|---|
| URL | `/` |
| View | `home` - `accounts/views.py:16` |
| Template | `templates/home.html` |
| CSS | `pages.css` (`.hero`), `components.css` (cards), `layout.css` (sections) |

Five sections:

1. **Hero** - logo, headline, tagline, two buttons and three live counts.
2. **Featured tournaments** - up to three open events, filled with other non-draft events when fewer than three are open.
3. **Games** - all ten games with artwork, squad size, team count and event count.
4. **Trophy room** - the three newest champions, shown only when a champion exists.
5. **Teams to watch** - the six newest teams.

Then a call-to-action band with role-aware buttons.

The hero image is `static/images/games/valorant.jpg` with a fixed CSS filter. No image is chosen by the database here.

---

## 22. User dashboards

Captain dashboard:

| Item | Value |
|---|---|
| URL | `/dashboard/captain/` |
| View | `captain_dashboard` - `accounts/views.py:135` |
| Template | `templates/accounts/captain_dashboard.html` |

Shows the captain's teams with a roster progress meter, their registrations with status tags, and their ready matches.

Organizer dashboard: see feature 4.

`/dashboard/` itself only redirects. It reads no data.

---

## 23. Game detail pages

| Item | Value |
|---|---|
| URL | `/teams/games/<pk>/` |
| View | `game_detail` - `teams/views.py:22` |
| Template | `templates/teams/game_detail.html` |
| CSS | `.game-hero`, `.team-grid`, `.tour-grid` |

Shows the artwork, the squad size, one line of counts, a button to create a team for that game (logged-in users only), then the game's teams and tournaments.

The artwork comes from `Game.art`, which reads `GAME_ART` by lowercase name. If a name is unknown, `art` returns an empty string and the template skips the `<img>` tag.

---

## Feature-to-file summary

| Feature | Main view | Main template |
|---|---|---|
| Signup | `accounts/views.py:62` | `accounts/signup.html` |
| Login | `accounts/views.py:74` | `accounts/login.html` |
| Logout | `accounts/views.py:84` | nav partial |
| Dashboards | `accounts/views.py:91,98,135` | `accounts/*dashboard.html` |
| Games | `teams/views.py:13,22` | `teams/game_list.html`, `game_detail.html` |
| Teams | `teams/views.py:33,38,62,74,85` | `teams/team_*.html` |
| Players | `teams/views.py:112,132,147` | `teams/player_form.html` |
| Tournaments | `tournaments/views.py:15,39,82,98` | `tournaments/tournament_*.html` |
| Registration desk | `tournaments/views.py:116,129,142,167,185` | `tournaments/registrations.html` |
| Bracket | `tournaments/views.py:233,245` + `bracket.py` | `tournaments/bracket.html` |
| Scores | `tournaments/views.py:295` + `bracket.py:108` | `tournaments/match_result.html` |
| Standings | `tournaments/views.py` + `standings.py` | `tournaments/standings.html` |
| Champions | `tournaments/views.py:20` | `tournaments/champion_archive.html` |
| Homepage | `accounts/views.py:16` | `home.html` |

---

## Full trace template: one feature, every step

Use this shape for any feature. The example is **team deletion**, because it has a block rule that is easy to miss.

### 1. The user action

A captain opens a team page and clicks "Delete team".

### 2. The URL

```
GET /teams/7/delete/
```

`teams/urls.py` matches `<int:pk>/delete/` → `team_delete` with `pk=7`. It is checked **before** `'<int:pk>/'` would try to swallow the path.

### 3. Access control

`@captain_required` runs first: `login_required` redirects anonymous visitors, then `is_captain(request.user)` must be true, or the request gets 403.

### 4. Ownership

`get_owned_team(request, 7)` loads the team and compares `team.captain_id` with `request.user.id`. A different captain gets `PermissionDenied` (403).

### 5. The block rule

```python
active = team.registrations.filter(
    status__in=[Registration.PENDING, Registration.APPROVED],
).select_related('tournament')
```

Any pending or approved entry blocks deletion. A rejected or historical entry does not.

### 6. GET: show the confirmation page

```python
return render(request, 'teams/confirm_delete.html', {
    'title': 'Delete team',
    'object_name': team.name,
    'blocked': active.exists(),
})
```

The template disables the button when `blocked` is true and lists the blocking tournaments.

### 7. POST: the real deletion

```python
if request.method == 'POST':
    if active.exists():
        messages.error(request, 'This team is taking part in a tournament and cannot be deleted.')
        return redirect('team_detail', pk=team.pk)
    team.delete()
    messages.success(request, 'Team deleted.')
    return redirect('team_list')
```

The check is repeated on POST because the browser could send the POST directly.

### 8. What the database does

`team.delete()` cascades:

| Relation | Rule | Effect |
|---|---|---|
| `Player.team` | `CASCADE` | players deleted |
| `Registration.team` | `CASCADE` | entries deleted |
| `Match.team_a/team_b` | `SET_NULL` | match rows stay, slots become empty |
| `Match.winner` | `SET_NULL` | winner cleared |
| `Tournament.champion` | `SET_NULL` | champion cleared |

### 9. The response

`302` to `/teams/` with a success message in the session. `base.html` prints it once.

### 10. What could go wrong

| Case | Result |
|---|---|
| team belongs to another captain | 403 |
| team not found | 404 |
| team has a pending entry | red notice, no delete |
| team already deleted in another tab | 404 on the retry |
| an admin deletes it | allowed; the view guard does not apply |

### 11. Why the check is not in the model

A model `delete()` override or a `PROTECT` foreign key would enforce the rule everywhere. ArenaZ uses a view guard instead, so the admin can still delete. Chapter 11 treats this as a gap.

---

## Features with a non-obvious rule

| Feature | The rule that surprises people | Where |
|---|---|---|
| Signup | the role cannot be chosen; a posted `role` is ignored | `accounts/forms.py` |
| Dashboard | organizers are redirected to a different URL than captains | `accounts/views.py:91` |
| Team edit | the game cannot change once players exist | `TeamForm.clean` |
| Player add | blocked when the roster is already full | `teams/views.py:113` |
| Tournament edit | blocked entirely once a bracket exists | `teams/views.py` / `tournaments/views.py:99` |
| Open registration | allowed from draft **and** from registration closed | `tournaments/views.py:119` |
| Approve | allowed only in draft or open, and only below capacity | `tournaments/views.py:170` |
| Register | roster must be **exactly** full, not at least full | `Team.is_eligible` |
| Generate bracket | refused while registration is open | `bracket.py:46` |
| Enter result | a bye or completed match cannot take a score | `bracket.py:113` |

---

## Practice questions for Chapter 05

1. Which layer blocks deletion of a team with an active entry?
2. What happens to a team's matches when the team is deleted?
3. Why is the ownership check not a decorator?
4. Which feature would break first if `Registration.APPROVED` changed value?
5. Why does `player_add` redirect instead of rendering an error page?
6. Which view shows a team's registration history?
7. What does `can_register` on the tournament page actually check?
8. Why does the organizer dashboard exclude `PENDING` matches from recent results?

### Answers

1. The view `team_delete`, not the database.
2. The rows remain, but `team_a_id`/`team_b_id`/`winner_id` become `NULL` because of `SET_NULL`.
3. A decorator cannot see the pk before the object is loaded; the helper has the object and the user together.
4. Capacity counting and bracket selection, both of which filter on that value; also every `status__in` list.
5. It is a small guard, not a form error: the page would have no form to correct.
6. `team_detail` — it loads `team.registrations` with the tournament joined.
7. Registration open, not full, the user has no entry yet, and the user owns a team for that game.
8. A pending match has no teams or no result, so it would show empty rows and mislead.
