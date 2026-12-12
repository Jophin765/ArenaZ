ARENAZ - Esports Tournament Management System
================================================

A Django application for managing esports tournaments including:
- Team and player management
- Tournament creation and bracket generation
- Single-elimination brackets with byes
- Match result entry and standings calculation
- Champion tracking

REQUIREMENTS
------------
- Python 3.12
- Django 4.x

SETUP
-----
1. Extract this archive
2. Configure environment variables:
   - DJANGO_PRODUCTION=1 (for production, optional for development)
   - SECRET_KEY=<your-secret-key> (REQUIRED in production)
   - ALLOWED_HOSTS=<comma-separated-hosts> (REQUIRED in production)
3. Run: python manage.py migrate
4. Run: python manage.py runserver

PRODUCTION SETUP
----------------
For production deployment:
export DJANGO_PRODUCTION=1
export SECRET_KEY='your-production-secret-key'
export ALLOWED_HOSTS='example.com,www.example.com'
python manage.py runserver 0.0.0.0:8000

DEVELOPMENT SETUP
-----------------
For local development, no environment variables are required.
DEBUG will default to True and use an insecure SECRET_KEY.
export DJANGO_PRODUCTION=0  # or leave unset
python manage.py runserver

CREDENTIALS
-----------
Captain credentials are stored separately in ArenaZ_CAPTAIN_CREDENTIALS.txt
Do not include this file in public distributions.

DATABASE
--------
The included db.sqlite3 contains 13 completed tournaments with verified results.
Do not modify this database unless you understand the consequences.

FOR MORE INFORMATION
--------------------
See the ArenaZ_Learning_Guide directory for documentation.
