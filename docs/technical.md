# Technical guide

Drafted with Claude Code (Claude Opus 5.5) from my decisions; see [ai-usage.md](ai-usage.md). This is a work in progress. Sections on the index, the transaction and the application code will be filled in as those milestones are done.

## Architecture

The architecture diagram is in the [README](../README.md#architecture). The application is split into layers so database code never sits in the interface code:

- **Web layer:** Spring MVC controllers and Thymeleaf HTML templates. It only talks to the service layer.
- **Service layer:** validation (so users see a clear message instead of a database error), transactions, and keeping MongoDB in sync with SQLite.
- **Data access:** one repository class per core table, using JDBC with `?` placeholders only (no string-built SQL), plus one repository for the MongoDB play-by-play collection.

## Technology choices

| Part | Choice | Why |
|---|---|---|
| Language | Java 25 (LTS) | The grading machine has the latest Java LTS installed, and I'm more comfortable in Java than Python for a project this size. |
| Interface | Spring Boot 4 + Thymeleaf | Server-rendered HTML forms are enough for CRUD screens and don't need a separate JavaScript front end. Spring Boot also handles the web server and dependency setup. |
| Build | Maven (through the Maven wrapper `mvnw`) | The wrapper downloads Maven itself, so the grader doesn't have to install it. |
| Relational database | SQLite 3 via `org.xerial:sqlite-jdbc` | No server to install; the database is a single file that `schema.sql` and `seed.sql` can rebuild. It supports CHECK constraints, foreign keys (with `PRAGMA foreign_keys = ON`), triggers and `EXPLAIN QUERY PLAN`, which is everything the project needs. |
| Second store | MongoDB 8 Community Edition + MongoDB Java driver | See below. Community Edition is free and runs locally, with no account needed. |

**Things I have to watch with SQLite:** foreign keys are off by default, so every connection the application opens must run `PRAGMA foreign_keys = ON` (I'll set it in the JDBC connection settings). Dates are stored as ISO text (`YYYY-MM-DD` and `YYYY-MM-DD HH:MM`), which sorts and compares correctly as strings.

## Second store

### What goes in it

One MongoDB collection, `plays`. Each document is one event in one game:

```json
{ "game_id": 20, "seq": 41, "clock": "12:08", "half": 2, "type": "shot",
  "team_id": 6, "player_id": 12, "points": 3, "made": true,
  "distance_ft": 23, "assist_player_id": 8 }

{ "game_id": 20, "seq": 42, "clock": "11:51", "half": 2, "type": "foul",
  "team_id": 7, "player_id": 43, "fouled_player_id": 17, "foul_type": "shooting" }

{ "game_id": 20, "seq": 43, "clock": "11:51", "half": 2, "type": "timeout",
  "team_id": 7 }
```

### Why a document store, and why MongoDB

The full justification against a relational table and against a vector store is in the [README](../README.md#second-store-mongodb-for-the-play-by-play-log). In short, the events have different shapes depending on their type, they are only ever added (never edited in place), and they are always read back as one game's log in order. That fits a document collection with an index on `(game_id, seq)`. MongoDB is the document store we cover in Week 12, it has a free Community Edition for Ubuntu, and its Java driver works with Spring Boot.

### How the two stores are linked and kept in sync

- **Link:** every event has the relational `game_id`, and `player_id` / `team_id` where it applies. These are the same integer keys as in SQLite.
- **The data only lives in MongoDB** (it's not a copy of relational data), so per the project rules the interface creates, reads and deletes it, and deleting the related relational record removes it:
  - Deleting a game in the interface deletes its stat lines in SQLite (ON DELETE CASCADE) and then runs `deleteMany({game_id: ...})` on `plays`.
  - Players with stat lines can't be deleted (ON DELETE RESTRICT on `stat_line.player_id`). Because every player who appears in plays also has a stat line for that game, this also protects the events that reference them.
- To be finished in Weeks 12 and 13 (Dec 6 milestone).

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

Planned reports in the interface: standings (Q3), scoring leaders (Q7), referee workload (Q4) and free courts (Q6).

## Index and EXPLAIN

To do for the Nov 15 milestone.

## Transaction

Planned: **finalizing a game.** In one transaction the scorekeeper's form sets the game's status and scores in `game` and inserts every player's row in `stat_line`. If any stat line fails a check (like 6 fouls), the whole thing rolls back so a game is never "final" with half a box score. To do with the application.

## Known limitations

- The rule that a stat line's player must be on the home or away team's roster isn't enforced by the database yet. The application will check it, and it could also become a trigger.
- A team can be booked in two games at the same time. Unlike courts and referees, there's no constraint for this, because a team appears in either the home or the away column. A trigger like the roster one would fix it.
- The ER diagram image (`docs/images/er.png`) has to be re-rendered by hand from `design/er.puml` after every change.
