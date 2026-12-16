# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
"""Player rules. A player is a Person row plus a Player row, with phone numbers and
positions in their own tables, so every save writes several tables in one
transaction: if any step fails, none of it is kept."""

import sqlite3

from app.db import transaction
from app.repositories import players as repo
from app.services.integrity import to_validation_error
from app.validation import FormReader, ValidationError, today

POSITIONS = ["PG", "SG", "SF", "PF", "C"]
POSITION_NAMES = {"PG": "Point guard", "SG": "Shooting guard", "SF": "Small forward",
                  "PF": "Power forward", "C": "Center"}


def list_players(conn, search=""):
    return repo.find_all(conn, search=search)


def get_player(conn, person_id):
    player = repo.find_by_id(conn, person_id)
    if player is None:
        return None
    return {
        **player,
        "phones": repo.find_phones(conn, person_id),
        "positions": repo.find_positions(conn, person_id),
        "teams": repo.find_teams(conn, person_id),
    }


def _read_player_form(form):
    reader = FormReader(form)
    person = {
        "first_name": reader.text("first_name", "First name", max_length=50),
        "last_name": reader.text("last_name", "Last name", max_length=50),
        "email": reader.email("email", "Email"),
        "date_of_birth": reader.iso_date("date_of_birth", "Date of birth", latest=today()),
    }
    player = {
        "skill_rating": reader.integer("skill_rating", "Skill rating", required=False, minimum=1, maximum=10),
        "height_in": reader.integer("height_in", "Height", required=False, minimum=48, maximum=96),
    }
    phones = [line.strip() for line in (form.get("phones") or "").splitlines() if line.strip()]
    positions = form.getlist("positions")
    if any(p not in POSITIONS for p in positions):
        reader.errors["positions"] = "Choose positions from the list."
    reader.raise_if_errors()
    return person, player, phones, positions


def create_player(conn, form):
    person, player, phones, positions = _read_player_form(form)
    try:
        with transaction(conn):
            person_id = repo.insert_person(conn, person)
            repo.insert_player(conn, person_id, player)
            repo.replace_phones(conn, person_id, phones)
            repo.replace_positions(conn, person_id, positions)
        return person_id
    except sqlite3.IntegrityError as error:
        raise to_validation_error(error) from error


def update_player(conn, person_id, form):
    person, player, phones, positions = _read_player_form(form)
    try:
        with transaction(conn):
            repo.update_person(conn, person_id, person)
            repo.update_player(conn, person_id, player)
            repo.replace_phones(conn, person_id, phones)
            repo.replace_positions(conn, person_id, positions)
    except sqlite3.IntegrityError as error:
        raise to_validation_error(error) from error


def delete_player(conn, person_id):
    """Delete policy: blocked while the player is on a roster or has stat lines (that's
    league history). Otherwise the player row goes, and the person row goes too unless
    they're also a referee."""
    history = repo.count_history(conn, person_id)
    if history["roster_spots"] or history["stat_lines"]:
        raise ValidationError({
            "player": f"This player can't be deleted: they're on {history['roster_spots']} team "
                      f"roster(s) and have {history['stat_lines']} stat line(s). Remove them from "
                      "their teams first; players with stats are kept for the record."
        })
    with transaction(conn):
        repo.delete_player(conn, person_id)
        if not repo.is_referee(conn, person_id):
            repo.delete_person(conn, person_id)
