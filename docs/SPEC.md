# Pickleball League Manager: spec v1

**Course:** MIS 4357, Django Project 2 (late; Eli is finishing it after the portfolio).
**Client:** Rachel Carter, Director of Pickleball, Waco Regional Tennis Center.
**Source:** class client meeting, `../../transcripts/en-Django - I (client meeting).txt` (lines ~205–616). Quotes below are from it.
**Deliverable:** a deployed Django web app (live URL), mobile-first, that Rachel could actually run a league on.

## 1. The problem

Rachel runs leagues on Swish (and sometimes Pickleball Brackets). Her pain points:

1. **She can't control the number of games.** Swish picked a max of 12 games for 4 men's teams; she wanted 16 for a 4-week league. "I need to be able to control some of the things that it does."
2. **She can't control courts.** She has 8 courts but might give a division only 3. "Court 1, 2 and 3, you're playing right here. Court 4, 5 and 6, you'll go on after they're finished."
3. **Tools are slow** and players waiting 15 minutes between games play worse.
4. **Join codes are confusing**: players mix up 0 and O, and codes are case-sensitive.
5. **Wrong scores**: someone entered reversed scores a week later and it changed who moved up.
6. **She runs everything from her phone**, and the battery dies. She wants a laptop-friendly web app too.

The app must schedule automatically from her inputs: "It should automatically figure this out once we have those variables in."

## 2. Users and roles

| Role | How they get in | Can |
|---|---|---|
| **Admin** (Rachel) | Username + password (Django auth, `is_staff`) | Everything below, plus add/remove other admins |
| **Co-admin** | Created by an admin | Same rights as admin ("they can have the same rights") |
| **Player** | Enters a division's **join code** (no account) | See schedule and standings; enter scores for their division |
| **Spectator** | Enters a division's **spectator code** (no account) | Read-only: schedule, scores, standings ("flip through my games") |

Default (not stated by Rachel): players don't create accounts. The join code is the access. This keeps the "type a code and go" flow she described.

## 3. Domain model

- **League**: name, start date, format (`single_day` or `weekly`), number of sessions (e.g. 4 weeks), day/time note, courts available (1–8, default 8), score target (default 11), score lock days (default 7), status (draft / scheduled / finished).
- **Division**: belongs to a league. `level` (Beginner / Intermediate / Advanced) × `kind` (Women's / Men's / Mixed / Scramble). Has its own `courts_allowed` (≤ league courts, e.g. 3), `games_per_session` (per team or per player), `join_code`, `spectator_code`.
  - "The code for women's beginner may be different than the code for men's beginner": **codes are unique per division**.
- **Player**: name, optional gender (only used to validate Mixed pairs), belongs to a division. Rachel enters names herself: "they don't have to enter themselves."
- **Team** (team divisions only): two players, fixed for the whole league. Women's = 2 women, Men's = 2 men, Mixed = 1 man + 1 woman.
- **Session**: one play date (week 1…N, or a single day). Belongs to a league.
- **Round**: a session is split into rounds; in a round every team (or player) plays at most once.
- **Wave**: if a round has more games than `courts_allowed`, it is split into waves (wave 1 on courts 1–3, wave 2 after).
- **Game**: session, round, wave, court number, side A, side B, score A, score B, entered_at, entered_by (code + typed name), locked flag.
  - Team divisions: side = a Team.
  - Scramble: side = two Players (partners for that game only).
- **ScoreEdit** (audit log): game, old scores, new scores, who, when. Admin can always override; every change is logged.

## 4. Scheduling rules (the core of the project)

**Everybody plays everybody in their division.** No pools for this project (Rachel: "keep it to where everybody plays everybody else"). Singles is out of scope.

### 4.1 Team divisions (Women's / Men's / Mixed)
1. Generate a **round robin** with the circle method. With N teams, one cycle = N−1 rounds (N if odd, with a bye), each pair meets once.
2. Rachel sets **games per team per session** (e.g. 6 in week 1, 8 in week 2). Keep generating rounds, cycling the round robin again when one cycle ends, until every team has its game count. No artificial cap (this is the Swish limitation she hates).
   - Example: 8 teams playing each other twice = 14 games per team (7 opponents × 2).
   - Example: 4 teams, 4 weeks, 16 total games per team: 4 games per week, cycles repeat across weeks.
