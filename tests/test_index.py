# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
"""The index on game(status) from db/schema.sql: the standings and referee workload
reports find final games through it instead of scanning the whole game table."""

from app.repositories import reports


def plan(conn, sql, params):
    return [row["detail"] for row in conn.execute("EXPLAIN QUERY PLAN " + sql, params)]


def test_index_exists(conn):
    names = {row["name"] for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'index'")}
    assert "idx_game_status" in names


def test_standings_search_games_by_status(conn):
    steps = plan(conn, reports.STANDINGS, {"season_id": 2})
    assert steps.count("SEARCH game USING INDEX idx_game_status (status=?)") == 2  # both halves of the UNION ALL
    assert "SCAN game" not in steps


def test_referee_workload_searches_games_by_status(conn):
    steps = plan(conn, reports.REFEREE_WORKLOAD, {"season_id": None, "min_games": 3})
    assert "SEARCH g USING INDEX idx_game_status (status=?)" in steps
    assert "SCAN g" not in steps
