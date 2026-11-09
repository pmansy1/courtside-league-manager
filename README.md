# Courtside

A league manager for an adult recreational basketball league: the league coordinator schedules seasons, teams, games, courts and referees, and records every player's stats and every play of every game.

## About this repository

A course project for CPSC-372 Database Fundamentals, Trinity College, Fall 2026, by Patrick Manswell.

**Status (November 8):** the ER diagram, glossary, tables and BCNF work are done ([docs/design.md](docs/design.md)). The SQLite schema, sample data and queries are in [db/](db/) and run cleanly. The technology stack and second store are decided (below). Next up is the index with EXPLAIN and starting the Spring Boot application.

## The problem

Adult rec leagues are usually run from a spreadsheet and a group chat. The coordinator has to answer questions that a spreadsheet handles badly: Which court is free on Thursday at 8? Has this referee already been booked that night? Who leads the Competitive division in scoring? Which teams have not played each other yet? Courtside keeps that data in one relational database and gives the coordinator a web interface to manage it.

### Who uses it

- **League coordinator:** creates seasons and divisions, registers teams and players, books venues and courts, schedules games and assigns referees.
- **Scorekeeper:** enters final scores, each player's stat line, and the play-by-play log during or after a game.

Following the course guidelines, there are no logins; an "acting as" choice in the interface switches between these roles.

### Main capabilities (planned)

- Full create, read, update and delete for seasons, teams, players and games, with validation messages instead of database errors
- Rosters and schedules: choose a team, court and referee from a list rather than typing an ID
- Box scores: add and remove a player's stat line for a game (the many-to-many link between players and games)
- Reports such as division standings, scoring leaders and referee workload
- A play-by-play log for every game stored in MongoDB (see below)

## Technology

Java 25 (LTS) · Spring Boot 4 with Thymeleaf templates · SQLite 3 (through the sqlite-jdbc driver) · MongoDB 8 Community Edition (through the MongoDB Java driver)

Exact library versions will be pinned in `pom.xml` when the application skeleton is created (Nov 15 milestone). The reasons for each choice are in the [technical guide](docs/technical.md).

**Why SQLite and not PostgreSQL:** the whole relational database is one file, and the JDBC driver is a normal Maven dependency. On the grading machine (only Git, Python and Java installed) that means no database server to install for the relational side. MongoDB already needs one install step, and I didn't want to add a second.

## Architecture

```mermaid
flowchart LR
    user["Coordinator / scorekeeper<br/>(web browser)"]

    subgraph app["Spring Boot application (Java)"]
        ui["Web layer<br/>controllers + Thymeleaf pages"]
        svc["Service layer<br/>validation, transactions,<br/>keeps both stores in sync"]
        repo["Data access<br/>JDBC repositories<br/>(parameterized SQL only)"]
        mrepo["Play-by-play repository<br/>(MongoDB driver)"]
    end

    sqlite[("SQLite<br/>courtside.db<br/>system of record")]
    mongo[("MongoDB<br/>plays collection<br/>keyed by game_id")]

    user -- "HTTP" --> ui
    ui --> svc
    svc --> repo
    svc --> mrepo
    repo -- "JDBC" --> sqlite
    mrepo --> mongo
```

The relational database holds everything in the ER diagram and is the system of record. MongoDB only holds the play-by-play events for each game. Every event document stores the relational `game_id` (and `player_id` where there is one), and the service layer deletes a game's events when the game is deleted.

## Second store: MongoDB for the play-by-play log

**Decided: MongoDB (document store).**

Each game has a play-by-play log: an append-only list of events whose shape depends on the kind of event. A shot has a shooter, a distance, a point value, whether it went in, and who assisted. A foul has the fouling player, the fouled player and the foul type. A substitution has a player coming in and a player going out. A timeout has only a team.

- **Why not a relational table:** I would need either one wide `play` table where most columns are NULL in most rows (a timeout row would leave the shooter, distance, foul type and other columns empty), or one table per event type that I'd have to UNION back together in order to replay a game. Adding a new event type, like a jump ball, would mean an ALTER TABLE.
- **Why a document store:** each event is a document with exactly the fields it needs. A game's whole log comes back in order with one query on `game_id` sorted by sequence number, and a new event type is just a new document shape.
- **Why not a vector store:** a vector store is for searching free text by meaning. Play-by-play events are structured data with no free text to search, so embeddings wouldn't add anything.

Each event document stores the relational `game_id` and `player_id` keys, and deleting a game removes its log. More detail is in the [technical guide](docs/technical.md#second-store).

## Quick start (database only, for now)

The application isn't built yet. To create and query the relational database you only need the `sqlite3` command-line tool (`sudo apt install sqlite3` on Ubuntu).

1. Clone the repository and change into it.
2. Create the tables: `sqlite3 courtside.db < db/schema.sql`
3. Load the sample data: `sqlite3 courtside.db < db/seed.sql`
4. Run the queries: `sqlite3 -header -column courtside.db < db/queries.sql`

Running `schema.sql` again drops and recreates every table, so steps 2 and 3 also reset the database. `courtside.db` is in `.gitignore` since it can always be regenerated.

## Documentation

- [Domain design](docs/design.md): ER diagram, glossary, tables, functional dependencies, BCNF and decompositions
- [Technical guide](docs/technical.md): architecture, technology choices, second store, queries
- [AI usage](docs/ai-usage.md)

## Repository layout

```
├── README.md
├── LICENSE
├── design/er.puml          ER diagram source (PlantUML)
├── db/
│   ├── schema.sql          tables, constraints and the roster trigger
│   ├── seed.sql            sample data for two seasons
│   └── queries.sql         ten commented queries
├── docs/
│   ├── design.md
│   ├── technical.md
│   ├── ai-usage.md
│   └── images/             rendered diagrams (screenshots later)
└── ai-logs/                saved AI conversations
```

## AI usage

See [docs/ai-usage.md](docs/ai-usage.md).

## License

MIT. See [LICENSE](LICENSE).
