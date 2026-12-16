# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
"""SQL for teams and rosters. Parameterized queries only; no validation here."""

TEAM_SELECT = """
    SELECT t.team_id, t.name, t.jersey_color, t.division_id,
           d.name AS division_name, s.season_id, s.name AS season_name,
           (SELECT COUNT(*) FROM roster r WHERE r.team_id = t.team_id) AS player_count
    FROM team t
    JOIN division d ON d.division_id = t.division_id
    JOIN season s   ON s.season_id = d.season_id
"""


def find_all(conn, search="", season_id=None):
    sql = TEAM_SELECT + " WHERE t.name LIKE ? "
    params = [f"%{search}%"]
    if season_id is not None:
        sql += " AND s.season_id = ? "
        params.append(season_id)
    sql += " ORDER BY s.start_date DESC, d.name, t.name"
    return [dict(row) for row in conn.execute(sql, params)]


def find_by_id(conn, team_id):
    row = conn.execute(TEAM_SELECT + " WHERE t.team_id = ?", (team_id,)).fetchone()
    return dict(row) if row else None


def insert(conn, team):
    cursor = conn.execute(
        "INSERT INTO team (division_id, name, jersey_color) VALUES (?, ?, ?)",
        (team["division_id"], team["name"], team["jersey_color"]),
    )
    return cursor.lastrowid


def update(conn, team_id, team):
    conn.execute(
        "UPDATE team SET division_id = ?, name = ?, jersey_color = ? WHERE team_id = ?",
        (team["division_id"], team["name"], team["jersey_color"], team_id),
    )


def delete(conn, team_id):
    conn.execute("DELETE FROM team WHERE team_id = ?", (team_id,))


def count_games(conn, team_id):
    return conn.execute(
        "SELECT COUNT(*) FROM game WHERE home_team_id = ? OR away_team_id = ?", (team_id, team_id)
    ).fetchone()[0]


def find_roster(conn, team_id):
    rows = conn.execute(
        """
        SELECT r.player_id, r.jersey_number, p.first_name, p.last_name
        FROM roster r
        JOIN person p ON p.person_id = r.player_id
        WHERE r.team_id = ?
        ORDER BY r.jersey_number
        """,
        (team_id,),
    )
    return [dict(row) for row in rows]


def insert_roster(conn, team_id, player_id, jersey_number):
    conn.execute(
        "INSERT INTO roster (team_id, player_id, jersey_number) VALUES (?, ?, ?)",
        (team_id, player_id, jersey_number),
    )


def delete_roster(conn, team_id, player_id):
    conn.execute("DELETE FROM roster WHERE team_id = ? AND player_id = ?", (team_id, player_id))


def find_players_without_team_in_season(conn, season_id):
    """Players not yet on any team in the given season (the ones a team can sign)."""
    rows = conn.execute(
        """
        SELECT pl.person_id, p.first_name, p.last_name
        FROM player pl
        JOIN person p ON p.person_id = pl.person_id
        WHERE NOT EXISTS (
            SELECT 1
            FROM roster r
            JOIN team t     ON t.team_id = r.team_id
            JOIN division d ON d.division_id = t.division_id
            WHERE r.player_id = pl.person_id AND d.season_id = ?
        )
        ORDER BY p.last_name, p.first_name
        """,
        (season_id,),
    )
    return [dict(row) for row in rows]


def find_division_choices(conn):
    rows = conn.execute(
        """
        SELECT d.division_id, d.name AS division_name, s.name AS season_name
        FROM division d
        JOIN season s ON s.season_id = d.season_id
        ORDER BY s.start_date DESC, d.name
        """
    )
    return [dict(row) for row in rows]


def find_seasons(conn):
    return [dict(row) for row in conn.execute(
        "SELECT season_id, name FROM season ORDER BY start_date DESC"
    )]
