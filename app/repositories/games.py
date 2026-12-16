# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
"""SQL for games."""

GAME_SELECT = """
    SELECT g.game_id, g.scheduled_at, g.status, g.home_score, g.away_score,
           g.home_team_id, ht.name AS home_team, g.away_team_id, at.name AS away_team,
           g.venue_id, v.name AS venue_name, g.court_number,
           g.referee_id, rp.first_name || ' ' || rp.last_name AS referee_name,
           s.season_id, s.name AS season_name
    FROM game g
    JOIN team ht    ON ht.team_id = g.home_team_id
    JOIN team at    ON at.team_id = g.away_team_id
    JOIN division d ON d.division_id = ht.division_id
    JOIN season s   ON s.season_id = d.season_id
    JOIN venue v    ON v.venue_id = g.venue_id
    LEFT JOIN person rp ON rp.person_id = g.referee_id
"""


def find_all(conn, season_id=None, status=None):
    sql = GAME_SELECT + " WHERE 1 = 1 "
    params = []
    if season_id is not None:
        sql += " AND s.season_id = ? "
        params.append(season_id)
    if status:
        sql += " AND g.status = ? "
        params.append(status)
    sql += " ORDER BY g.scheduled_at DESC"
    return [dict(row) for row in conn.execute(sql, params)]


def find_by_id(conn, game_id):
    row = conn.execute(GAME_SELECT + " WHERE g.game_id = ?", (game_id,)).fetchone()
    return dict(row) if row else None


def find_game_players(conn, game_id):
    """Everyone on the home or away roster, with the team they play for."""
    rows = conn.execute(
        """
        SELECT r.player_id, r.team_id, r.jersey_number, p.first_name, p.last_name, t.name AS team_name
        FROM game g
        JOIN roster r ON r.team_id IN (g.home_team_id, g.away_team_id)
        JOIN person p ON p.person_id = r.player_id
        JOIN team t   ON t.team_id = r.team_id
        WHERE g.game_id = ?
        ORDER BY t.name, r.jersey_number
        """,
        (game_id,),
    )
    return [dict(row) for row in rows]


def delete(conn, game_id):
    conn.execute("DELETE FROM game WHERE game_id = ?", (game_id,))


GAME_COLUMNS = ("home_team_id", "away_team_id", "venue_id", "court_number", "referee_id",
                "scheduled_at", "status", "home_score", "away_score")


def insert(conn, game):
    cursor = conn.execute(
        f"INSERT INTO game ({', '.join(GAME_COLUMNS)}) VALUES ({', '.join('?' for _ in GAME_COLUMNS)})",
        tuple(game[c] for c in GAME_COLUMNS),
    )
    return cursor.lastrowid


def update(conn, game_id, game):
    conn.execute(
        f"UPDATE game SET {', '.join(c + ' = ?' for c in GAME_COLUMNS)} WHERE game_id = ?",
        (*(game[c] for c in GAME_COLUMNS), game_id),
    )


def find_team_choices(conn):
    """Every team with its season, for the home/away lists."""
    rows = conn.execute(
        """
        SELECT t.team_id, t.name, d.name AS division_name, s.season_id, s.name AS season_name
        FROM team t
        JOIN division d ON d.division_id = t.division_id
        JOIN season s   ON s.season_id = d.season_id
        ORDER BY s.start_date DESC, d.name, t.name
        """
    )
    return [dict(row) for row in rows]


def find_court_choices(conn):
    rows = conn.execute(
        """
        SELECT c.venue_id, c.court_number, v.name AS venue_name, c.surface
        FROM court c
        JOIN venue v ON v.venue_id = c.venue_id
        ORDER BY v.name, c.court_number
        """
    )
    return [dict(row) for row in rows]


def find_referee_choices(conn):
    rows = conn.execute(
        """
        SELECT r.person_id, p.first_name, p.last_name, r.certification_level
        FROM referee r
        JOIN person p ON p.person_id = r.person_id
        ORDER BY p.last_name, p.first_name
        """
    )
    return [dict(row) for row in rows]


def find_busy_teams(conn, team_ids, scheduled_at, exclude_game_id=None):
    """IDs of the given teams that already play another game at that time."""
    placeholders = ", ".join("?" for _ in team_ids)
    rows = conn.execute(
        f"""
        SELECT t.team_id
        FROM team t
        WHERE t.team_id IN ({placeholders})
          AND EXISTS (SELECT 1 FROM game g
                      WHERE g.scheduled_at = ? AND g.game_id IS NOT ?
                        AND t.team_id IN (g.home_team_id, g.away_team_id))
        """,
        (*team_ids, scheduled_at, exclude_game_id),
    )
    return {row["team_id"] for row in rows}


def count_stat_lines(conn, game_id):
    return conn.execute("SELECT COUNT(*) FROM stat_line WHERE game_id = ?", (game_id,)).fetchone()[0]
