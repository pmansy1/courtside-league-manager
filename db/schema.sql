-- Written with Claude Code (Claude Opus 5.5) from my ER diagram and table design; reviewed and tested by Patrick Manswell.
--
-- Courtside schema (SQLite 3).
-- Run with:  sqlite3 courtside.db < db/schema.sql
--
-- Tables are created in dependency order (a table is created after every table it
-- references) and dropped in the reverse order, so this file can be re-run to reset
-- the database. The table design and the BCNF reasoning are in docs/design.md.

-- SQLite does not check foreign keys unless this is turned on for the connection.
PRAGMA foreign_keys = ON;

DROP TRIGGER IF EXISTS roster_one_team_per_season;
DROP INDEX IF EXISTS idx_game_status;
DROP TABLE IF EXISTS stat_line;
DROP TABLE IF EXISTS game;
DROP TABLE IF EXISTS court;
DROP TABLE IF EXISTS venue;
DROP TABLE IF EXISTS roster;
DROP TABLE IF EXISTS team;
DROP TABLE IF EXISTS division;
DROP TABLE IF EXISTS season;
DROP TABLE IF EXISTS referee;
DROP TABLE IF EXISTS player_position;
DROP TABLE IF EXISTS player;
DROP TABLE IF EXISTS person_phone;
DROP TABLE IF EXISTS person;

-- ============================================================
-- People
-- ============================================================

-- Everyone the league keeps track of. The composite attribute "name" is stored as
-- its two parts. Email is unique because the coordinator uses it to contact people.
CREATE TABLE person (
    person_id      INTEGER PRIMARY KEY,
    first_name     TEXT NOT NULL,
    last_name      TEXT NOT NULL,
    email          TEXT NOT NULL UNIQUE,
    date_of_birth  TEXT NOT NULL,               -- ISO date, YYYY-MM-DD
    CHECK (email LIKE '%_@_%._%'),
    CHECK (date_of_birth = date(date_of_birth))  -- must be a real date in ISO format
);

-- Plural attribute Person.phone. A person can have several numbers, and two people
-- in the same household can share one, so the whole row is the key.
CREATE TABLE person_phone (
    person_id  INTEGER NOT NULL REFERENCES person (person_id) ON DELETE CASCADE,
    phone      TEXT NOT NULL,
    PRIMARY KEY (person_id, phone)
);

-- Subtype of person. Its key is also a foreign key to the supertype.
CREATE TABLE player (
    person_id     INTEGER PRIMARY KEY REFERENCES person (person_id) ON DELETE CASCADE,
    skill_rating  INTEGER CHECK (skill_rating BETWEEN 1 AND 10),  -- coordinator's 1-10 rating
    height_in     INTEGER CHECK (height_in BETWEEN 48 AND 96)     -- height in inches
);

-- Plural attribute Player.position (a player can be listed at more than one spot).
CREATE TABLE player_position (
    person_id  INTEGER NOT NULL REFERENCES player (person_id) ON DELETE CASCADE,
    position   TEXT NOT NULL CHECK (position IN ('PG', 'SG', 'SF', 'PF', 'C')),
    PRIMARY KEY (person_id, position)
);

-- Second subtype of person. The subtypes overlap: a person can be both a player and
-- a referee. The fee is agreed with each referee, so it is not set by the level.
CREATE TABLE referee (
    person_id            INTEGER PRIMARY KEY REFERENCES person (person_id) ON DELETE CASCADE,
    certification_level  TEXT NOT NULL CHECK (certification_level IN ('Level 1', 'Level 2', 'Level 3')),
    fee_per_game         NUMERIC NOT NULL CHECK (fee_per_game >= 0)
);

-- ============================================================
-- League structure
-- ============================================================

CREATE TABLE season (
    season_id   INTEGER PRIMARY KEY,
    name        TEXT NOT NULL UNIQUE,           -- e.g. 'Fall 2026'
    start_date  TEXT NOT NULL,
    end_date    TEXT NOT NULL,
    team_fee    NUMERIC NOT NULL CHECK (team_fee >= 0),
    CHECK (end_date > start_date)              -- ISO dates compare correctly as text
);

-- Each season is split into one or more divisions. Division names only have to be
-- unique inside their season ("Competitive" comes back every season).
CREATE TABLE division (
    division_id  INTEGER PRIMARY KEY,
    season_id    INTEGER NOT NULL REFERENCES season (season_id) ON DELETE RESTRICT,
    name         TEXT NOT NULL,
    skill_tier   TEXT NOT NULL CHECK (skill_tier IN ('A', 'B', 'C')),
    UNIQUE (season_id, name)
);

-- Teams are formed fresh each season, inside one division.
CREATE TABLE team (
    team_id       INTEGER PRIMARY KEY,
    division_id   INTEGER NOT NULL REFERENCES division (division_id) ON DELETE RESTRICT,
    name          TEXT NOT NULL,
    jersey_color  TEXT,
    UNIQUE (division_id, name)
);

