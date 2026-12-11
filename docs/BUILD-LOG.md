# Build log

Local build in progress.

## Step 1 · Project skeleton

Created the Django project and league app with Python 3.11, SQLite, WhiteNoise and environment-based Render settings. Used America/Chicago for Waco play dates and included the PostgreSQL driver. `manage.py check` and `manage.py test` passed (0 tests).

## Step 2 · Models and admin

Added the seven domain models, migration and raw admin screens. Both code roles share a unique database column so a collision across roles is retried. Per-session game counts are stored as a list for variable weekly targets. Checks and both code tests passed, including a forced cross-role collision.
