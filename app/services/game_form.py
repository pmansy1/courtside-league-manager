# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
"""Reading and checking the schedule-a-game form.

The database enforces the hard rules (one game per court per time slot, a referee
can't work two games at once, a final game has two different scores). These
checks run first so each problem gets a message next to the field that caused it,
and they add one rule the schema can't express: a team can't play two games at
the same time, because a team can sit in either the home or the away column.
"""

from app.repositories import games as repo
from app.validation import FormReader

STATUSES = {"scheduled": "Scheduled", "final": "Final", "cancelled": "Cancelled"}


def court_value(venue_id, court_number):
    """The court list sends both halves of the court's key as one value, e.g. '2:1'."""
    return f"{venue_id}:{court_number}"


def choices(conn):
    return {
        "teams": repo.find_team_choices(conn),
        "courts": repo.find_court_choices(conn),
        "referees": repo.find_referee_choices(conn),
        "statuses": STATUSES,
    }


def _read_scores(reader, status):
    home = reader.integer("home_score", "Home score", required=status == "final", minimum=0, maximum=300)
    away = reader.integer("away_score", "Away score", required=status == "final", minimum=0, maximum=300)
    if status == "final" and home is not None and home == away:
        reader.errors["away_score"] = "Basketball games can't end in a tie."
    if status and status != "final" and (home is not None or away is not None):
        reader.errors["home_score"] = "Leave the scores blank unless the game is final."
        return None, None
    return home, away


def _check_teams(reader, teams_by_id, home_id, away_id):
    if home_id and away_id:
        if home_id == away_id:
            reader.errors["away_team_id"] = "A team can't play itself. Choose a different away team."
        elif teams_by_id[home_id]["season_id"] != teams_by_id[away_id]["season_id"]:
            reader.errors["away_team_id"] = "Both teams must be in the same season."


def _check_teams_free(conn, reader, teams_by_id, game, exclude_game_id):
    team_ids = [t for t in (game["home_team_id"], game["away_team_id"]) if t]
    if not team_ids or not game["scheduled_at"]:
        return
    busy = repo.find_busy_teams(conn, team_ids, game["scheduled_at"], exclude_game_id)
    for field in ("home_team_id", "away_team_id"):
        team_id = game[field]
        if team_id in busy and field not in reader.errors:
            reader.errors[field] = f"{teams_by_id[team_id]['name']} already has a game at that time."


def read_game_form(conn, form, exclude_game_id=None):
    """Return a clean game dict, or raise ValidationError with one message per field."""
    reader = FormReader(form)
    teams_by_id = {t["team_id"]: t for t in repo.find_team_choices(conn)}
    courts = {court_value(c["venue_id"], c["court_number"]) for c in repo.find_court_choices(conn)}
    referee_ids = {str(r["person_id"]) for r in repo.find_referee_choices(conn)}

    home = reader.choice("home_team_id", "Home team", {str(t) for t in teams_by_id})
    away = reader.choice("away_team_id", "Away team", {str(t) for t in teams_by_id})
    court = reader.choice("court", "Court", courts)
    referee = reader.choice("referee_id", "Referee", referee_ids, required=False)
    scheduled_at = reader.date_time("scheduled_at", "Date and time")
    status = reader.choice("status", "Status", set(STATUSES))
    home_score, away_score = _read_scores(reader, status)

    home_id, away_id = (int(home) if home else None), (int(away) if away else None)
    _check_teams(reader, teams_by_id, home_id, away_id)
    venue_id, court_number = (int(part) for part in court.split(":")) if court else (None, None)
    game = {
        "home_team_id": home_id, "away_team_id": away_id,
        "venue_id": venue_id, "court_number": court_number,
        "referee_id": int(referee) if referee else None,
        "scheduled_at": scheduled_at, "status": status,
        "home_score": home_score, "away_score": away_score,
    }
    _check_teams_free(conn, reader, teams_by_id, game, exclude_game_id)
    reader.raise_if_errors()
    return game
