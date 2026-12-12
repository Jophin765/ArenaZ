ArenaZ - Portable Django Project
Prepared by Jophin765
Version: Ultimate Complete upgrade, December 2026

ArenaZ is a Django esports tournament site for teams, rosters, brackets,
match results and champions. This folder is complete and includes the saved
SQLite database.

Requirements
- Windows 10 or Windows 11
- Python 3.12.x (64-bit)
- A web browser
- VS Code (recommended)

The project does not need Node.js, a JavaScript framework, Bootstrap, Tailwind
or an internet connection. Fonts and images are stored inside the project.


1. EXTRACT THE ZIP

Right-click ArenaZ_Jophin765_Ultimate_Complete.zip and choose "Extract All".

Or use PowerShell:

    Expand-Archive -Path "$HOME\Downloads\ArenaZ_Jophin765_Ultimate_Complete.zip" -DestinationPath "$HOME\Downloads" -Force

This creates the folder:

    C:\Users\<your-name>\Downloads\ArenaZ


2. OPEN THE PROJECT IN VS CODE

Open PowerShell and run:

    cd "$HOME\Downloads\ArenaZ"
    code .

If the "code" command is not found, open VS Code, choose File > Open Folder,
and select the ArenaZ folder.


3. CHECK PYTHON AND INSTALL DEPENDENCIES

    py -3.12 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install --upgrade pip
    python -m pip install -r requirements.txt

If activation is blocked, run:

    Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

Then activate again.


4. APPLY MIGRATIONS

    python manage.py migrate

This applies only migrations that are missing from the included database. It
does not delete users, teams, players, tournaments, registrations, matches or
scores. Do not delete db.sqlite3. Do not run "flush".

Check the project with:

    python manage.py check


5. START THE DEVELOPMENT SERVER

    python manage.py runserver

Keep the PowerShell window open while you use the site. Stop it with Ctrl+C.
Open this address:

    http://127.0.0.1:8000/

The Django admin page is here:

    http://127.0.0.1:8000/admin/


WHAT THE DATABASE CONTAINS

- 28 user accounts (14 new captain accounts and the existing accounts)
- 35 teams: 13 existing Valorant teams (all with a linked captain player),
  14 anime teams, 8 Street Fighter individual entries
- 141 players
- 10 games (Valorant, PUBG, Call of Duty, League of Legends, Apex Legends,
  Counter-Strike 2, Dota 2, Rocket League, Overwatch, Street Fighter)
- 3 tournaments with full brackets and stored results:
  ArenaZ Valorant Championship, OVERWATCH ARENAZ FREE MEMBERSHIP TOURNAMENT,
  STREET FIGHT ARENAZ 2026
- 28 registrations and 29 matches

The two new tournaments contain SIMULATED demonstration results. These
tournaments are hidden from every page of the site. Viewers, captains and
organizers cannot open them, and they do not appear in lists, brackets,
standings or the champions archive. The data stays in the database and in the
Django admin page only. Do not present these results as real competition
results.


TEAM ROSTERS

Each game stores its own squad size. Do not use one squad size for all games.

- PUBG: 4 starting players and 1 optional substitute.
- Overwatch: 5 starting players and 1 optional substitute.
- Street Fighter: 1 player per entry (individual competition).

The captain holds one starting slot. The captain is the team owner account and
appears only once in the roster. A team can have at most one substitute. A
substitute never counts in the starting lineup. A team can enter a tournament
only when the starting lineup is complete.

Attack on Titan (PUBG): Eren Yeager is the captain and a starter. Mikasa
Ackerman, Armin Arlert and Levi Ackerman are starters. Erwin Smith is the
substitute.

Tung Tung Tung Tung Sahur has only three real people, so the team stays
incomplete and cannot enter a tournament. No players were invented for it.


SUBSTITUTIONS

A captain can swap the substitute into the starting lineup before a match
starts. The replaced starter moves to the substitute slot. The captain cannot
be replaced. An organizer starts a match from the bracket page. When a match
starts, the lineup is copied into the match record and locked. Substitutions
are then refused by the server, not only by the page. Every swap is stored in
the Substitution table with the match, both players and the captain who asked.


CAPTAIN ACCOUNTS

The 14 captain accounts use the supplied emails. Initial passwords are
private. They are NOT inside this ZIP and NOT inside any template or
JavaScript file. The private file "ArenaZ_CAPTAIN_CREDENTIALS.txt" holds the
login details and stays outside the public release.

Each captain can change the password in Dashboard > Account settings. The
display name can also be changed there, for example to "Ubel" or
"Jean-Luc O'Connor".

To create the accounts again on an empty database, place a JSON file that maps
each email to a password at the project root (arenaz_credentials.private.json)
and run:

    python manage.py seed_arenaz --report ArenaZ_CAPTAIN_CREDENTIALS.txt

The command is idempotent. It checks existing records first, so a second run
does not duplicate accounts, teams, players, registrations, matches or
champions. Without the JSON file it creates the accounts with random passwords
and prints a warning. Do not commit the JSON file or the report file.


ORGANIZER AND VIEWER ROLES

- Organizer: creates tournaments, opens and closes registration, approves or
  rejects entries, starts matches, enters results, sees incomplete teams.
- Captain: manages only their own team, roster and substitutions.
- Viewer: read-only pages.

Organizer access is the Django admin superuser or an account whose profile role
is "organizer".


LEGACY TEAM REPAIR

Teams created before the captain-linked roster architecture can be repaired
with one command. It links an existing player record to the captain account,
or adds the captain player only when a starting slot is free. It never guesses
and never fills a full roster.

    python manage.py repair_legacy_valorant_teams --dry-run
    python manage.py repair_legacy_valorant_teams
    python manage.py repair_legacy_valorant_teams --link TEAM_ID=PLAYER_ID

The command is idempotent and uses one database transaction. The audit report
is in ArenaZ_VALORANT_CAPTAIN_REPAIR_REPORT.txt. All 13 Valorant teams now have
a linked captain player. Six of them were linked with --link after the team
owner named the captain player, because their roster was full.


DEMONSTRATION SEED COMMAND

    python manage.py seed_arenaz

It creates the supplied teams, players and the two demonstration tournaments.
Passwords are hashed with the Django authentication system. Plain text
passwords are never stored in a database column.


DEVELOPER CHECKS

    python manage.py check
    python manage.py makemigrations --check
    python manage.py migrate --check
    python manage.py test

The automated test suite covers accounts, rosters, substitutions, brackets,
results, champions, and the seed command.


PROJECT FOLDERS

    accounts/       Users, login, signup, dashboards, seed command
    teams/          Games, teams, players and roster rules
    tournaments/    Tournaments, registrations, brackets, standings
    config/         Django settings and URL configuration
    templates/      HTML templates
    static/         CSS, images, logos, game artwork and fonts
    ArenaZ_Learning_Guide/  22 self-study documents
    db.sqlite3      Saved SQLite database
    manage.py       Django command-line tool


BACKUP

An untouched copy of the project before this upgrade is in _backup_original/.
The earlier release stays in ArenaZ_Jophin765_Enhanced_Portable.zip. Keep a
copy of db.sqlite3 before you change data.


TROUBLESHOOTING

"python is not recognized"
Install Python 3.12 and tick "Add python.exe to PATH". Reopen PowerShell.

"Activate.ps1 cannot be loaded"
Run: Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
Then activate the virtual environment again.

Port 8000 is already in use
    python manage.py runserver 127.0.0.1:8001
Then open http://127.0.0.1:8001/

Styles or images are missing
Start the server from the folder that contains manage.py and run
python manage.py check.