3. **Balance**: across the whole league, the difference in games played between any two teams is at most 1; repeated matchups are spread out (don't play the same team twice in a row if avoidable).
4. **The same teams carry over week to week** ("I want the same teams on week one…"). The round-robin cycle continues across sessions instead of restarting.
5. **Courts**: games in a round are assigned courts 1..`courts_allowed`. Extra games spill into the next wave. Show it as "Round 2 · Wave 1 · Court 3".

### 4.2 Scramble
- Individuals. Every round, players are grouped into foursomes; **partners rotate** so you play with as many different people as possible ("I'll play with him one time, him one time, him one time").
- Use a greedy search with random restarts that minimizes, in order: repeated partners, then repeated opponents, then uneven byes. Seeded RNG so a schedule is reproducible.
- If the player count isn't a multiple of 4, the extras sit out (bye) and byes rotate fairly. Rachel's example had 7 people.
- Standings are **individual**.

### 4.3 Optional playoff (stretch, do last)
Admin picks the top 2, 4, 6 or 8 from the standings. For scramble, those players play their own round robin with rotating partners ("the bracket is exactly the same as a round robin"). For teams, the same round robin among the qualifying teams. Keep it to that. No elimination brackets.

## 5. Scores and standings

- Games are played to the league's score target (default 11). **Do not enforce win-by-2** (Rachel showed an 11–10 game). Validate: no ties, at least one side reached the target, no negative numbers.
- Players enter their own scores after the game (not point by point).
- **Lock**: a game locks `score_lock_days` after its session date (default 7). After that, only an admin can edit it. "If they put in their scores, you want it to lock, let's say, after a week."
- Admin can **correct any score**, and every change goes into the audit log, which solves the reversed-score story.
- Stretch (Rachel: "for my little thing, no; if you're going big, yes"): the other side confirms a score. Leave it out of v1.

**Standings order** (Rachel's tiebreakers):
1. Wins (show W–L)
2. Total points scored
3. Point differential (points for − points against)

Show all three columns, so a 0.4-point race is visible.

## 6. Codes

- 6 characters from an unambiguous alphabet: `ABCDEFGHJKMNPQRSTUVWXYZ23456789` (no 0/O, 1/I/L).
- **Case-insensitive** on entry; ignore spaces and dashes. Display as `ABC-DEF`.
- Unique across all divisions. Admin can regenerate a code.
- The landing page has **one input**: "Enter your code." The app figures out whether it's a join or spectator code and where to send you ("based on that, it would know exactly where to put them").

## 7. Screens

**Public (mobile-first)**
1. **Home**: one big code box. That's it.
2. **Division home** (after a code): tabs for *Schedule* (grouped by session → round → wave, with court numbers; "now/next" for the current session), *Standings*, *My games* (pick your name once; stored in the session).
3. **Enter score** (join code only): two number inputs, big tap targets, confirm, done. Shows "Locked" after the lock date.

**Admin (laptop-friendly, works on phone)**
4. **Leagues list** and **Create league** wizard: league settings → divisions (level × kind, courts, games per session) → players/teams (paste a list of names, one per line; pairs for team divisions) → **Generate schedule** → review → publish.
5. **Division admin**: codes (copy / regenerate), schedule, standings, edit any score (with audit log), regenerate future sessions if players change.
6. **Admins**: add/remove co-admins.
7. Django admin stays available for raw data.

**Design**: simple, fast, clean, with a good color scheme and **no red** ("red means yuck"). Suggested palette: court green + sky blue + a ball-yellow accent on white. Server-rendered Django templates and Bootstrap 5. Minimal JS. Every page should load fast on a phone over court Wi-Fi.

## 8. Out of scope for v1
Skill ratings (DUPR), pools, singles, elimination brackets, payments, push notifications, native app, opponent score confirmation, a location field (Rachel's pet peeve is being forced to enter one).

## 9. Acceptance criteria (what "done" means)
1. Rachel creates a 4-week Men's Intermediate league with 4 teams, 3 courts, 4 games per team per week. The schedule has 16 games per team total, every pair meets the same number of times (±1), and no round uses more than 3 courts at once.
2. 8 teams, "play each other twice" → 14 games per team, each pair exactly twice.
3. A 7-player scramble: nobody partners the same person twice until it's unavoidable, and byes differ by at most 1.
4. Join code `abc def` and `ABC-DEF` both work, and `0`/`O` never appear in a code.
5. A player enters 11–6, the standings update, and after the lock date the edit button is gone for players. An admin edit is logged with old → new.
6. Standings sort: wins, then total points, then point differential, and a test covers each tiebreak.
7. A spectator code can view everything and edit nothing (POST to the score URL returns 403).
8. Deployed at a public URL. Works on an iPhone-width screen (375px) without horizontal scroll.
