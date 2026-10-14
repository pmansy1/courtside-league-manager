# Courtside

A league manager for an adult recreational basketball league: the league coordinator schedules seasons, teams, games, courts and referees, and records every player's stats and every play of every game.

## About this repository

A course project for CPSC-372 Database Fundamentals, Trinity College, Fall 2026, by Patrick Manswell.

**Status:** proposal (October 18). The draft ER diagram is in place; the schema and application are not yet built.

## Proposal

### The problem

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

### Second store: MongoDB for the play-by-play log

The relational database is the system of record for the league. Each game also has a play-by-play log: an append-only list of events whose shape depends on the kind of event. A shot has a shooter, a distance, a point value, whether it went in, and who assisted. A foul has the fouling player, the fouled player and the foul type. A substitution has a player coming in and a player going out. A timeout has only a team.

In a relational table, that variety means either one wide table with many columns that are null for most rows, or one table per event type joined back together to replay a game. A document store holds each event as a document with exactly the fields it needs, and reads a game's whole log back in order with a single query on `game_id`. A vector store would not help, because there is no free text to search by meaning. Each event document stores the relational `game_id` and `player_id` keys, and deleting a game removes its log.

This choice will be confirmed with the technology stack on November 8.

### Draft ER diagram

![Draft ER diagram](docs/images/er.png)

Source: [design/er.puml](design/er.puml) (PlantUML, crow's foot notation, with zyBook attribute marks R, U and P).

How the draft meets the design requirements:

| Requirement | Where |
|---|---|
| At least 8 entity types | Person, Player, Referee, Season, Division, Team, Venue, Court, Game (9) |
| Weak entity | Court, identified by its Venue and court number |
| Subtype | Player and Referee are subtypes of Person |
| Composite attribute | Person.name (first, last); Venue.address (street, city, state, zip) |
| Plural attribute | Person.phone; Player.position |
| Many-many with its own attribute | Player records a stat line in Game (points, rebounds, assists, fouls) |
| One-many relationships | Season to Division, Division to Team, Team to Player, Venue to Court, Court to Game, Team to Game (home and away), Referee to Game |

### Planned technology

Java (latest LTS) · Spring Boot web interface · relational database (SQLite or PostgreSQL, to be chosen by November 8) · MongoDB

## AI usage

See [docs/ai-usage.md](docs/ai-usage.md).

## License

MIT. See [LICENSE](LICENSE).
