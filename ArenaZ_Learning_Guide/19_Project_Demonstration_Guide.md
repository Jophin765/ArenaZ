# 19 — Project Demonstration Guide

**Purpose:** show ArenaZ to an examiner, a teacher or a class in 10 minutes, and answer questions without freezing.
**Assumes:** the database is the saved one (14 users, 13 teams, 65 players, 10 games, 1 tournament, 8 registrations, 7 matches).

---

## 1. Before you start (5-minute checklist)

| Check | Command / action | Expected |
|---|---|---|
| Project folder | `cd /c/ArenaZ` | prompt shows `ArenaZ` |
| Python works | `./env/Scripts/python.exe --version` | `Python 3.12.10` |
| Config clean | `./env/Scripts/python.exe manage.py check` | `System check identified no issues` |
| Server starts | `./env/Scripts/python.exe manage.py runserver` | `Starting development server at http://127.0.0.1:8000/` |
| Homepage loads | open `http://127.0.0.1:8000/` | dark hero, "Lobby open. Game on." |
| CSS loads | press `Ctrl+F5` | fonts and game artwork visible |
| You can log in | use the demo captain account you prepared | dashboard opens |
| Admin opens | `http://127.0.0.1:8000/admin/` | login page |

Two rules for a calm demo:

1. **Do not create data on the saved database** unless the examiner asks. Use an existing account.
2. **Keep the server window visible.** If a page breaks, that window shows the traceback.

If port 8000 is busy:

```bash
./env/Scripts/python.exe manage.py runserver 127.0.0.1:8001
```

Then use `http://127.0.0.1:8001/`.

---

## 2. The 10-minute script

Times are a guide, not a law. Speak in short sentences. Point at the screen.

### Minute 0–1 — What it is

Say:

> "ArenaZ is an esports tournament website built with Django. It has three parts: accounts for users and roles, teams for games and rosters, and tournaments for registrations, brackets and standings. The stack is Python, Django, HTML, CSS and SQLite. There is no JavaScript."

Show the homepage. Point at the three counters under the hero: open tournaments, teams, games. Say they are real database counts, computed in `home()`.

### Minute 1–3 — Public pages and data

1. Click **Games**. Say: "Each card shows the game, its squad size, and how many teams and tournaments it has. Those counts come from one annotated query with `Count` and `distinct=True`."
2. Click one game. Say: "This page lists the teams and tournaments for that game. The relationship is a foreign key from Team to Game and from Tournament to Game."
3. Click **Teams**, then one team. Say: "A team belongs to one game and one captain, and has players. The roster size must equal the game's team size before the team can enter a tournament."

Mention: "The artwork is not stored in the database. The `Game.art` property looks the file path up in the `GAME_ART` dictionary."

### Minute 3–4 — Accounts and roles

1. Click **Join ArenaZ** to show the signup form, but **do not submit** (or submit a throwaway account only if the examiner wants to see it).
2. Say: "Every new user becomes a captain automatically. A Django `post_save` signal creates the `Profile` row with role `captain`. Organizers are created in the admin site."
3. Show the nav: logged-out links versus logged-in links with the username and a Log out button.
4. Say: "Log out only works as a POST, because it changes state, and every POST form carries a CSRF token."

### Minute 4–6 — A captain's work

Log in as the demo captain.

1. **Dashboard**: point at the summary cards, the team list with roster progress, the registrations table and upcoming matches. Say: "The dashboard filters by `captain=request.user` and by matches where the user owns team A or team B, using a `Q` object for the OR in one query."
2. Open a team, click **Add player**. Say: "This form is a `ModelForm` with a custom `clean_in_game_name` that blocks duplicate names inside the same team, case-insensitively."
3. Open **Register** on the open tournament, but stop before submitting. Say: "Before saving, the view checks six rules: registration open, team ownership, same game, roster exactly full, capacity, and no duplicate registration."

### Minute 6–9 — An organizer's work and the bracket

Log in as the organizer (or use the existing tournament page if a bracket already exists).

1. Open the tournament page. Point at status, capacity meter, approved teams, recent results.
2. Say: "Status moves through draft, registration open, registration closed, ongoing, completed. Only the organizer may change it, and only in the allowed direction."
3. Open **Bracket**. Read the round labels: "Round of 8, Quarterfinal, Semifinal, Final. The labels are computed from the number of rounds, not stored."
4. Point at a match card: teams, scores, winner, status. Say: "A match has two team slots that can be empty until the previous round finishes. A bye is a match with status `bye` and a winner but no opponent."
5. Say how the bracket is built: "The number of slots is the next power of two above the number of approved teams. The extra slots become byes. Round 1 matches are created, then the later rounds as empty matches, then the byes are advanced automatically, all inside one transaction."
6. If the event is ongoing and a ready match exists, open **Enter result**, type two scores, submit. Then show the bracket: "The winner moved into the next match, and the next match became ready when both slots were filled."
7. Open **Standings**. Say: "Points are the sum of scores in completed matches. Placement comes from the round a team was eliminated in. Rank sorts by placement, then points, then wins, then fewer losses, then name."

### Minute 9–10 — Close

1. Open **Champions** and say the archive reads completed tournaments with a champion, nine per page.
2. Say: "The standings table is computed on every request. Nothing is stored, so there is no stale table to fix."
3. Say one limitation, honestly: "This is a development build: `DEBUG` is on, the secret key is in settings, password validators are off, and the bracket is single elimination only."

