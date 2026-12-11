# Build log

## Summary after Step 8

Courtside runs locally with the staff wizard, team and scramble schedules, division codes, score entry and locking, audit history and standings. Rachel’s four-team league produces 32 matches over four weeks, 16 per team. All 20 tests passed on both SQLite and PostgreSQL. The [phone and desktop screenshots](screenshots/) cover all five required screens.

| Demo division | Player | Spectator |
| --- | --- | --- |
| Men’s Intermediate | `ACE-234` | `SEE-234` |
| Beginner Scramble | `RAY-789` | `SEE-789` |

The local staff account is `court-demo`. The first seed run generates its password. See the [README](../README.md) for startup and password reset instructions.

**Remaining work** is Eli’s review, publication to a remote repository, deployment and verification at a public URL. The Render configuration and production server were tested locally. Work stopped at the Step 8 local gate.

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

## Step 7 · Design and demo

Applied the court palette, mobile layouts, keyboard focus styles and large touch targets. Added an idempotent demo with two divisions, four scored games and a locally generated staff password. Production seeding leaves staff credentials to the environment. All 18 tests passed. Playwright captured [ten screenshots](screenshots/) of home, schedule, standings, score entry and wizard at 375px and 1280px. Both sizes passed horizontal overflow, visible control height and JavaScript error checks.

## Step 8 · Local deployment checks

Added the executable build script, validated the Blueprint against Render’s schema and documented setup and demo access. Ran the build twice against disposable PostgreSQL to check initial creation and repeat builds. Local HTTPS requests to Gunicorn loaded the home page, WhiteNoise’s hashed CSS, both demo schedules and the staff desk after sign-in. Django’s deployment check reported two HSTS advisories about subdomains and preloading. HTTPS enforcement is scoped to the configured host.

Final integration checks caught two edge cases. Even game counts now stay exact for odd team rosters after an odd-count week, and a score in any division protects that session from regeneration. The full 20-test suite passed on SQLite and PostgreSQL. Django system and migration-drift checks passed. The local-only stop follows AGENTS.md.
