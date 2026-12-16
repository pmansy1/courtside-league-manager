<!-- Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md. -->
# Domain design

Drafted with Claude Code (Claude Opus 5.5) from my design decisions. I worked through the functional dependencies and checked every closure myself. See [ai-usage.md](ai-usage.md).

## The domain

Courtside runs an adult recreational basketball league. The league plays in **seasons** (Spring, Fall), and each season is split into **divisions** by skill level. Players sign up each season and get placed on a **team** in a division, so teams are re-formed every season even if some come back with the same name. Games are played at rented gyms (**venues**), and a venue can have more than one **court**. Each **game** has a home team, an away team, a court, a time slot and usually one **referee**. After a game, the scorekeeper enters each player's **stat line**. Players and referees are both **people** the league has to contact, and a few people do both.

## ER diagram

![ER diagram](images/er.png)

Source: [design/er.puml](../design/er.puml). Crow's foot notation; attribute marks R = required, U = unique, P = plural.

**What changed since the Oct 18 draft:** in the draft, a player could only be on one team (`Team |o--o{ Player`). That broke as soon as I thought about a second season, because teams are new every season and a player who comes back needs to be on a new team. Roster is now a many-many relationship between Player and Team with its own attribute, the jersey number. The rule "one team per season" is still there, but as a business rule I enforce separately (see [Decomposition 1](#decomposition-1-roster-without-season_id)).

## Glossary

### Entities

| Entity | Meaning |
|---|---|
| Person | Anyone the league keeps contact details for. |
| Player | A person registered to play (subtype of Person). |
| Referee | A person certified to officiate games (subtype of Person). Subtypes overlap: someone can be both. |
| Season | One run of the league with start and end dates and a team fee, e.g. "Fall 2026". |
| Division | A skill group inside one season, e.g. "Competitive". |
| Team | A group of players entered in one division for one season. |
| Venue | A building the league rents gym time at. |
| Court | One court inside a venue (weak entity, identified by its venue and court number). |
| Game | One scheduled matchup between two teams on a court at a time. |

### Relationships

| Relationship | Meaning and cardinality |
|---|---|
| Person *is a* Player | A person is zero or one player; a player is exactly one person. |
| Person *is a* Referee | A person is zero or one referee; a referee is exactly one person. |
| Season *is split into* Division | A season has one or more divisions; a division belongs to exactly one season. |
| Division *contains* Team | A division has zero or more teams; a team is in exactly one division. |
| Player *plays for* Team | A player is on zero or more teams over time (at most one per season); a team has zero or more players. Carries jersey_number. |
| Venue *contains* Court | A venue has one or more courts; a court is in exactly one venue. |
| Court *hosts* Game | A court hosts zero or more games; a game is on exactly one court. |
| Team *plays at home in* Game | A team is home in zero or more games; a game has exactly one home team. |
| Team *plays away in* Game | A team is away in zero or more games; a game has exactly one away team. |
| Referee *officiates* Game | A referee works zero or more games; a game has zero or one referee (zero until one is assigned). |
| Player *records stat line in* Game | A player has stats in zero or more games; a game has stats for zero or more players. Carries points, rebounds, assists and fouls. |

### Attributes

| Attribute | Meaning |
|---|---|
| Person.person_id | Number that identifies a person (R, U). |
| Person.name | Composite of first_name and last_name (R). |
| Person.email | Contact email; no two people share one (R, U). |
| Person.phone | Phone numbers; a person can have several, or none (P). |
| Person.date_of_birth | Used to check players are adults (R). |
| Player.position | Positions the player can play: PG, SG, SF, PF, C (P). |
| Player.skill_rating | Coordinator's 1 to 10 rating, used to balance teams. |
| Player.height_in | Height in inches, used to balance teams. |
| Referee.certification_level | Level 1, 2 or 3 (R). |
| Referee.fee_per_game | What this referee is paid for one game; agreed with each referee (R). |
| Season.season_id | Number that identifies a season (R, U). |
| Season.name | Name like "Fall 2026" (R, U). |
| Season.start_date / end_date | First and last game nights (R). |
| Season.team_fee | Entry fee each team pays for the season (R). |
| Division.division_id | Number that identifies a division (R, U). |
| Division.name | Name like "Competitive"; unique only inside its season (R). |
| Division.skill_tier | A, B or C (R). |
| Team.team_id | Number that identifies a team (R, U). |
| Team.name | Team name; unique only inside its division (R). |
| Team.jersey_color | Main jersey color, so two teams in a game don't clash. |
| Venue.venue_id | Number that identifies a venue (R, U). |
| Venue.name | Name of the building (R, U). |
| Venue.address | Composite of street, city, state, zip (R). |
| Court.court_number | Court number inside its venue; identifies the court together with the venue (R). |
| Court.surface | Hardwood, sport tile, etc. |
| Game.game_id | Number that identifies a game (R, U). |
| Game.scheduled_at | Date and start time (R). |
| Game.status | scheduled, final or cancelled (R). |
| Game.home_score / away_score | Final score, filled in when the game is final. |
| roster.jersey_number | The number a player wears for that team (attribute of the relationship). |
| stat_line.points / rebounds / assists / fouls | The player's stats for that game (attributes of the relationship). |

## From the diagram to tables

I applied the mapping rules from Week 4 in order: entities first, then relationships, then plural attributes. Composite attributes are stored as their parts. **Bold** = primary key, *italic* = foreign key.

| Table | Columns | Rule applied |
|---|---|---|
| person | **person_id**, first_name, last_name, email, date_of_birth | Strong entity. Composite name split into its parts. |
| player | ***person_id*** → person, skill_rating, height_in | Subtype: primary key is also a foreign key to the supertype. |
| referee | ***person_id*** → person, certification_level, fee_per_game | Subtype, same as player. |
| season | **season_id**, name, start_date, end_date, team_fee | Strong entity. |
| division | **division_id**, *season_id* → season, name, skill_tier | Strong entity; one-many from Season becomes a foreign key on the "many" side. |
| team | **team_id**, *division_id* → division, name, jersey_color | Strong entity; one-many from Division. |
| venue | **venue_id**, name, street, city, state, zip | Strong entity. Composite address split into its parts. |
| court | ***venue_id*** → venue, **court_number**, surface | Weak entity: primary key is the owner's key plus the partial key. |
| game | **game_id**, *home_team_id* → team, *away_team_id* → team, *(venue_id, court_number)* → court, *referee_id* → referee, scheduled_at, status, home_score, away_score | Strong entity; four one-many relationships become foreign keys. referee_id can be NULL because the minimum is zero. |
| roster | ***team_id*** → team, ***player_id*** → player, jersey_number | Many-many becomes its own table; key is both foreign keys; jersey_number goes with it. |
| stat_line | ***game_id*** → game, ***player_id*** → player, points, rebounds, assists, fouls | Many-many with its own attributes. |
| person_phone | ***person_id*** → person, **phone** | Plural attribute becomes its own table. |
| player_position | ***person_id*** → player, **position** | Plural attribute becomes its own table. |

The SQL is in [db/schema.sql](../db/schema.sql).

## Functional dependencies

These come from the league's rules, not from looking at the sample rows.

| # | Business rule | Dependency |
|---|---|---|
| F1 | Each person has one name, one email and one birth date. | person_id → first_name, last_name, email, date_of_birth |
| F2 | No two people share an email. | email → person_id |
| F3 | A player has one rating and one height. | person_id → skill_rating, height_in (player) |
| F4 | Each referee has one level and one agreed fee. | person_id → certification_level, fee_per_game (referee) |
| F5 | A season has one name, one set of dates and one fee. | season_id → name, start_date, end_date, team_fee |
| F6 | Season names are never reused. | name → season_id (season) |
| F7 | A division belongs to one season and has one name and tier. | division_id → season_id, name, skill_tier |
| F8 | Inside a season, division names are unique. | season_id, name → division_id |
| F9 | A team is in one division and has one name and color. | team_id → division_id, name, jersey_color |
| F10 | Inside a division, team names are unique. | division_id, name → team_id |
| F11 | A player wears one number on a team. | team_id, player_id → jersey_number |
| F12 | Two players on one team can't wear the same number. | team_id, jersey_number → player_id |
| F13 | A venue has one name and one address. | venue_id → name, street, city, state, zip |
| F14 | Venue names are unique. | name → venue_id (venue) |
| F15 | Each court has one surface. | venue_id, court_number → surface |
| F16 | A game has one home team, away team, court, referee, time, status and score. | game_id → home_team_id, away_team_id, venue_id, court_number, referee_id, scheduled_at, status, home_score, away_score |
| F17 | A court can only host one game in a time slot. | venue_id, court_number, scheduled_at → game_id |
| F18 | A player has one stat line per game. | game_id, player_id → points, rebounds, assists, fouls |

**Dependencies I decided don't hold** (each would have broken BCNF if it did):

- *certification_level → fee_per_game.* The league negotiates each referee's fee, and two Level 2 referees are paid different amounts (55 and 60 in the seed data). If the league ever sets a fixed fee per level, the fee should move to its own `certification_level` table.
- *zip → city, state.* In theory a ZIP code points to one town, but some ZIP codes cover parts of more than one town, and the coordinator types the address the way the venue gives it. With only a few venues, a separate ZIP table would add a join for nothing.
- *skill_tier from division name.* Divisions are named freely each season. "Competitive" is tier A this fall, but nothing stops a different season from using another name for tier A.
- *home_team_id → venue.* Rec teams don't have a home gym. "Home" only decides who wears light jerseys.

## BCNF

A table is in BCNF when the left side (determinant) of every non-trivial dependency is a superkey. For each table I take the closure of each determinant using the dependencies above and check that it reaches every column.

| Table | Non-trivial FDs | Closure of each determinant | Candidate keys | BCNF? |
|---|---|---|---|---|
| person | F1, F2 | {person_id}⁺ = {person_id, first_name, last_name, email, date_of_birth} (F1). {email}⁺ = {email, person_id} (F2), then everything else by F1. | {person_id}, {email} | Yes. Both determinants are keys. |
| person_phone | none | The whole row is the key. A person can have several phones and a shared household phone belongs to several people, so neither column decides the other. | {person_id, phone} | Yes (all-key table). |
| player | F3 | {person_id}⁺ = all columns. | {person_id} | Yes. |
| player_position | none | Same reasoning as person_phone. | {person_id, position} | Yes. |
| referee | F4 | {person_id}⁺ = all columns. | {person_id} | Yes, because certification_level → fee_per_game does not hold. |
| season | F5, F6 | {season_id}⁺ = all (F5). {name}⁺ = {name, season_id} then all (F5). | {season_id}, {name} | Yes. |
| division | F7, F8 | {division_id}⁺ = all (F7). {season_id, name}⁺ = {season_id, name, division_id} then skill_tier (F7). | {division_id}, {season_id, name} | Yes. |
| team | F9, F10 | {team_id}⁺ = all (F9). {division_id, name}⁺ = adds team_id (F10), then jersey_color (F9). | {team_id}, {division_id, name} | Yes. |
| roster | F11, F12 | {team_id, player_id}⁺ = adds jersey_number (F11) = all. {team_id, jersey_number}⁺ = adds player_id (F12) = all. | {team_id, player_id}, {team_id, jersey_number} | Yes. Both determinants are keys. |
| venue | F13, F14 | {venue_id}⁺ = all (F13). {name}⁺ = adds venue_id (F14), then the address (F13). | {venue_id}, {name} | Yes, because zip → city, state does not hold. |
| court | F15 | {venue_id, court_number}⁺ = all. | {venue_id, court_number} | Yes. |
| game | F16, F17 | {game_id}⁺ = all (F16). {venue_id, court_number, scheduled_at}⁺ = adds game_id (F17), then everything else (F16). | {game_id}, {venue_id, court_number, scheduled_at} | Yes. |
| stat_line | F18 | {game_id, player_id}⁺ = all. | {game_id, player_id} | Yes. |

The plural-attribute tables can't be reduced further: neither column alone determines the other, so the key has to be both.

`game` also has `UNIQUE (referee_id, scheduled_at)` so a referee can't be booked twice at once. I didn't list it as a candidate key because referee_id can be NULL, and a candidate key can't have NULLs.

## Decompositions

Every table above is already in BCNF, but I got there through two decompositions while designing.

### Decomposition 1: roster without season_id

My first fix for the roster problem was a table that enforced "one team per season" by making (player, season) the key:

```
roster_v1(player_id, season_id, team_id, jersey_number)
```

Dependencies on it:

- player_id, season_id → team_id, jersey_number (one team per season)
- team_id → season_id (a team only exists in one season, from F9 and F7)

{team_id}⁺ = {team_id, season_id}. That doesn't include player_id, so team_id isn't a superkey, and **roster_v1 is not in BCNF**. The redundancy is real: a team with 8 players would store its season 8 times, and a typo could put one player of a Fall team into Spring.

Step by step, splitting on the violating dependency team_id → season_id:

1. R1 = {team_id} ∪ {team_id}⁺ = (team_id, season_id)
2. R2 = the original columns minus (season_id) = (team_id, player_id, jersey_number)

**Lossless check:** the shared column is team_id, and team_id is unique in R1 (it's R1's key), so joining R1 and R2 on team_id gives back exactly roster_v1. R1 is already covered by `team` joined to `division`, so I didn't make it a separate table. R2 is the final `roster` table.

**What I gave up:** the decomposition doesn't preserve player_id, season_id → team_id. No single table holds both player_id and season_id anymore, so no key constraint can enforce it. I kept the rule with a trigger (`roster_one_team_per_season` in schema.sql) that looks up the season through team → division before each insert. I tested it: putting a Fall player on a second Fall team fails with "player is already on a team this season". This is the usual BCNF tradeoff, where you can lose a dependency to remove redundancy.

### Decomposition 2: court details out of game

My first version of the game table carried the court's surface so the schedule could show it:

```
game_v1(game_id, home_team_id, away_team_id, venue_id, court_number, surface, referee_id, scheduled_at, ...)
```

venue_id, court_number → surface (F15) holds here, but {venue_id, court_number}⁺ = {venue_id, court_number, surface} doesn't reach game_id, since a court hosts many games. So **game_v1 is not in BCNF**. Every game on Elm Street court 1 repeats "Hardwood", and changing a court's surface would mean updating every one of its games.

1. R1 = (venue_id, court_number, surface), which becomes the `court` table
2. R2 = game_v1 minus surface, which becomes the final `game` table

**Lossless check:** the shared columns are (venue_id, court_number), which is the key of R1, so the join on them is lossless. Nothing was lost this time: F15 lives in `court` and F16, F17 live in `game`.
