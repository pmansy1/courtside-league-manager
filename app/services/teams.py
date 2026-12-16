# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
"""Team and roster rules: validation, delete policy, and friendly errors."""

import sqlite3

from app.repositories import teams as repo
from app.services.integrity import to_validation_error
from app.validation import FormReader, ValidationError


def list_teams(conn, search="", season_id=None):
    return repo.find_all(conn, search=search, season_id=season_id)


def get_team(conn, team_id):
    return repo.find_by_id(conn, team_id)


def division_choices(conn):
    return repo.find_division_choices(conn)


def season_choices(conn):
    return repo.find_seasons(conn)


def _read_team_form(conn, form):
    reader = FormReader(form)
    division_ids = {str(d["division_id"]) for d in repo.find_division_choices(conn)}
    team = {
        "name": reader.text("name", "Team name", max_length=60),
        "division_id": reader.choice("division_id", "Division", division_ids),
        "jersey_color": reader.text("jersey_color", "Jersey color", required=False, max_length=30),
    }
    reader.raise_if_errors()
    return {**team, "division_id": int(team["division_id"])}


def create_team(conn, form):
    team = _read_team_form(conn, form)
    try:
        return repo.insert(conn, team)
    except sqlite3.IntegrityError as error:
        raise to_validation_error(error) from error


def update_team(conn, team_id, form):
    team = _read_team_form(conn, form)
    try:
        repo.update(conn, team_id, team)
    except sqlite3.IntegrityError as error:
        raise to_validation_error(error) from error


def delete_team(conn, team_id):
    """Delete policy: a team that has games is blocked (its results are league history);
    otherwise the delete cascades to its roster rows."""
    games = repo.count_games(conn, team_id)
    if games:
        raise ValidationError({
            "team": f"This team can't be deleted because it has {games} scheduled or played "
                    "games. Delete or reassign those games first."
        })
    repo.delete(conn, team_id)


def get_roster(conn, team_id):
    return repo.find_roster(conn, team_id)


def available_players(conn, team_id):
    team = repo.find_by_id(conn, team_id)
    return repo.find_players_without_team_in_season(conn, team["season_id"]) if team else []


def add_roster_player(conn, team_id, form):
    reader = FormReader(form)
    player_id = reader.integer("player_id", "Player")
    jersey_number = reader.integer("jersey_number", "Jersey number", minimum=0, maximum=99)
    reader.raise_if_errors()
    try:
        repo.insert_roster(conn, team_id, player_id, jersey_number)
    except sqlite3.IntegrityError as error:
        raise to_validation_error(error) from error


def remove_roster_player(conn, team_id, player_id):
    repo.delete_roster(conn, team_id, player_id)