That last sentence earns more marks than hiding the limits.

---

## 3. What to say for each likely question

| Question | Short answer |
|---|---|
| Why Django? | Batteries included: ORM, templates, auth, forms, admin, migrations. Fewer moving parts for a student project. |
| Why SQLite? | One file, no server, built into Python. Enough for one organizer and a demo. |
| Why no JavaScript? | The mobile menu uses a CSS checkbox trick. It keeps the project to one language on the server and no build step. |
| How does a page work? | Browser → `config/urls.py` → app `urls.py` → view → model/ORM → SQLite → template → HTML response. |
| Where are the passwords? | Hashed by Django's `PBKDF2` hasher in `auth_user.password`. No plain passwords are stored. |
| What stops a captain editing another team? | `get_owned_team()` compares `team.captain_id` with `request.user.id` and raises `PermissionDenied` (403). |
| How is the bracket generated? | `generate_bracket()` in `tournaments/bracket.py`: next power of two, byes, round-1 pairs, later rounds, advance byes, set status ongoing — inside `transaction.atomic()`. |
| How are points calculated? | Sum of the team's scores in completed matches. Byes add nothing. |
| How is a tie decided? | Score, then earlier match points, then the organizer picks the tie-break winner with a note. |
| What happens after the final? | `advance_winner` sets `Tournament.champion` and status `COMPLETED`. |
| What would you add next? | Double elimination or a third-place match; password reset; `PROTECT` on deletes; a stored standings table for history; environment-based settings. |

---

## 4. Demo path in one diagram

```mermaid
graph LR
    A[Home] --> B[Games]
    B --> C[Game detail]
    C --> D[Team detail]
    D --> E[Captain dashboard]
    E --> F[Add player]
    E --> G[Register team]
    G --> H[Organizer: registration desk]
    H --> I[Approve]
    I --> J[Generate bracket]
    J --> K[Enter result]
    K --> L[Standings]
    L --> M[Champions archive]
```

If you have only 5 minutes, use the middle: Games → Team → Dashboard → Bracket → Standings.

---

## 5. Talking about the code (without opening 20 files)

Open at most four files, and only ones you can explain line by line:

1. `config/urls.py` — 8 lines, shows the whole routing idea.
2. `accounts/decorators.py` — the role check in 12 lines.
3. `tournaments/bracket.py` — `next_power_of_two` (6 lines), then `advance_winner`.
4. `tournaments/standings.py` — `placement_band`, then the sort key.

Say for each: what goes in, what comes out, and one edge case.

Example for `next_power_of_two`:

> "It doubles a counter until it reaches the value. 5 becomes 8. That is the number of bracket slots."

Example for `advance_winner`:

> "It asks the database for the highest round number. If this match is in that round, the winner is the champion and the tournament is completed. Otherwise it finds the next match by halving the match number and puts the winner into slot A for odd match numbers, slot B for even ones."

---

## 6. If something breaks during the demo

| Symptom | What to do | What to say |
|---|---|---|
| Page is unstyled | `Ctrl+F5` | "The browser cached the old stylesheet." |
| 403 on a form | check the page was not left open too long | "The CSRF token expired; I will reload the form." |
| 404 | check the pk in the URL | "That record does not exist in this database." |
| 500 | read the last line in the server window | "That is a code error; let me show the traceback and the cause." |
| Server stopped | restart `runserver` | "The development server restarts on file change; I will start it again." |

Never say "it worked a minute ago" and keep clicking. Read the traceback. Examiners reward a calm diagnosis.

---

## 7. Demo without logging in

Some examiners only want the public site. The full public story is:

1. Homepage — live counters, featured tournaments, games, champions, teams.
2. Games → game detail.
3. Teams → team detail with roster.
4. Tournaments → tournament detail → bracket → standings.
5. Champions archive.
6. Login page (show the form, do not submit).

All of that needs no account and no database writes.

---

## 8. Demonstration checklist (print this)

- [ ] Server running, homepage loaded, CSS visible
- [ ] Know which account is captain and which is organizer
- [ ] Know which tournament is open and which is ongoing
- [ ] Know one ready match you can score, if any
- [ ] `manage.py check` passed
- [ ] Four files ready to open
- [ ] Three limitations ready to state honestly
- [ ] One improvement ready to propose
- [ ] Water, and a backup of `db.sqlite3` in another folder

---

## 9. Practice questions

1. Which three counters appear on the homepage, and where are they computed?
2. In what order do you show captain features and organizer features, and why?
3. What do you say if the examiner asks where the standings are stored?
4. Which files would you open to prove the role check exists?
5. What is the shortest demo path that still shows the main idea?
6. How do you explain byes in one sentence?
7. What do you do if a form returns 403 during the demo?
8. Why is it good to state a limitation?

---

## 10. Answers

1. Open tournaments, teams and games. They come from `home()` in `accounts/views.py`, which passes `open_total`, `team_total` and the games list.
2. Captain first, organizer second: the viewer follows one person's journey, then sees who runs the event.
3. They are not stored. `compute_standings()` recalculates them on every request from completed matches.
4. `accounts/decorators.py` and `accounts/models.py` (`is_organizer`, `is_captain`).
5. Games → one game → one team → bracket → standings.
6. "A bye is a first-round match where one team has no opponent, so it advances automatically without playing."
7. Reload the form to get a fresh CSRF token, then submit again; say that the token expired.
8. It shows you understand the code and the trade-offs, and it invites a discussion you can control.
