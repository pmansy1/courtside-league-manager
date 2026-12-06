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
