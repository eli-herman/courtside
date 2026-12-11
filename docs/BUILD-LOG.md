# Build log

Local build in progress.

## Step 1 · Project skeleton

Created the Django project and league app with Python 3.11, SQLite, WhiteNoise and environment-based Render settings. Used America/Chicago for Waco play dates and included the PostgreSQL driver. `manage.py check` and `manage.py test` passed (0 tests).

## Step 2 · Models and admin

Added the seven domain models, migration and raw admin screens. Both code roles share a unique database column so a collision across roles is retried. Per-session game counts are stored as a list for variable weekly targets. Checks and both code tests passed, including a forced cross-role collision.

## Step 3 · Scheduler

Implemented pure-Python team and scramble schedules with numbered court waves. Even team rosters continue the circle across weeks. Odd rosters use rotating Hamiltonian cycles and carry a half-game forward when an exact weekly count is impossible. Scramble uses seeded greedy restarts and favors candidates with balanced byes. All 7 tests passed, including 16 games per team, the 8-team double round robin, court limits, and ten repeat-free rounds for seven players. A separate sweep of 128 seven-player schedules passed the partner and bye checks.

## Step 4 · Standings

Counted completed games for fixed teams or both scramble partners and retained unplayed entries at 0–0. Equal records use case-insensitive name order after wins, points and differential. All 9 tests passed, including each tiebreak and both scoring formats.

## Step 5 · Staff flow

Built staff authentication, a resumable draft wizard, schedule review and publication, division codes, standings, audited score correction, roster additions, future-session regeneration and co-admin access. Regeneration operates within the selected division and preserves past dates and every game in a session with a recorded score. Removing an admin revokes staff access while preserving their account. All 13 tests and Django checks passed. The wizard produced Rachel’s 32 matches and every staff desk route redirected anonymous and non-staff requests to sign in.

## Step 6 · Public flow

Connected code entry, dated schedules with now/next waves, standings, remembered player selection and score entry. Now/next uses the earliest two unfinished waves on today’s schedule. Each request checks the current code so replacement revokes earlier sessions. Games lock at local midnight on the session date plus the lock period. All 17 tests passed, including both code spellings, 11–6 standings, spectator and cross-division restrictions, the lock boundary and the audited staff correction.
