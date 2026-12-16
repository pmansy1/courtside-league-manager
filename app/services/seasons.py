# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
"""Season and division rules: validation, delete policy, and friendly errors.

A season is split into divisions, and teams belong to a division. Deletes are
blocked rather than cascaded (the schema uses ON DELETE RESTRICT): removing a
season or division that still has teams would erase league history.
"""

import sqlite3

from app.repositories import seasons as repo
from app.services.integrity import to_validation_error
from app.validation import FormReader, ValidationError

SKILL_TIERS = {"A": "A (most competitive)", "B": "B", "C": "C (most relaxed)"}


def list_seasons(conn, search=""):
    return repo.find_all(conn, search=search)


def get_season(conn, season_id):
    season = repo.find_by_id(conn, season_id)
    if season is None:
        return None
    return {**season, "divisions": repo.find_divisions(conn, season_id)}


def _read_season_form(form):
    reader = FormReader(form)
    season = {
        "name": reader.text("name", "Season name", max_length=40),
        "start_date": reader.iso_date("start_date", "Start date"),
        "end_date": reader.iso_date("end_date", "End date"),
        "team_fee": reader.money("team_fee", "Team fee"),
    }
    if season["start_date"] and season["end_date"] and season["end_date"] <= season["start_date"]:
        reader.errors["end_date"] = "End date must be after the start date."
    reader.raise_if_errors()
    return season


def create_season(conn, form):
    season = _read_season_form(form)
    try:
        return repo.insert(conn, season)
    except sqlite3.IntegrityError as error:
        raise to_validation_error(error) from error


def update_season(conn, season_id, form):
    season = _read_season_form(form)
    try:
        repo.update(conn, season_id, season)
    except sqlite3.IntegrityError as error:
        raise to_validation_error(error) from error


def delete_season(conn, season_id):
    """Delete policy: blocked while the season has divisions (remove those first)."""
    divisions = len(repo.find_divisions(conn, season_id))
    if divisions:
        raise ValidationError({
            "season": f"This season can't be deleted because it has {divisions} "
                      f"division{'s' if divisions != 1 else ''}. Remove its divisions first."
        })
    repo.delete(conn, season_id)


def add_division(conn, season_id, form):
    reader = FormReader(form)
    name = reader.text("name", "Division name", max_length=40)
    if "name" in reader.errors:  # the season form also has a "name" field, so key it apart
        reader.errors["division_name"] = reader.errors.pop("name")
    skill_tier = reader.choice("skill_tier", "Skill tier", set(SKILL_TIERS))
    reader.raise_if_errors()
    try:
        repo.insert_division(conn, season_id, name, skill_tier)
    except sqlite3.IntegrityError as error:
        raise to_validation_error(error) from error


def remove_division(conn, season_id, division_id):
    """Delete policy: a division that still has teams is blocked."""
    division = repo.find_division(conn, season_id, division_id)
    if division is None:
        raise ValidationError({"division": "That division isn't part of this season."})
    teams = next(d["team_count"] for d in repo.find_divisions(conn, season_id) if d["division_id"] == division_id)
    if teams:
        raise ValidationError({
            "division": f"{division['name']} can't be removed because it has {teams} "
                        f"team{'s' if teams != 1 else ''}. Move or delete those teams first."
        })
    repo.delete_division(conn, division_id)
