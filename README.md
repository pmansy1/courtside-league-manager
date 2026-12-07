# Courtside

A league manager for an adult recreational basketball league: the league coordinator schedules seasons, teams, games, courts and referees, and records every player's stats and every play of every game.

## About this repository

A course project for CPSC-372 Database Fundamentals, Trinity College, Fall 2026, by Patrick Manswell.

**Status (December 6):** the ER diagram, glossary, tables and BCNF work are done ([docs/design.md](docs/design.md)), and the SQLite schema, sample data and queries are in [db/](db/). The Flask application has full CRUD for seasons (with their divisions), teams (with roster links), players and games, the MongoDB play-by-play log for each game, and four reports (standings, scoring leaders, referee workload, free courts) with filters. The index on `game.status` and its query plans before and after are in [db/explain.md](db/explain.md). Still to come: box scores (stat lines) and the user guide.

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
- Reports with filters: division standings, scoring leaders, referee workload and free courts
- A play-by-play log for every game stored in MongoDB (see below)

## Technology

Python 3.12+ · Flask 3.1 with Jinja templates · SQLite 3 (Python's built-in `sqlite3` module) · MongoDB Community Edition 8 or newer, developed on 9.0 (through PyMongo 4.20)

Library versions are pinned in [requirements.txt](requirements.txt). The reasons for each choice are in the [technical guide](docs/technical.md).

**Why SQLite and not PostgreSQL:** the whole relational database is one file, and Python ships with SQLite support. On the grading machine (only Git, Python and Java installed) that means no database server to install for the relational side. MongoDB already needs one install step, and I didn't want to add a second.

## Architecture

```mermaid
flowchart LR
    user["Coordinator / scorekeeper<br/>(web browser)"]

    subgraph app["Flask application (Python)"]
        ui["Web layer<br/>blueprints + Jinja pages"]
        svc["Service layer<br/>validation, transactions,<br/>keeps both stores in sync"]
        repo["Data access<br/>SQL repositories<br/>(parameterized SQL only)"]
        mrepo["Play-by-play repository<br/>(PyMongo)"]
    end

    sqlite[("SQLite<br/>courtside.db<br/>system of record")]
    mongo[("MongoDB<br/>plays collection<br/>keyed by game_id")]

    user -- "HTTP" --> ui
    ui --> svc
    svc --> repo
    svc --> mrepo
    repo -- "sqlite3" --> sqlite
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

## Quick start

Written for Ubuntu Linux with Git and Python 3 installed (developed on macOS).

1. Clone the repository and change into it.
2. Create a virtual environment and install the requirements:
   ```
   sudo apt install python3-venv
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   ```
3. Install and start MongoDB Community Edition (8 or newer) by following MongoDB's Ubuntu guide (<https://www.mongodb.com/docs/manual/tutorial/install-mongodb-on-ubuntu/>), then `sudo systemctl start mongod`. The app expects it at `mongodb://localhost:27017`; set `COURTSIDE_MONGO_URI` to use another address. Nothing needs to be created in MongoDB: the `plays` collection and its index are made on first use.
4. Create and seed the SQLite database: `.venv/bin/flask --app app init-db` (running it again resets the database).
5. Run the application: `.venv/bin/flask --app app run`, then open <http://localhost:5000>.

Run the tests with `.venv/bin/python -m pytest`. They use a temporary database and an in-memory stand-in for MongoDB, so they don't need the server.

To run the SQL files by hand instead, use the `sqlite3` tool (`sudo apt install sqlite3`): `sqlite3 courtside.db < db/schema.sql`, then `db/seed.sql`, then `sqlite3 -header -column courtside.db < db/queries.sql`. Database files are in `.gitignore` since they can always be regenerated.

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
│   ├── schema.sql          tables, constraints, the roster trigger and the index
│   ├── seed.sql            sample data for two seasons
│   ├── queries.sql         ten commented queries
│   └── explain.md          index query plans, before and after
├── requirements.txt        pinned Python libraries
├── app/
│   ├── __init__.py         application factory (wires both stores and the pages)
│   ├── db.py, mongo.py     connections; db.py also has the init-db command
│   ├── validation.py       form checks that produce friendly messages
│   ├── repositories/       SQL and MongoDB access only
│   ├── services/           rules: validation, transactions, delete policy, sync
│   ├── blueprints/         page routes
│   ├── templates/          Jinja HTML
│   └── static/style.css
├── tests/                  pytest tests for the services and pages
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
