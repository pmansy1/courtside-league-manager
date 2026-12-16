# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
import pytest

from app.services import teams
from app.validation import ValidationError
from tests.conftest import form

# Seed facts used below: team 6 "Pick and Rollers" is in division 2 (Fall 2026) and
# has games; player 53 (Leo Marsh) is a free agent with no stats.


def test_list_filters_by_name_and_season(conn):
    fall = teams.list_teams(conn, search="glass", season_id=2)
    assert [t["team_id"] for t in fall] == [5]
    assert fall[0]["season_name"] == "Fall 2026"


def test_create_and_read_team(conn):
    team_id = teams.create_team(conn, form(name="Swish City", division_id=3, jersey_color="Teal"))
    team = teams.get_team(conn, team_id)
    assert team["name"] == "Swish City"
    assert team["division_name"] == "Recreational"


def test_create_requires_name_and_division(conn):
    with pytest.raises(ValidationError) as caught:
        teams.create_team(conn, form(name="  ", division_id=""))
    assert set(caught.value.errors) == {"name", "division_id"}


def test_duplicate_name_in_division_is_a_friendly_error(conn):
    with pytest.raises(ValidationError) as caught:
        teams.create_team(conn, form(name="Pick and Rollers", division_id=2))
    assert "already" in caught.value.errors["name"]


def test_update_team(conn):
    teams.update_team(conn, 9, form(name="Weekend Warriors II", division_id=3, jersey_color=""))
    assert teams.get_team(conn, 9)["name"] == "Weekend Warriors II"
    assert teams.get_team(conn, 9)["jersey_color"] is None


def test_delete_team_with_games_is_blocked(conn):
    with pytest.raises(ValidationError) as caught:
        teams.delete_team(conn, 6)
    assert "games" in caught.value.errors["team"]
    assert teams.get_team(conn, 6) is not None


def test_delete_team_without_games_removes_roster(conn):
    team_id = teams.create_team(conn, form(name="Temp", division_id=3))
    teams.add_roster_player(conn, team_id, form(player_id=53, jersey_number=4))
    teams.delete_team(conn, team_id)
    assert teams.get_team(conn, team_id) is None
    assert conn.execute("SELECT COUNT(*) FROM roster WHERE team_id = ?", (team_id,)).fetchone()[0] == 0


def test_add_and_remove_roster_player(conn):
    teams.add_roster_player(conn, 9, form(player_id=53, jersey_number=99))
    assert 53 in [p["player_id"] for p in teams.get_roster(conn, 9)]
    teams.remove_roster_player(conn, 9, 53)
    assert 53 not in [p["player_id"] for p in teams.get_roster(conn, 9)]


def test_roster_rejects_taken_jersey_number(conn):
    taken = teams.get_roster(conn, 9)[0]["jersey_number"]
    with pytest.raises(ValidationError) as caught:
        teams.add_roster_player(conn, 9, form(player_id=53, jersey_number=taken))
    assert "jersey" in caught.value.errors["jersey_number"].lower()


def test_roster_rejects_second_team_same_season(conn):
    on_team_6 = teams.get_roster(conn, 6)[0]["player_id"]
    with pytest.raises(ValidationError) as caught:
        teams.add_roster_player(conn, 9, form(player_id=on_team_6, jersey_number=98))
    assert "already on a team" in caught.value.errors["player_id"]


def test_available_players_excludes_players_already_on_a_team_this_season(conn):
    available = [p["person_id"] for p in teams.available_players(conn, 9)]
    assert 53 in available
    assert teams.get_roster(conn, 6)[0]["player_id"] not in available
