ArenaZ - Portable Django Project
Prepared by Jophin765

ArenaZ is a Django esports tournament site for teams, brackets, match results
and standings. This folder is complete and includes the saved SQLite database.

Requirements
- Windows 10 or Windows 11
- Python 3.12.x (64-bit)
- A web browser
- VS Code (recommended)

The project does not need Node.js, a JavaScript framework, Bootstrap, Tailwind
or an internet connection. Fonts and images are stored inside the project.


1. EXTRACT THE ZIP

Right-click ArenaZ_Jophin765_Portable.zip and choose "Extract All".

Or use PowerShell:

    Expand-Archive -Path "$HOME\Downloads\ArenaZ_Jophin765_Portable.zip" -DestinationPath "$HOME\Downloads" -Force

This creates the folder:

    C:\Users\<your-name>\Downloads\ArenaZ


2. OPEN THE PROJECT IN VS CODE

Open PowerShell and run:

    cd "$HOME\Downloads\ArenaZ"
    code .

If the "code" command is not found, open VS Code, choose File > Open Folder,
and select the ArenaZ folder.


3. CHECK PYTHON

Run:

    py --version
    py -3.12 --version

ArenaZ was tested with Python 3.12.10. Python 3.12.x is recommended.

If Python is missing, install the 64-bit Python 3.12 from python.org. During
installation, tick "Add python.exe to PATH". Then close and reopen PowerShell.

If "py" is not available, use "python" in place of "py" in the commands below.


4. CREATE A VIRTUAL ENVIRONMENT

Run:

    py -3.12 -m venv .venv

Or, if "py" is not available:

    python -m venv .venv


5. ACTIVATE THE VIRTUAL ENVIRONMENT IN POWERSHELL

Run:

    Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
    .\.venv\Scripts\Activate.ps1

The prompt should now start with "(.venv)".

If activation is blocked, run the Set-ExecutionPolicy command again in the same
PowerShell window, then run the activation command again.


6. INSTALL DEPENDENCIES

Run:

    python -m pip install --upgrade pip
    python -m pip install -r requirements.txt


7. APPLY MIGRATIONS SAFELY

Run:

    python manage.py migrate

This applies only migrations that are missing from the included database. It
does not delete users, teams, players, tournaments, registrations, matches or
scores.

Do not delete db.sqlite3. Do not run "flush". Do not create a new database.

You can check the project with:

    python manage.py check


8. START THE DEVELOPMENT SERVER

Run:

    python manage.py runserver

Keep the PowerShell window open while you use the site.

To stop the server, press Ctrl+C.


9. OPEN ARENAZ IN YOUR BROWSER

Open this address:

    http://127.0.0.1:8000/

The admin page is here:

    http://127.0.0.1:8000/admin/

Use an existing account that has admin access. Account passwords are stored in
the database as Django password hashes. No passwords are written in this file.


NEXT TIME YOU START THE PROJECT

Open PowerShell, then run:

    cd "$HOME\Downloads\ArenaZ"
    .\.venv\Scripts\Activate.ps1
    python manage.py runserver

Then open http://127.0.0.1:8000/ again.


SAVED DATABASE

The file db.sqlite3 is included and already contains the saved project data:

- 14 users
- 13 teams
- 65 players
- 4 games
- 1 tournament
- 8 registrations
- 7 matches

Keep a copy of db.sqlite3 before you make changes. To make a backup, copy the
file to another folder. Do not rename or move the original file.


PROJECT FOLDERS

    accounts/       User accounts, login, signup and dashboards
    teams/          Games, teams and players
    tournaments/    Tournaments, registrations, brackets and standings
    config/         Django settings and URL configuration
    templates/      HTML templates
    static/         CSS, images, logos, game artwork and fonts
    db.sqlite3      Saved SQLite database
    manage.py       Django command-line tool


TROUBLESHOOTING

"python is not recognized"
Install Python 3.12 and tick "Add python.exe to PATH". Reopen PowerShell.

"Activate.ps1 cannot be loaded"
Run:
    Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
Then activate the virtual environment again.

Port 8000 is already in use
Run the server on another port:
    python manage.py runserver 127.0.0.1:8001
Then open http://127.0.0.1:8001/

Styles or images are missing
Make sure you started the server from the folder that contains manage.py.
Run:
    python manage.py check
