# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
"""SQL for the reports. Each one is a query from db/queries.sql, with the values that
were typed into the file (the season, the time slot, the minimum game count) turned
into named parameters so the user can choose them on the page."""

# Q3: standings. Each final game counts once for each side, so the home and away
# results are stacked with UNION ALL, then grouped by team.
STANDINGS = """
    SELECT d.name                              AS division,
           t.team_id,
           t.name                              AS team,
           SUM(res.won)                        AS w,
           COUNT(*) - SUM(res.won)             AS l,
           SUM(res.scored) - SUM(res.allowed)  AS point_diff
    FROM (
        SELECT home_team_id AS team_id, home_score AS scored, away_score AS allowed,
               home_score > away_score AS won
        FROM game WHERE status = 'final'
        UNION ALL
        SELECT away_team_id, away_score, home_score,
               away_score > home_score
        FROM game WHERE status = 'final'
    ) AS res
    JOIN team t      ON t.team_id = res.team_id
    JOIN division d  ON d.division_id = t.division_id
    JOIN season se   ON se.season_id = d.season_id
    WHERE se.season_id = :season_id
    GROUP BY d.division_id, t.team_id
    ORDER BY d.name, w DESC, point_diff DESC
"""

# Q7: players scoring above the season's average points per stat line (a computed
# value), with at least :min_games games. The season bounds the game dates on both
# ends so an earlier season doesn't pick up later games.
SCORING_LEADERS = """
    WITH season_games AS (
        SELECT g.game_id
        FROM game g, season se
        WHERE se.season_id = :season_id
          AND date(g.scheduled_at) BETWEEN se.start_date AND se.end_date
    )
    SELECT s.player_id,
           p.first_name || ' ' || p.last_name  AS player,
           COUNT(*)                            AS games,
           ROUND(AVG(s.points), 1)             AS ppg
    FROM stat_line s
    JOIN person p ON p.person_id = s.player_id
    WHERE s.game_id IN (SELECT game_id FROM season_games)
    GROUP BY s.player_id
    HAVING COUNT(*) >= :min_games
       AND AVG(s.points) > (SELECT AVG(s2.points)
                            FROM stat_line s2
                            WHERE s2.game_id IN (SELECT game_id FROM season_games))
    ORDER BY ppg DESC, player
"""

# Q4: referees with at least :min_games final games and what the league paid them.
# :season_id may be NULL for all seasons.
REFEREE_WORKLOAD = """
    SELECT p.first_name || ' ' || p.last_name  AS referee,
           rf.certification_level              AS level,
           COUNT(*)                            AS games,
           COUNT(*) * rf.fee_per_game          AS total_paid
    FROM game g
    JOIN referee rf ON rf.person_id = g.referee_id
    JOIN person p   ON p.person_id = rf.person_id
    JOIN team ht    ON ht.team_id = g.home_team_id
    JOIN division d ON d.division_id = ht.division_id
    WHERE g.status = 'final'
      AND (:season_id IS NULL OR d.season_id = :season_id)
    GROUP BY rf.person_id
    HAVING COUNT(*) >= :min_games
    ORDER BY total_paid DESC, referee
"""

# Q6: courts with no (non-cancelled) game booked at :scheduled_at, found with NOT EXISTS.
FREE_COURTS = """
    SELECT v.name AS venue, c.court_number, c.surface
    FROM court c
    JOIN venue v ON v.venue_id = c.venue_id
    WHERE NOT EXISTS (
        SELECT 1
        FROM game g
        WHERE g.venue_id = c.venue_id
          AND g.court_number = c.court_number
          AND g.scheduled_at = :scheduled_at
          AND g.status <> 'cancelled'
    )
    ORDER BY v.name, c.court_number
"""


def _rows(conn, sql, params):
    return [dict(row) for row in conn.execute(sql, params)]


def standings(conn, season_id):
    return _rows(conn, STANDINGS, {"season_id": season_id})


def scoring_leaders(conn, season_id, min_games):
    return _rows(conn, SCORING_LEADERS, {"season_id": season_id, "min_games": min_games})


def referee_workload(conn, season_id, min_games):
    return _rows(conn, REFEREE_WORKLOAD, {"season_id": season_id, "min_games": min_games})


def free_courts(conn, scheduled_at):
    return _rows(conn, FREE_COURTS, {"scheduled_at": scheduled_at})


def next_scheduled_slot(conn):
    """The earliest time a scheduled game starts, used as the free-courts default."""
    row = conn.execute("SELECT MIN(scheduled_at) FROM game WHERE status = 'scheduled'").fetchone()
    return row[0]
