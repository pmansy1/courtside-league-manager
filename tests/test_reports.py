# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
from werkzeug.datastructures import MultiDict

from app.services import reports

# Expected values come from running db/queries.sql (Q3, Q4, Q6, Q7) on the seed data.
# Season 1 is Spring 2026, season 2 is Fall 2026.


def args(**fields):
    return MultiDict({k: str(v) for k, v in fields.items()})


def test_standings_default_to_the_latest_season(conn):
    report = reports.standings(conn, args())
    assert report["filters"]["season_id"] == 2
    rows = report["rows"]
    assert (rows[0]["division"], rows[0]["team"], rows[0]["w"], rows[0]["l"]) == ("Competitive", "Glass Cleaners", 3, 0)
    assert [r["team"] for r in rows if r["division"] == "Recreational"][0] == "Weekend Warriors"
    assert len(rows) == 8


def test_standings_for_another_season(conn):
    rows = reports.standings(conn, args(season_id=1))["rows"]
    assert {r["division"] for r in rows} == {"Open"}
    assert sum(r["w"] for r in rows) == 10  # one win per final game


def test_unknown_season_is_an_error_not_a_crash(conn):
    report = reports.standings(conn, args(season_id=999))
    assert report["rows"] == []
    assert "season_id" in report["errors"]


def test_scoring_leaders_match_q7(conn):
    report = reports.scoring_leaders(conn, args(season_id=2))
    first = report["rows"][0]
    assert (first["player"], first["games"], first["ppg"]) == ("Omar Haddad", 2, 18.5)
    assert len(report["rows"]) == 22
    assert report["filters"]["min_games"] == 2


def test_scoring_leaders_minimum_games_filter(conn):
    rows = reports.scoring_leaders(conn, args(season_id=2, min_games=3))["rows"]
    assert rows[0]["player"] == "Maya Lopez"
    assert all(r["games"] >= 3 for r in rows)


def test_referee_workload_matches_q4(conn):
    rows = reports.referee_workload(conn, args())["rows"]
    assert [(r["referee"], r["games"], r["total_paid"]) for r in rows[:2]] == [
        ("Simone Duarte", 6, 450), ("Craig Pruitt", 5, 300)]
    assert len(rows) == 5


def test_referee_workload_filters(conn):
    rows = reports.referee_workload(conn, args(season_id=2, min_games=1))["rows"]
    assert rows and all(r["games"] >= 1 for r in rows)
    report = reports.referee_workload(conn, args(min_games="lots"))
    assert "min_games" in report["errors"] and report["rows"] == []


def test_free_courts_match_q6(conn):
    rows = reports.free_courts(conn, args(at="2026-11-12T20:00"))["rows"]
    assert [(r["venue"], r["court_number"]) for r in rows] == [
        ("Barnard Park Gym", 2), ("Elm Street Rec Center", 1), ("Elm Street Rec Center", 2),
        ("Westbrook Middle School", 1), ("Westbrook Middle School", 2)]


def test_free_courts_ignores_cancelled_games(conn):
    # Game 23 (Barnard Park court 2, 2026-10-22 19:00) was cancelled, so the court is free.
    rows = reports.free_courts(conn, args(at="2026-10-22T19:00"))["rows"]
    assert ("Barnard Park Gym", 2) in [(r["venue"], r["court_number"]) for r in rows]


def test_free_courts_defaults_to_the_next_scheduled_slot(conn):
    report = reports.free_courts(conn, args())
    assert report["filters"]["at"] == "2026-11-12T19:00"
    assert len(report["rows"]) == 5  # Elm Street courts 1 and 2 are booked


def test_free_courts_bad_time(conn):
    report = reports.free_courts(conn, args(at="tomorrow"))
    assert "at" in report["errors"] and report["rows"] == []
