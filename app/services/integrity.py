# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
"""Turn SQLite constraint errors into messages a user can act on.

Validation in the services catches most bad input first. These are the rules
only the database can check (uniqueness, the roster trigger), plus a safety net
so a raw database error never reaches a page.
"""

import logging
import sqlite3

from app.validation import ValidationError

log = logging.getLogger(__name__)

# (text in SQLite's error message, form field, message shown to the user)
KNOWN_VIOLATIONS = [
    ("team.division_id, team.name", "name", "There's already a team with that name in this division."),
    ("roster.team_id, roster.jersey_number", "jersey_number", "Someone on this team already wears that jersey number."),
    ("roster.team_id, roster.player_id", "player_id", "That player is already on this team."),
    ("already on a team this season", "player_id", "That player is already on a team this season."),
    ("season.name", "name", "There's already a season with that name."),
    ("division.season_id, division.name", "division_name", "This season already has a division with that name."),
    ("game.venue_id, game.court_number, game.scheduled_at", "court", "There's already a game on that court at that time."),
    ("game.referee_id, game.scheduled_at", "referee_id", "That referee is already working another game at that time."),
    ("person.email", "email", "Another person already uses that email address."),
    ("person_phone.person_id, person_phone.phone", "phones", "A phone number is listed twice."),
]


def to_validation_error(error: sqlite3.IntegrityError) -> ValidationError:
    text = str(error)
    for needle, field, message in KNOWN_VIOLATIONS:
        if needle in text:
            return ValidationError({field: message})
    log.warning("Unmapped integrity error: %s", text)
    return ValidationError({"form": "That change breaks one of the league's data rules, so it wasn't saved."})
