<!-- Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md. -->
# Technical guide

Drafted with Claude Code (Claude Opus 5.5) from my decisions; see [ai-usage.md](ai-usage.md). This is a work in progress: the box scores will be added before the final submission.

## Architecture

The architecture diagram is in the [README](../README.md#architecture). The application is split into layers so database code never sits in the interface code:

- **Web layer** (`app/blueprints/`, `app/templates/`): Flask routes and Jinja HTML templates. Routes only call the service layer and choose which page or message to show.
- **Service layer** (`app/services/`): validation (so users see a clear message instead of a database error), transactions, the delete rules, and keeping MongoDB in sync with SQLite. `services/integrity.py` turns the constraint errors only the database can catch (a duplicate team name in a division, a taken jersey number, the roster trigger) into the same kind of field message.
- **Data access** (`app/repositories/`): one module per area with SQL using `?` placeholders only (no string-built SQL), plus `plays.py` for the MongoDB collection.

## Technology choices

| Part | Choice | Why |
|---|---|---|
| Language | Python 3.12+ | The grading machine already has the latest Python 3, and Python's standard library includes SQLite, so the relational side needs nothing extra installed. I first planned Java and Spring Boot, but switched in December: Flask needed far less setup to get working CRUD screens. |
| Interface | Flask 3.1 + Jinja templates | Server-rendered HTML forms are enough for CRUD screens and don't need a separate JavaScript front end. One small script on the game page shows only the fields for the chosen event type. |
| Relational database | SQLite 3 (Python `sqlite3`) | No server to install; the database is a single file that `flask --app app init-db` rebuilds from `schema.sql` and `seed.sql`. It supports CHECK constraints, foreign keys, triggers and `EXPLAIN QUERY PLAN`, which is everything the project needs. |
| Second store | MongoDB Community Edition 8+ (developed on 9.0) + PyMongo 4.20 | See below. Community Edition is free and runs locally, with no account needed. |
| Tests | pytest + mongomock | Each test gets a fresh seeded SQLite file and an in-memory MongoDB stand-in, so tests don't touch the real data or need a server. |

**Things I have to watch with SQLite:** foreign keys are off by default, so `app/db.py` runs `PRAGMA foreign_keys = ON` on every connection it opens. Dates are stored as ISO text (`YYYY-MM-DD` and `YYYY-MM-DD HH:MM`), which sorts and compares correctly as strings.

## Delete rules

| Record | What happens | Why |
|---|---|---|
| Team with games | **Blocked** with a message saying how many games it has | Game results are league history. |
| Team without games | **Cascades** to its roster rows (`ON DELETE CASCADE` on `roster.team_id`) | A roster means nothing without its team. |
| Player on a roster or with stat lines | **Blocked** with a message | Stat lines are history; the coordinator removes them from a roster first. |
| Player who is also a referee | The `player` row is deleted, the `person` and `referee` rows stay | The person still works games. |
| Season with divisions | **Blocked** with a message saying how many divisions it has (`ON DELETE RESTRICT` on `division.season_id`) | The coordinator removes the divisions first, so a season is never deleted out from under its teams. |
| Division with teams | **Blocked** with a message (`ON DELETE RESTRICT` on `team.division_id`) | The teams and their games are league history. |
| Game | **Cascades** to its stat lines in SQLite, then deletes its play-by-play log in MongoDB | See the second store below. |

**Editing a game.** Its teams can't be changed once it has stat lines (SQLite) or play-by-play events (MongoDB), because both name players from the two rosters. The check reads MongoDB before saving, so the two stores can't disagree about who played. The schedule form also refuses a time when either team already has another game, a rule the schema can't express (see known limitations).

## Second store

### What goes in it

One MongoDB collection, `plays`. Each document is one event in one game, with only the fields that kind of event has (`recorded_at`, when it was entered, is left out here):

```json
{ "game_id": 20, "seq": 41, "half": 2, "clock": "12:08", "type": "shot",
  "team_id": 6, "player_id": 12, "points": 3, "made": true, "distance_ft": 23 }

{ "game_id": 20, "seq": 42, "half": 2, "clock": "11:51", "type": "foul",
  "team_id": 7, "player_id": 43, "foul_type": "shooting" }

{ "game_id": 20, "seq": 43, "half": 2, "clock": "11:51", "type": "substitution",
  "team_id": 7, "player_in": 44, "player_out": 43 }

{ "game_id": 20, "seq": 44, "half": 2, "clock": "11:51", "type": "timeout",
  "team_id": 7 }
```

`seq` numbers the events in a game (1, 2, 3 …). A unique index on `(game_id, seq)` keeps them in order and stops two events sharing a number; the app creates it on first use.

### Why a document store, and why MongoDB

The full justification against a relational table and against a vector store is in the [README](../README.md#second-store-mongodb-for-the-play-by-play-log). In short, the events have different shapes depending on their type, they are only ever added (never edited in place), and they are always read back as one game's log in order. That fits a document collection with an index on `(game_id, seq)`. MongoDB is the document store we cover in Week 12, it has a free Community Edition for Ubuntu, and PyMongo is its official Python driver.

### How the two stores are linked and kept in sync

- **Link:** every event has the relational `game_id`, and `player_id` / `team_id` where it applies. These are the same integer keys as in SQLite. Before an event is saved, `services/plays.py` looks the game up in SQLite and checks that every player is on the home or away roster, so MongoDB never holds a key that SQLite doesn't have.
- **The data only lives in MongoDB** (it's not a copy of relational data), so per the project rules the interface creates, reads and deletes it, and deleting the related relational record removes it:
  - On a game's page the scorekeeper adds events (the form shows only the fields for the chosen event type), sees the log in order, and removes events.
  - Deleting a game (`services/games.py`) deletes it in SQLite, which removes its stat lines by `ON DELETE CASCADE`, and then runs `delete_many({"game_id": ...})` on `plays`. If MongoDB can't be reached, the delete is refused before anything changes, so a game's log is never left behind.
  - Players with stat lines can't be deleted (`ON DELETE RESTRICT` on `stat_line.player_id`, checked first by the service). Players who appear in plays are on a roster for that game, and rostered players can't be deleted either, which protects the events that reference them.
- If MongoDB is down, the rest of the app keeps working and the game page says the log is unavailable instead of crashing.

## Queries

All queries are in [db/queries.sql](../db/queries.sql), each with a comment saying what it answers.

| Query | What it answers | Requirement it covers |
|---|---|---|
| Q1 | Box score for one game | Join of 5 tables |
| Q2 | Upcoming Fall games with location and referee | Join of 8 tables (incl. LEFT JOIN) |
| Q3 | Division standings | Join of 4 tables, UNION ALL |
| Q4 | Referees with more than two games and their total pay | GROUP BY + HAVING |
| Q5 | High scorer in each game | Correlated subquery |
| Q6 | Courts free on Thursday at 8 PM | NOT EXISTS subquery |
| Q7 | Players scoring above the league average | GROUP BY + HAVING, subquery against a computed value |
| Q8 | Spring players who didn't come back for Fall | EXCEPT, IN subquery |
| Q9 | People who are both players and referees | INTERSECT |
| Q10 | Registered players not on a Fall team | NOT IN subquery |

### Reports in the interface

Four queries are pages under **Reports** in the menu. The SQL lives in `app/repositories/reports.py`. Where `queries.sql` has a typed-in value, the report uses a named parameter instead, so the user can choose it in a filter. A bad filter value shows a message next to the filter rather than an error page.

| Report | Query | Filters (default) | Differences from `queries.sql` |
|---|---|---|---|
| Division standings | Q3 | season (the latest) | `se.name = 'Fall 2026'` becomes `se.season_id = :season_id` |
| Scoring leaders | Q7 | season (the latest), minimum games (2) | Q7 only bounds the games from below (`>= start_date`), which works for Fall because it is the latest season. For any season, the report picks that season's games between its start and end dates in a `WITH` clause, and uses the same set for the average. |
| Referee workload | Q4 | season (all), minimum games (3) | `LIKE '2026-%'` becomes a season filter (through the home team's division), and `> 2` becomes `>= :min_games` |
| Free courts | Q6 | date and time (the earliest scheduled game) | `'2026-11-12 20:00'` becomes `:scheduled_at` |

With the defaults, each report returns the same rows as its query in `queries.sql`. `tests/test_reports.py` checks this against the seed data.

## Index and EXPLAIN

`db/schema.sql` creates one index of its own, `idx_game_status ON game (status)`. The standings (Q3) and referee workload (Q4) reports count only final games, and the upcoming-games query (Q2) wants only scheduled ones. Without the index, SQLite reads the whole `game` table for each of them (`SCAN game`). With it, the plan becomes `SEARCH game USING INDEX idx_game_status (status=?)`: twice in Q3, once for each side of the `UNION ALL`. The full before and after plans, and the limits of an index on a column with three values, are in [db/explain.md](../db/explain.md). `tests/test_index.py` checks that the reports, as the application runs them, use the index.

## Transaction

**Saving a player.** A player is spread over four tables: `person`, `player`, `person_phone` (one row per number) and `player_position` (one row per position). `services/players.py` writes all four inside `transaction()` from `app/db.py`, which issues `BEGIN`, then `COMMIT` if every step worked or `ROLLBACK` if any failed. For example, if the same phone number is entered twice, the `person_phone` insert breaks its primary key after the `person` row was already written; the rollback removes that `person` row too, and the form shows "A phone number is listed twice." The test `test_failed_create_rolls_back_every_table` checks this. Editing a player and deleting a player who is also a referee use the same helper.

## Known limitations

- Not built yet: adding and removing stat lines (box scores), and the "acting as" role switch. Venues, courts and referees can be chosen from lists but have no screens of their own.
- The rule that a stat line's player must be on the home or away team's roster isn't enforced by the database yet. The application will check it, and it could also become a trigger.
- The database doesn't stop a team from being booked into two games at the same time, because a team can appear in either the home or the away column. The schedule form checks for it (`services/game_form.py`), but a row inserted another way could break the rule. A trigger like the roster one would close that gap.
- The ER diagram image (`docs/images/er.png`) has to be re-rendered by hand from `design/er.puml` after every change.
