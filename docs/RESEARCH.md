# Competitor research (first pass, 2026-12-10)

A quick scan so the app's choices are grounded. **Codex or Eli: deepen this before the final presentation** (pricing pages, try each app's free tier, read r/Pickleball threads). Items marked *(Rachel)* come from the client meeting. The rest come from the linked sources.

## What Rachel uses today

### Swish (swishsportsapp.com / swishtournaments.com): her main tool
- **Does:** round robins (rotating partners, set partners, mixed, team), leagues, tournaments, brackets built from standings, players enter their own scores, live results, an AI "create a league" prompt. Phone/iPad-first. [Swish help center](https://swishtournaments.com/help-center/), [swishsportsapp.com](https://swishsportsapp.com/)
- **Gaps:**
  - Auto-picks the number of games and **won't let her go past its limit** (4 teams capped at 12; she wanted 16). *(Rachel)*
  - Won't let her **choose courts** or stage waves ("courts 1–3 now, 4–6 after"). *(Rachel)*
  - **Requires a location** field. *(Rachel)*
  - Phone-centric: she runs events from her phone and the battery dies. *(Rachel)*
  - Codes are **case-sensitive** and allow `0`/`O` confusion. *(Rachel)*
  - **Went paid in 2026**, and casual groups are looking for free alternatives. [r/Pickleball: "Swish is going paid"](https://www.reddit.com/r/Pickleball/comments/1qon33q/swish_is_going_paid_whats_the_best_free/), [Facebook club thread](https://www.facebook.com/groups/1340630926008388/posts/33452173817760682/)

### Pickleball Brackets (now part of pickleball.com): tournaments
- **Gaps:** **slow**, and **players can't enter their own scores**. They walk them to the tournament desk, and with ~200 players the line backs up. *(Rachel)*

## Other players in the market

| Tool | Best at | Gap for Rachel |
|---|---|---|
| **CourtReserve** | Facility booking, memberships, billing | ~$329/mo and up; heavy setup; built for court rental, not league scheduling. [KrazyPickles guide](https://agents.krazypickles.com/best-pickleball-league-software-for-local-clubs-in-2026) |
| **PlayTime Scheduler** | Open-play sign-ups and community; large user base; Free / $29.99 / $39.99 tiers | Session sign-up, not fixed-roster leagues with standings. [FlexLeague+ comparison](https://www.flexleagueplus.com/blog/best-pickleball-scheduling-app) |
| **PlayMore** | Open-play rotations, RSVP, waitlists, QR join | "Not the right fit" for fixed-roster leagues with standings (same source) |
| **FlexLeague+** | Competitive leagues: DUPR, Stripe payments, playoffs | Paid and heavy. Rachel explicitly doesn't want DUPR yet ("more confusing") |
| **Pickleheads, RIVL, Picklr, KrazyPickles** | Free casual groups, stats, Elo-style ratings | Casual focus; light on court-controlled league scheduling |
| **TeamSnap** | Generic team management | Not built for rotating-partner doubles |

(The comparison articles come from vendors who rank themselves first. Treat their claims about competitors as leads to verify, not facts.)

## Where our app wins (put this in the README and the demo)

1. **Rachel controls the numbers:** any games-per-session count, any number of courts, explicit waves. This is the #1 complaint.
2. **Laptop and phone:** a responsive web app, nothing to install, so she can run an event from a laptop.
3. **Codes that just work:** case-insensitive, no ambiguous characters, one box that knows join from spectator.
4. **Trustworthy scores:** self-entry (unlike Pickleball Brackets), auto-lock after a week, and an admin audit log for disputes (her reversed-score story).
5. **Transparent standings:** wins, then total points, then point differential, all visible, matching how she actually breaks ties.
6. **Free for her club** (Swish just went paid). Commercial angle the professor raised: a subscription product for other directors.

## Questions to verify later
- Does Swish's paid tier remove the game-count cap? (If so, our angle is cost plus court control.)
- Do pickleball.com's newer tools allow player score entry now?
- How do players actually find the app at the courts (QR code on the court gate)? This could be a cheap stretch feature: a printable QR for each division's join code.
