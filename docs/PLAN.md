# Build plan (for Codex)

Read `SPEC.md` first. Build in this order. Each step ends with its **done when** passing. Commit after each step. Don't start the next step until the current one is green.

Stack: Python 3.11, Django 5.2, Bootstrap 5 (CDN), SQLite locally, Postgres on Render (`dj-database-url`), WhiteNoise, gunicorn. Mirror the deploy setup in `../../ai-portfolio` (settings pattern, `build.sh`, `render.yaml`, `.gitignore`).

---

### Step 1: Project skeleton
- `django-admin startproject pickleball_site .`, app `league`.
- Settings: `DEBUG` off when `RENDER` is set, `SECRET_KEY` from env, `ALLOWED_HOSTS` from `RENDER_EXTERNAL_HOSTNAME`, WhiteNoise, `dj_database_url`.
- `requirements.txt`, `.gitignore` (`.venv/`, `db.sqlite3`, `staticfiles/`, `**/patterns/`, `.env`, `.DS_Store`).
- **Done when:** `python manage.py check` and `python manage.py test` pass (0 tests is fine).

### Step 2: Models + admin
- Models from SPEC §3: League, Division, Player, Team, Session, Game, ScoreEdit. Use `TextChoices` for level/kind/format.
- `codes.py`: `new_code()` (6 chars, SPEC §6 alphabet, unique across join+spectator codes), `normalize(raw)` (upper, strip spaces/dashes), `display(code)` → `ABC-DEF`.
- Register everything in the Django admin.
- **Done when:** tests prove codes never contain `0 O 1 I L`, normalize handles `abc def` / `ABC-DEF`, and codes are unique per division.

### Step 3: Scheduler (pure Python, no Django imports), the most important step
- `league/scheduling/round_robin.py`: circle method; `team_schedule(team_ids, games_per_team_per_session: list[int], courts: int) -> list[Session[Round[Wave[Game]]]]`. Continue the cycle across sessions. Balance counts (±1) and spread repeats.
- `league/scheduling/scramble.py`: `scramble_schedule(player_ids, rounds_per_session: list[int], courts: int, seed: int)`. Greedy foursomes plus random restarts minimizing (repeat partners, repeat opponents, bye imbalance).
- `league/scheduling/courts.py`: split a round's games into waves of ≤ `courts`, assigning court numbers 1..courts.
- **Done when:** unit tests cover SPEC §9 items 1, 2 and 3 exactly, plus: odd team counts get byes, no team plays twice in one round, no player appears twice in one scramble round, and the same seed gives the same schedule.

### Step 4: Standings
- `league/standings.py`: build rows from final games (team or individual). Sort by wins desc, total points desc, point differential desc, then name.
- **Done when:** tests cover each tiebreak level (SPEC §9 item 6).

### Step 5: Admin flow (staff only)
- Login/logout (Django auth views). `@staff_member_required` on all admin pages.
- Create-league wizard (SPEC §7.4): league form → divisions formset → paste players (one per line; for teams, `Name A / Name B` per line) → generate → review → publish. Generating writes Session/Game rows from the Step 3 scheduler.
- Division admin: show/copy/regenerate codes, schedule, standings, edit any score (writes ScoreEdit), and "regenerate future sessions" (only sessions with no scores).
- Manage admins: list staff users, add (username + temp password), remove (can't remove yourself).
- **Done when:** a test client run of the whole wizard creates the SPEC §9.1 league, and non-staff get redirected to login on every admin URL.

### Step 6: Public flow (codes)
- Home: one code input → normalize → look up join or spectator code → store `division_id` + `can_edit` in the session → redirect to the division home.
- Division home tabs: Schedule (session → round → wave → court), Standings, My games (choose your name once, remembered in the session).
- Score entry (join only): validate per SPEC §5 (target reached, no tie, ≥0). Refuse after lock unless staff. Log to ScoreEdit.
- **Done when:** tests cover SPEC §9 items 4, 5 and 7 (spectator POST → 403; locked game → players can't edit; admin edit logged).

### Step 7: Design pass
- Mobile-first templates, 375px wide with no horizontal scroll, ≥44px tap targets, big code box on home.
- Palette (no red): court green `#2F7D5B`, sky `#3A7CA5`, ball yellow `#E8C547`, ink `#1F2933`, light background `#F7F9F8`. Errors use orange `#C2410C`, never red.
- Seed command `python manage.py demo` that creates a demo league (4-team men's + 7-player scramble, a few scores entered) and prints the codes and an admin login.
- **Done when:** Playwright or manual screenshots at 375px and 1280px of: home, schedule, standings, score entry, wizard.

### Step 8: Deploy
- `build.sh` (install, collectstatic, migrate, `demo` if `SEED_DEMO=1`, createsuperuser from env), `render.yaml` with a free Postgres database.
- README: what it is, the client problem, how to run, demo codes, how to log in as admin.
- **Done when:** the live URL serves the home page, and the demo join code shows the demo schedule.

### Stretch (only after Step 8)
Playoff round robin (SPEC §4.3), score confirmation by the other side, CSV export of standings.

---

## Rules for the agent
- Keep the scheduler pure and fully unit-tested. It's what Rachel cares about.
- Don't add features from §8 (out of scope).
- No red anywhere in the UI.
- Never commit secrets, `db.sqlite3` or `.env`.
- Commit messages are short and in plain English. Author: Eli Herman, email `50721369+eli-herman@users.noreply.github.com`.
- Don't push or create a GitHub repo. Eli will review first.
