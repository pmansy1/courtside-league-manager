# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
"""SQL for players (the Player subtype of Person) and their plural attributes."""

PLAYER_SELECT = """
    SELECT p.person_id, p.first_name, p.last_name, p.email, p.date_of_birth,
           pl.skill_rating, pl.height_in
    FROM player pl
    JOIN person p ON p.person_id = pl.person_id
"""


def find_all(conn, search=""):
    pattern = f"%{search}%"
    rows = conn.execute(
        PLAYER_SELECT
        + """
        WHERE p.first_name || ' ' || p.last_name LIKE ? OR p.email LIKE ?
        ORDER BY p.last_name, p.first_name
        """,
        (pattern, pattern),
    )
    return [dict(row) for row in rows]


def find_by_id(conn, person_id):
    row = conn.execute(PLAYER_SELECT + " WHERE pl.person_id = ?", (person_id,)).fetchone()
    return dict(row) if row else None


def find_phones(conn, person_id):
    rows = conn.execute("SELECT phone FROM person_phone WHERE person_id = ? ORDER BY rowid", (person_id,))
    return [row["phone"] for row in rows]


def find_positions(conn, person_id):
    rows = conn.execute(
        """
        SELECT position FROM player_position WHERE person_id = ?
        ORDER BY CASE position WHEN 'PG' THEN 1 WHEN 'SG' THEN 2 WHEN 'SF' THEN 3
                               WHEN 'PF' THEN 4 ELSE 5 END
        """,
        (person_id,),
    )
    return [row["position"] for row in rows]


def find_teams(conn, person_id):
    rows = conn.execute(
        """
        SELECT t.team_id, t.name, r.jersey_number, s.name AS season_name
        FROM roster r
        JOIN team t     ON t.team_id = r.team_id
        JOIN division d ON d.division_id = t.division_id
        JOIN season s   ON s.season_id = d.season_id
        WHERE r.player_id = ?
        ORDER BY s.start_date DESC
        """,
        (person_id,),
    )
    return [dict(row) for row in rows]


def insert_person(conn, person):
    cursor = conn.execute(
        "INSERT INTO person (first_name, last_name, email, date_of_birth) VALUES (?, ?, ?, ?)",
        (person["first_name"], person["last_name"], person["email"], person["date_of_birth"]),
    )
    return cursor.lastrowid


def update_person(conn, person_id, person):
    conn.execute(
        "UPDATE person SET first_name = ?, last_name = ?, email = ?, date_of_birth = ? WHERE person_id = ?",
        (person["first_name"], person["last_name"], person["email"], person["date_of_birth"], person_id),
    )


def insert_player(conn, person_id, player):
    conn.execute(
        "INSERT INTO player (person_id, skill_rating, height_in) VALUES (?, ?, ?)",
        (person_id, player["skill_rating"], player["height_in"]),
    )


def update_player(conn, person_id, player):
    conn.execute(
        "UPDATE player SET skill_rating = ?, height_in = ? WHERE person_id = ?",
        (player["skill_rating"], player["height_in"], person_id),
    )


def replace_phones(conn, person_id, phones):
    conn.execute("DELETE FROM person_phone WHERE person_id = ?", (person_id,))
    conn.executemany(
        "INSERT INTO person_phone (person_id, phone) VALUES (?, ?)",
        [(person_id, phone) for phone in phones],
    )


def replace_positions(conn, person_id, positions):
    conn.execute("DELETE FROM player_position WHERE person_id = ?", (person_id,))
    conn.executemany(
        "INSERT INTO player_position (person_id, position) VALUES (?, ?)",
        [(person_id, position) for position in positions],
    )


def count_history(conn, person_id):
    """How many roster spots and stat lines point at this player."""
    row = conn.execute(
        """
        SELECT (SELECT COUNT(*) FROM roster WHERE player_id = ?)    AS roster_spots,
               (SELECT COUNT(*) FROM stat_line WHERE player_id = ?) AS stat_lines
        """,
        (person_id, person_id),
    ).fetchone()
    return dict(row)


def is_referee(conn, person_id):
    return conn.execute("SELECT 1 FROM referee WHERE person_id = ?", (person_id,)).fetchone() is not None


def delete_player(conn, person_id):
    conn.execute("DELETE FROM player WHERE person_id = ?", (person_id,))


def delete_person(conn, person_id):
    conn.execute("DELETE FROM person WHERE person_id = ?", (person_id,))
