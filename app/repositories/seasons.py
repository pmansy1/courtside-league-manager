# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
"""SQL for seasons and their divisions. Parameterized queries only; no validation here."""

SEASON_SELECT = """
    SELECT s.season_id, s.name, s.start_date, s.end_date, s.team_fee,
           (SELECT COUNT(*) FROM division d WHERE d.season_id = s.season_id) AS division_count,
           (SELECT COUNT(*) FROM team t JOIN division d ON d.division_id = t.division_id
             WHERE d.season_id = s.season_id) AS team_count
    FROM season s
"""


def find_all(conn, search=""):
    rows = conn.execute(SEASON_SELECT + " WHERE s.name LIKE ? ORDER BY s.start_date DESC", (f"%{search}%",))
    return [dict(row) for row in rows]


def find_by_id(conn, season_id):
    row = conn.execute(SEASON_SELECT + " WHERE s.season_id = ?", (season_id,)).fetchone()
    return dict(row) if row else None


def insert(conn, season):
    cursor = conn.execute(
        "INSERT INTO season (name, start_date, end_date, team_fee) VALUES (?, ?, ?, ?)",
        (season["name"], season["start_date"], season["end_date"], season["team_fee"]),
    )
    return cursor.lastrowid


def update(conn, season_id, season):
    conn.execute(
        "UPDATE season SET name = ?, start_date = ?, end_date = ?, team_fee = ? WHERE season_id = ?",
        (season["name"], season["start_date"], season["end_date"], season["team_fee"], season_id),
    )


def delete(conn, season_id):
    conn.execute("DELETE FROM season WHERE season_id = ?", (season_id,))


def find_divisions(conn, season_id):
    rows = conn.execute(
        """
        SELECT d.division_id, d.name, d.skill_tier,
               (SELECT COUNT(*) FROM team t WHERE t.division_id = d.division_id) AS team_count
        FROM division d
        WHERE d.season_id = ?
        ORDER BY d.skill_tier, d.name
        """,
        (season_id,),
    )
    return [dict(row) for row in rows]


def find_division(conn, season_id, division_id):
    row = conn.execute(
        "SELECT division_id, name FROM division WHERE season_id = ? AND division_id = ?",
        (season_id, division_id),
    ).fetchone()
    return dict(row) if row else None


def insert_division(conn, season_id, name, skill_tier):
    conn.execute(
        "INSERT INTO division (season_id, name, skill_tier) VALUES (?, ?, ?)", (season_id, name, skill_tier)
    )


def delete_division(conn, division_id):
    conn.execute("DELETE FROM division WHERE division_id = ?", (division_id,))
