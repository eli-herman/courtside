# Courtside

Courtside is a Django pickleball league manager for Rachel Carter at Waco Regional Tennis Center. Rachel wanted four men’s teams to play 16 games each over four weeks, with control over how many courts the division uses. With four games per team per week, Courtside schedules all 32 matches and carries the opponent rotation into the next week.

## Run locally

From the directory containing `manage.py`, run the following with Python 3.11 and uv.

```sh
uv venv --python 3.11
source .venv/bin/activate
uv pip install -r requirements.txt
python manage.py migrate
python manage.py demo
python manage.py runserver
```

Open the [local home page](http://127.0.0.1:8000/). The first demo run prints the local admin username `court-demo` and a generated password. Use them at [Staff sign in](http://127.0.0.1:8000/login/). To choose a new local password, run `python manage.py changepassword court-demo`. The league desk supports co-admins. A superuser created with `python manage.py createsuperuser` can also use the [Django data admin](http://127.0.0.1:8000/admin/).

## Try the Waco Club Series

| Division | Player code | Spectator code |
| --- | --- | --- |
| Men’s Intermediate · four fixed teams | `ACE-234` | `SEE-234` |
| Beginner Scramble · seven players | `RAY-789` | `SEE-789` |

Type either code on the home page. Lowercase, spaces and dashes all work. These are the initial seed codes. Running `demo` again prints the current codes and preserves rosters, scores and passwords.

1. Open the men’s schedule with `ace 234`. Choose a date to see its rounds, waves and court assignments. Open **My games** and choose a player to see their matches across all four sessions.
2. Enter 11–10 for an open game. **Standings** updates wins and losses, points scored and point differential. A spectator can follow the same games with a read-only code.
3. Sign in to the **League desk** and open a division. Correct the score and open it again to see who changed it and the old and new values. Players’ score access locks seven days after play by default.
4. Choose **Create league** to set the session count, court allocation and weekly game counts. Paste teams as `Name A / Name B` or scramble players one per line. Review the generated matches before publishing and sharing the codes.

A wave uses up to the division’s court allowance. Courts are numbered within each division. The director coordinates court sharing between divisions. Scramble schedules rotate partners and byes, with individual standings. The same server-rendered screens work courtside on a phone or at the desk on a laptop. The app has no club subscription fee.

## Local checks

```sh
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

The [build log](docs/BUILD-LOG.md) records all eight steps, including the local production smoke test. The [screenshots](docs/screenshots/) show the five required screens at 375px and 1280px.

## Render configuration

The supplied `render.yaml` defines a free Python web service with Gunicorn, WhiteNoise and SQLite. Render's free plan allows one free Postgres database per workspace, and another project already uses it. The demo league is re-seeded on every deploy, so data entered on the live demo is not permanent. Set `DATABASE_URL` to any Postgres URL to switch to persistent storage. The build script installs dependencies, collects static assets, applies migrations, optionally seeds the demo when `SEED_DEMO=1`, and creates the initial superuser from `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_EMAIL` and `DJANGO_SUPERUSER_PASSWORD`. Subsequent builds preserve that account. Render generates `SECRET_KEY` and supplies the external hostname.

The free Postgres instance expires after 30 days. The Blueprint is prepared for a course demonstration. [Render Blueprint reference](https://render.com/docs/blueprint-spec) · [Free instance terms](https://render.com/docs/free)
