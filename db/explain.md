# Index and EXPLAIN QUERY PLAN

Written with Claude Code (Claude Opus 5.5); the plans below are real output from SQLite 3.54 on the seed data.

## The index

```sql
CREATE INDEX idx_game_status ON game (status);
```

It is in [schema.sql](schema.sql), just after the `game` table.

**Why this column.** Three queries only care about games with one status: the standings (Q3) and referee workload (Q4) count `final` games, and the upcoming-games list (Q2) wants `scheduled` games. The standings and referee workload are also reports in the application. `status` has no index of its own: the only indexes on `game` come from its two UNIQUE constraints, and both start with other columns (`venue_id`, `referee_id`). So without this index, SQLite reads every row of `game` to check its status.

## Main example: division standings (Q3)

Q3 reads the `game` table twice, once for the home side and once for the away side of the `UNION ALL`.

**Before** (same database, index dropped):

```
QUERY PLAN
|--CO-ROUTINE res
|  `--COMPOUND QUERY
|     |--LEFT-MOST SUBQUERY
|     |  `--SCAN game
|     `--UNION ALL
|        `--SCAN game
|--SEARCH se USING COVERING INDEX sqlite_autoindex_season_1 (name=?)
|--SEARCH d USING COVERING INDEX sqlite_autoindex_division_1 (season_id=?)
|--SEARCH t USING COVERING INDEX sqlite_autoindex_team_1 (division_id=?)
|--BLOOM FILTER ON res (team_id=?)
|--SEARCH res USING AUTOMATIC COVERING INDEX (team_id=?)
|--USE TEMP B-TREE FOR GROUP BY
`--USE TEMP B-TREE FOR ORDER BY
```

**After:**

```
QUERY PLAN
|--CO-ROUTINE res
|  `--COMPOUND QUERY
|     |--LEFT-MOST SUBQUERY
|     |  `--SEARCH game USING INDEX idx_game_status (status=?)
|     `--UNION ALL
|        `--SEARCH game USING INDEX idx_game_status (status=?)
|--SEARCH se USING COVERING INDEX sqlite_autoindex_season_1 (name=?)
|--SCAN res
|--SEARCH t USING INTEGER PRIMARY KEY (rowid=?)
|--SEARCH d USING INTEGER PRIMARY KEY (rowid=?)
|--USE TEMP B-TREE FOR GROUP BY
`--USE TEMP B-TREE FOR ORDER BY
```

**What changed.** Both `SCAN game` lines became `SEARCH game USING INDEX idx_game_status (status=?)`. SQLite now looks up `'final'` in the index and reads only those game rows, so it skips the scheduled and cancelled ones. The join order changed as well. Before, SQLite built a temporary index on the result (`AUTOMATIC COVERING INDEX`) to match it against the teams. Now the result is small enough to go through once (`SCAN res`), looking each team up by its primary key.

## The same index in Q4 and Q2

Referee workload (Q4), before and after:

```
|--SCAN g                                             |--SEARCH g USING INDEX idx_game_status (status=?)
|--SEARCH rf USING INTEGER PRIMARY KEY (rowid=?)      |--SEARCH rf USING INTEGER PRIMARY KEY (rowid=?)
|--SEARCH p USING INTEGER PRIMARY KEY (rowid=?)       |--SEARCH p USING INTEGER PRIMARY KEY (rowid=?)
```

Upcoming games (Q2): `SCAN g` becomes `SEARCH g USING INDEX idx_game_status (status=?)`. The rest of the plan is the same apart from the join order.

## Limits of this index

- `status` has only three values. In the seed data, 22 of 31 games are final, 8 scheduled and 1 cancelled, so for `'final'` the index skips only about a third of the table. It does the most good for the rare value: `'scheduled'` (Q2, and the home page's upcoming-games count). That value stays small as the league adds seasons, while the number of final games keeps growing.
- On a table this small, nothing measurable gets faster. What this file shows is the change in the plan, from a full scan to an index search.
- Like every index, SQLite has to update it on each insert into `game` and on each change of a game's status. Games are written far less often than the reports are read, so that cost is worth paying.
- `tests/test_index.py` checks that the standings and referee workload reports, as the application runs them, use the index.

## Reproducing this

```
sqlite3 courtside.db < db/schema.sql
sqlite3 courtside.db < db/seed.sql
sqlite3 courtside.db "EXPLAIN QUERY PLAN SELECT ..."      # paste the query (after)
sqlite3 courtside.db "DROP INDEX idx_game_status;"
sqlite3 courtside.db "EXPLAIN QUERY PLAN SELECT ..."      # the same query again (before)
```

Run `db/schema.sql` again afterwards to put the index back.
