# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
"""Game rules: scheduling, editing, and keeping the MongoDB play-by-play log in sync."""

import logging
import sqlite3

from pymongo.errors import PyMongoError

from app.db import transaction
from app.repositories import games as repo
from app.repositories import plays as plays_repo
from app.services.game_form import read_game_form
from app.services.integrity import to_validation_error
from app.validation import ValidationError

log = logging.getLogger(__name__)


def list_games(conn, season_id=None, status=None):
    return repo.find_all(conn, season_id=season_id, status=status)


def get_game(conn, game_id):
    return repo.find_by_id(conn, game_id)


def game_players(conn, game_id):
    return repo.find_game_players(conn, game_id)


def delete_game(conn, plays_collection, game_id):
    """Delete the game in SQLite (its stat lines go with it by ON DELETE CASCADE), then
    its play-by-play log in MongoDB. Returns a warning if the second step failed, so
    the page can say the log needs cleaning up instead of hiding it."""
    with transaction(conn):
        repo.delete(conn, game_id)
    try:
        plays_repo.delete_for_game(plays_collection, game_id)
    except PyMongoError as error:
        log.error("Game %s deleted but its play log was not: %s", game_id, error)
        return "The game was deleted, but its play-by-play log couldn't be removed (MongoDB unavailable)."
    return None


def create_game(conn, form):
    game = read_game_form(conn, form)
    try:
        return repo.insert(conn, game)
    except sqlite3.IntegrityError as error:
        raise to_validation_error(error) from error


def _check_team_change(conn, plays_collection, game_id, current, game):
    """Stat lines and play-by-play events name players from the two rosters, so the
    teams are locked once either exists. Checking MongoDB here keeps the two stores
    consistent: no event can end up pointing at a player who isn't in the game."""
    if (current["home_team_id"], current["away_team_id"]) == (game["home_team_id"], game["away_team_id"]):
        return
    if repo.count_stat_lines(conn, game_id):
        raise ValidationError({"form": "The teams can't be changed because this game already has "
                                       "stat lines. Delete the game and schedule a new one instead."})
    if plays_repo.count_for_game(plays_collection, game_id):
        raise ValidationError({"form": "The teams can't be changed because this game already has "
                                       "play-by-play events. Remove those events first."})


def update_game(conn, plays_collection, game_id, form):
    current = repo.find_by_id(conn, game_id)
    game = read_game_form(conn, form, exclude_game_id=game_id)
    _check_team_change(conn, plays_collection, game_id, current, game)
    try:
        repo.update(conn, game_id, game)
    except sqlite3.IntegrityError as error:
        raise to_validation_error(error) from error
