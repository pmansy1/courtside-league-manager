# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
import pytest

from app.services import players
from app.validation import ValidationError
from tests.conftest import form


def new_player(**overrides):
    fields = {
        "first_name": "Jordan",
        "last_name": "Reyes",
        "email": "jordan.reyes@example.com",
        "date_of_birth": "1995-04-12",
        "phones": "860-555-0101\n860-555-0102",
        "skill_rating": "7",
        "height_in": "74",
        "positions": ["PG", "SG"],
    }
    fields.update(overrides)
    return form(**fields)


def test_search_players_by_name(conn):
    results = players.list_players(conn, search="marsh")
    assert [p["person_id"] for p in results] == [53]


def test_create_player_writes_person_player_phones_and_positions(conn):
    person_id = players.create_player(conn, new_player())
    player = players.get_player(conn, person_id)
    assert player["first_name"] == "Jordan"
    assert player["phones"] == ["860-555-0101", "860-555-0102"]
    assert player["positions"] == ["PG", "SG"]
    assert player["skill_rating"] == 7


def test_create_player_validation_messages(conn):
    bad = new_player(first_name="", email="not-an-email", date_of_birth="2026-02-30",
                     skill_rating="11", positions=["XX"])
    with pytest.raises(ValidationError) as caught:
        players.create_player(conn, bad)
    assert set(caught.value.errors) == {"first_name", "email", "date_of_birth", "skill_rating", "positions"}


def test_duplicate_email_is_a_friendly_error(conn):
    taken = conn.execute("SELECT email FROM person WHERE person_id = 53").fetchone()[0]
    with pytest.raises(ValidationError) as caught:
        players.create_player(conn, new_player(email=taken))
    assert "already" in caught.value.errors["email"]


def test_failed_create_rolls_back_every_table(conn):
    """The transaction: a bad phone number after the person row is written undoes it all."""
    before = conn.execute("SELECT COUNT(*) FROM person").fetchone()[0]
    with pytest.raises(ValidationError):
        players.create_player(conn, new_player(phones="860-555-0101\n860-555-0101"))
    assert conn.execute("SELECT COUNT(*) FROM person").fetchone()[0] == before


def test_update_player_replaces_phones_and_positions(conn):
    person_id = players.create_player(conn, new_player())
    players.update_player(conn, person_id, new_player(phones="203-555-0199", positions=["C"], height_in=""))
    player = players.get_player(conn, person_id)
    assert player["phones"] == ["203-555-0199"]
    assert player["positions"] == ["C"]
    assert player["height_in"] is None


def test_delete_free_agent(conn):
    players.delete_player(conn, 53)
    assert players.get_player(conn, 53) is None


def test_delete_player_with_team_or_stats_is_blocked(conn):
    with_stats = conn.execute("SELECT player_id FROM stat_line LIMIT 1").fetchone()[0]
    with pytest.raises(ValidationError) as caught:
        players.delete_player(conn, with_stats)
    assert "team" in caught.value.errors["player"] or "stat" in caught.value.errors["player"]


def test_deleting_player_who_is_also_referee_keeps_the_referee(conn):
    # person 12 is both; clear their history first so the delete is allowed
    conn.execute("DELETE FROM stat_line WHERE player_id = 12")
    conn.execute("DELETE FROM roster WHERE player_id = 12")
    players.delete_player(conn, 12)
    assert players.get_player(conn, 12) is None
    assert conn.execute("SELECT COUNT(*) FROM referee WHERE person_id = 12").fetchone()[0] == 1
