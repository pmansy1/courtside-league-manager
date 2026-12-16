# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
"""Play-by-play events. Each event type has its own fields, which is why these live in
a MongoDB document collection instead of a relational table (see docs/technical.md).

Every event is checked against SQLite before it is saved: the game must exist and
each player must be on the home or away roster. That keeps the two stores linked
by real relational keys."""

import re
from datetime import datetime, timezone

from app.repositories import games as games_repo
from app.repositories import plays as repo
from app.validation import FormReader, ValidationError

EVENT_TYPES = {"shot": "Shot", "foul": "Foul", "substitution": "Substitution", "timeout": "Timeout"}
FOUL_TYPES = ["personal", "shooting", "offensive", "technical", "flagrant"]
CLOCK_PATTERN = re.compile(r"^(20:00|[01]?\d:[0-5]\d)$")  # time left in a 20-minute half


def list_plays(collection, game_id):
    return repo.find_for_game(collection, game_id)


def delete_play(collection, game_id, seq):
    repo.delete_one(collection, game_id, seq)


def _read_common(reader):
    event_type = reader.choice("type", "Event type", set(EVENT_TYPES))
    half = reader.integer("half", "Half", minimum=1, maximum=2)
    clock = reader.text("clock", "Clock", max_length=5)
    if clock and not CLOCK_PATTERN.match(clock):
        reader.errors["clock"] = "Clock must be time left in the half, from 20:00 down to 00:00."
        clock = None
    return event_type, half, clock


def _roster_player(reader, field, label, roster):
    player_id = reader.integer(field, label)
    if player_id is not None and player_id not in roster:
        reader.errors[field] = f"{label} must be on the home or away team."
        return None
    return player_id


def _read_details(reader, form, event_type, game, roster):
    """Return only the fields this kind of event has."""
    if event_type == "shot":
        shooter = _roster_player(reader, "player_id", "Shooter", roster)
        points = reader.integer("points", "Points", minimum=1, maximum=3)
        distance = reader.integer("distance_ft", "Distance", required=False, minimum=0, maximum=94)
        details = {"player_id": shooter, "points": points, "made": form.get("made") == "yes"}
        if distance is not None:
            details["distance_ft"] = distance
        return details, roster.get(shooter)
    if event_type == "foul":
        fouler = _roster_player(reader, "player_id", "Player who fouled", roster)
        foul_type = reader.choice("foul_type", "Foul type", set(FOUL_TYPES))
        return {"player_id": fouler, "foul_type": foul_type}, roster.get(fouler)
    if event_type == "substitution":
        player_in = _roster_player(reader, "player_in", "Player coming in", roster)
        player_out = _roster_player(reader, "player_out", "Player going out", roster)
        if player_in and player_out and roster[player_in] != roster[player_out]:
            reader.errors["player_out"] = "Both players must be on the same team."
        return {"player_in": player_in, "player_out": player_out}, roster.get(player_in)
    team_ids = {str(game["home_team_id"]), str(game["away_team_id"])}
    team = reader.choice("team_id", "Team", team_ids)
    return {}, int(team) if team else None


def add_play(conn, collection, game_id, form):
    game = games_repo.find_by_id(conn, game_id)
    if game is None:
        raise ValidationError({"game": "That game doesn't exist."})
    roster = {p["player_id"]: p["team_id"] for p in games_repo.find_game_players(conn, game_id)}

    reader = FormReader(form)
    event_type, half, clock = _read_common(reader)
    details, team_id = _read_details(reader, form, event_type, game, roster) if event_type else ({}, None)
    reader.raise_if_errors()

    event = {
        "game_id": game_id,
        "seq": repo.next_seq(collection, game_id),
        "type": event_type,
        "half": half,
        "clock": clock,
        "team_id": team_id,
        **details,
        "recorded_at": datetime.now(timezone.utc),
    }
    repo.insert(collection, event)
    return event
