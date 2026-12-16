# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
"""Reports: read the filters from the page's query string, fall back to sensible
defaults, and run the matching query. A bad filter value gives a message on the
page and no rows, never an error page."""

from datetime import datetime

from app.repositories import reports as repo
from app.repositories import teams as teams_repo
from app.validation import FormReader

REPORTS = {
    "standings": ("Division standings", "Wins, losses and point differential for each team in a season."),
    "scoring_leaders": ("Scoring leaders", "Players scoring above the season's average points per game."),
    "referee_workload": ("Referee workload", "How many final games each referee worked, and what they were paid."),
    "free_courts": ("Free courts", "Which courts have no game booked at a given date and time."),
}
ALL_SEASONS = "all"


def _season(reader, args, seasons, allow_all=False):
    """The chosen season id; the latest season when none is chosen (or None for 'all')."""
    raw = (args.get("season_id") or "").strip()
    if allow_all and raw in ("", ALL_SEASONS):
        return None
    if not raw:
        return seasons[0]["season_id"] if seasons else None
    choice = reader.choice("season_id", "Season", {str(s["season_id"]) for s in seasons})
    return int(choice) if choice else None


def _min_games(reader, args, default):
    if not (args.get("min_games") or "").strip():
        return default
    return reader.integer("min_games", "Minimum games", minimum=1, maximum=50)


def _result(rows_query, filters, reader, seasons):
    rows = [] if reader.errors else rows_query()
    return {"rows": rows, "filters": filters, "errors": reader.errors, "seasons": seasons}


def standings(conn, args):
    reader, seasons = FormReader(args), teams_repo.find_seasons(conn)
    season_id = _season(reader, args, seasons)
    return _result(lambda: repo.standings(conn, season_id), {"season_id": season_id}, reader, seasons)


def scoring_leaders(conn, args):
    reader, seasons = FormReader(args), teams_repo.find_seasons(conn)
    season_id = _season(reader, args, seasons)
    min_games = _min_games(reader, args, default=2)
    return _result(lambda: repo.scoring_leaders(conn, season_id, min_games),
                   {"season_id": season_id, "min_games": min_games}, reader, seasons)


def referee_workload(conn, args):
    reader, seasons = FormReader(args), teams_repo.find_seasons(conn)
    season_id = _season(reader, args, seasons, allow_all=True)
    min_games = _min_games(reader, args, default=3)
    return _result(lambda: repo.referee_workload(conn, season_id, min_games),
                   {"season_id": season_id, "min_games": min_games}, reader, seasons)


def _default_slot(conn):
    slot = repo.next_scheduled_slot(conn)
    return slot or datetime.now().replace(minute=0).strftime("%Y-%m-%d %H:%M")


def free_courts(conn, args):
    reader = FormReader(args)
    if (args.get("at") or "").strip():
        scheduled_at = reader.date_time("at", "Date and time")
    else:
        scheduled_at = _default_slot(conn)
    filters = {"at": (scheduled_at or args.get("at", "")).replace(" ", "T")}
    return _result(lambda: repo.free_courts(conn, scheduled_at), filters, reader, [])
