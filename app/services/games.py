"""Game rules, including keeping the MongoDB play-by-play log in sync on delete."""

import logging

from pymongo.errors import PyMongoError

from app.db import transaction
from app.repositories import games as repo
from app.repositories import plays as plays_repo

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
