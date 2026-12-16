<!-- Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md. -->
# Setup

These steps take a machine with only Git and Python 3 installed to a running copy of Courtside, with both stores created and filled with sample data. They are written for Ubuntu Linux 24.04 on x86-64. Courtside was developed on macOS, where the same commands work after installing MongoDB with Homebrew (`brew install mongodb-community`).

You will install two things: the Python libraries (into a virtual environment inside the project) and the MongoDB server. SQLite needs nothing extra, because Python includes it.

## 1. Get the code

```bash
git clone https://github.com/pmansy1/courtside-league-manager.git
cd courtside-league-manager
```

Every command below runs from this folder.

## 2. Install the Python libraries

Ubuntu leaves out Python's virtual-environment module, so install it first, then create the environment and install the pinned libraries from `requirements.txt` (Flask, PyMongo, and pytest and mongomock for the tests):

```bash
sudo apt update
sudo apt install -y python3-venv
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## 3. Install and start MongoDB

MongoDB Community Edition 8 or newer works. These commands follow MongoDB's guide for Ubuntu 24.04 (<https://www.mongodb.com/docs/manual/tutorial/install-mongodb-on-ubuntu/>); if a newer version has come out, that page has the current repository line.

```bash
sudo apt install -y gnupg curl
curl -fsSL https://www.mongodb.org/static/pgp/server-8.0.asc | \
  sudo gpg -o /usr/share/keyrings/mongodb-server-8.0.gpg --dearmor
echo "deb [ arch=amd64,arm64 signed-by=/usr/share/keyrings/mongodb-server-8.0.gpg ] https://repo.mongodb.org/apt/ubuntu noble/mongodb-org/8.0 multiverse" | \
  sudo tee /etc/apt/sources.list.d/mongodb-org-8.0.list
sudo apt update
sudo apt install -y mongodb-org
sudo systemctl start mongod
```

Check that it is running:

```bash
mongosh --quiet --eval 'db.runCommand({ ping: 1 })'
```

It should print `{ ok: 1 }`.

Nothing has to be created in MongoDB by hand. The app uses a database named `courtside`, and it creates the `plays` collection and its index the first time a play is saved.

## 4. Create and fill the SQLite database

```bash
.venv/bin/flask --app app init-db
```

This runs `db/schema.sql` and `db/seed.sql` and prints the path of the new database file, `instance/courtside.db`. The sample data has two seasons, 12 teams, 53 players, 3 venues with 7 courts, 5 referees and 31 games.

Running the command again deletes the database and builds it fresh. To start with empty tables instead, add `--no-seed`.

The MongoDB side starts empty: the play-by-play log fills up as you record plays (see the [user guide](user-guide.md#play-by-play-mongodb)). To clear it, run:

```bash
mongosh --quiet courtside --eval 'db.plays.deleteMany({})'
```

## 5. Run the application

```bash
.venv/bin/flask --app app run
```

Open <http://localhost:5000> in a browser. Stop the app with Ctrl-C. The [user guide](user-guide.md) walks through every screen.

## Settings

The app reads optional environment variables that start with `COURTSIDE_`. You only need them to change the defaults.

| Variable | Default | What it sets |
|---|---|---|
| `COURTSIDE_MONGO_URI` | `mongodb://localhost:27017` | Where MongoDB is running |
| `COURTSIDE_MONGO_DB` | `courtside` | The MongoDB database name |
| `COURTSIDE_DATABASE` | `instance/courtside.db` | The SQLite database file |

For example, to keep a second copy apart from your main data:

```bash
COURTSIDE_DATABASE=/tmp/copy.db COURTSIDE_MONGO_DB=courtside_copy .venv/bin/flask --app app init-db
COURTSIDE_DATABASE=/tmp/copy.db COURTSIDE_MONGO_DB=courtside_copy .venv/bin/flask --app app run --port 5001
```

## Running the tests

```bash
.venv/bin/python -m pytest
```

The tests build a temporary SQLite database and use mongomock, an in-memory stand-in for MongoDB, so they run without the MongoDB server.

## Running the SQL files by hand

To run the schema, seed data and the ten queries without the app, install the `sqlite3` command-line tool:

```bash
sudo apt install -y sqlite3
sqlite3 courtside.db < db/schema.sql
sqlite3 courtside.db < db/seed.sql
sqlite3 -header -column courtside.db < db/queries.sql
```

The index's query plans, before and after, are in [db/explain.md](../db/explain.md).

## If something goes wrong

| What you see | What to do |
|---|---|
| `flask: command not found` or `No module named flask` | Run the commands with the `.venv/bin/` prefix, as written above, from the project folder. |
| `ensurepip is not available` when creating `.venv` | Install `python3-venv` (step 2), delete the half-made `.venv` folder, and create it again. |
| A game page says the play-by-play log is unavailable | MongoDB isn't running. Start it with `sudo systemctl start mongod`. Everything else in the app keeps working without it. |
| `Address already in use` | Another program is on port 5000. Add `--port 5001` to the run command and open <http://localhost:5001>. |
| The data looks wrong after experimenting | Run `.venv/bin/flask --app app init-db` again to reset SQLite, and clear MongoDB with the command in step 4. |