-- Many-many between player and team, with its own attribute (jersey_number).
-- Two players on the same team can't wear the same number.
CREATE TABLE roster (
    team_id        INTEGER NOT NULL REFERENCES team (team_id) ON DELETE CASCADE,
    player_id      INTEGER NOT NULL REFERENCES player (person_id) ON DELETE RESTRICT,
    jersey_number  INTEGER NOT NULL CHECK (jersey_number BETWEEN 0 AND 99),
    PRIMARY KEY (team_id, player_id),
    UNIQUE (team_id, jersey_number)
);

-- Business rule: a player is on at most one team per season. The season isn't stored
-- in roster (that would break BCNF, see docs/design.md), so the rule is checked here
-- by looking the season up through team -> division.
CREATE TRIGGER roster_one_team_per_season
BEFORE INSERT ON roster
FOR EACH ROW
WHEN EXISTS (
    SELECT 1
    FROM roster r
    JOIN team t      ON t.team_id = r.team_id
    JOIN division d  ON d.division_id = t.division_id
    WHERE r.player_id = NEW.player_id
      AND d.season_id = (SELECT d2.season_id
                         FROM team t2
                         JOIN division d2 ON d2.division_id = t2.division_id
                         WHERE t2.team_id = NEW.team_id)
)
BEGIN
    SELECT RAISE(ABORT, 'player is already on a team this season');
END;

-- ============================================================
-- Places
-- ============================================================

-- The composite attribute "address" is stored as its four parts.
CREATE TABLE venue (
    venue_id  INTEGER PRIMARY KEY,
    name      TEXT NOT NULL UNIQUE,
    street    TEXT NOT NULL,
    city      TEXT NOT NULL,
    state     TEXT NOT NULL CHECK (length(state) = 2),
    zip       TEXT NOT NULL CHECK (length(zip) = 5)
);

-- Weak entity: a court is only identified by its venue plus its number.
CREATE TABLE court (
    venue_id      INTEGER NOT NULL REFERENCES venue (venue_id) ON DELETE CASCADE,
    court_number  INTEGER NOT NULL CHECK (court_number >= 1),
    surface       TEXT,
    PRIMARY KEY (venue_id, court_number)
);

-- ============================================================
-- Games
-- ============================================================

-- A game is played on one court between a home team and an away team, with at most
-- one referee. Scores stay empty until the game is final.
CREATE TABLE game (
    game_id       INTEGER PRIMARY KEY,
    home_team_id  INTEGER NOT NULL REFERENCES team (team_id) ON DELETE RESTRICT,
    away_team_id  INTEGER NOT NULL REFERENCES team (team_id) ON DELETE RESTRICT,
    venue_id      INTEGER NOT NULL,
    court_number  INTEGER NOT NULL,
    referee_id    INTEGER REFERENCES referee (person_id) ON DELETE SET NULL,
    scheduled_at  TEXT NOT NULL,                -- 'YYYY-MM-DD HH:MM'
    status        TEXT NOT NULL DEFAULT 'scheduled'
                  CHECK (status IN ('scheduled', 'final', 'cancelled')),
    home_score    INTEGER CHECK (home_score >= 0),
    away_score    INTEGER CHECK (away_score >= 0),
    FOREIGN KEY (venue_id, court_number) REFERENCES court (venue_id, court_number) ON DELETE RESTRICT,
    CHECK (home_team_id <> away_team_id),
    -- a final game has both scores, and basketball games can't end in a tie;
    -- any other game has no scores yet
    CHECK ((status = 'final' AND home_score IS NOT NULL AND away_score IS NOT NULL
                             AND home_score <> away_score)
        OR (status <> 'final' AND home_score IS NULL AND away_score IS NULL)),
    UNIQUE (venue_id, court_number, scheduled_at),  -- one game per court per time slot
    UNIQUE (referee_id, scheduled_at)               -- a referee can't work two games at once
);

-- Index for the reports that only look at final games (standings Q3, referee
-- workload Q4) and the upcoming-games query Q2. Without it SQLite reads every game
-- row to check its status; with it, it jumps straight to the matching rows. The
-- query plans before and after are in db/explain.md.
CREATE INDEX idx_game_status ON game (status);

-- Many-many between player and game, with its own attributes (the box score line).
-- Deleting a game deletes its stat lines; a player who has stats can't be deleted.
CREATE TABLE stat_line (
    game_id    INTEGER NOT NULL REFERENCES game (game_id) ON DELETE CASCADE,
    player_id  INTEGER NOT NULL REFERENCES player (person_id) ON DELETE RESTRICT,
    points     INTEGER NOT NULL DEFAULT 0 CHECK (points >= 0),
    rebounds   INTEGER NOT NULL DEFAULT 0 CHECK (rebounds >= 0),
    assists    INTEGER NOT NULL DEFAULT 0 CHECK (assists >= 0),
    fouls      INTEGER NOT NULL DEFAULT 0 CHECK (fouls BETWEEN 0 AND 5),  -- foul out on the 5th
    PRIMARY KEY (game_id, player_id)
);
