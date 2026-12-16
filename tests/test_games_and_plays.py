# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
import pytest

from app.services import games, plays as play_service
from app.validation import ValidationError
from tests.conftest import form

# Game 20 is a final game, Pick and Rollers (team 6) vs Backdoor Cutters (team 7).


def roster_player(conn, team_id):
    return conn.execute("SELECT player_id FROM roster WHERE team_id = ? ORDER BY player_id", (team_id,)).fetchone()[0]


def test_get_game_has_team_names(conn):
    game = games.get_game(conn, 20)
    assert game["home_team"] == "Pick and Rollers"
    assert game["away_team"] == "Backdoor Cutters"


def test_add_shot_and_read_log_in_order(conn, plays):
    shooter = roster_player(conn, 6)
    play_service.add_play(conn, plays, 20, form(type="shot", half=1, clock="19:40", player_id=shooter,
                                                 points=3, made="yes", distance_ft=24))
    play_service.add_play(conn, plays, 20, form(type="timeout", half=1, clock="19:10", team_id=7))
    log = play_service.list_plays(plays, 20)
    assert [p["seq"] for p in log] == [1, 2]
    assert log[0]["team_id"] == 6 and log[0]["points"] == 3 and log[0]["made"] is True
    assert "player_id" not in log[1]  # a timeout only stores what a timeout has


def test_play_validation(conn, plays):
    outsider = roster_player(conn, 9)  # not on either team in game 20
    with pytest.raises(ValidationError) as caught:
        play_service.add_play(conn, plays, 20, form(type="shot", half=3, clock="25:00", player_id=outsider, points=4))
    assert {"half", "clock", "player_id", "points"} <= set(caught.value.errors)


def test_substitution_players_must_be_on_the_same_team(conn, plays):
    with pytest.raises(ValidationError) as caught:
        play_service.add_play(conn, plays, 20, form(type="substitution", half=2, clock="10:00",
                                                     player_in=roster_player(conn, 6),
                                                     player_out=roster_player(conn, 7)))
    assert "same team" in caught.value.errors["player_out"]


def test_delete_one_play(conn, plays):
    play_service.add_play(conn, plays, 20, form(type="timeout", half=1, clock="05:00", team_id=6))
    play_service.delete_play(plays, 20, 1)
    assert play_service.list_plays(plays, 20) == []


def test_deleting_game_deletes_its_stat_lines_and_play_log(conn, plays):
    play_service.add_play(conn, plays, 20, form(type="timeout", half=1, clock="05:00", team_id=6))
    play_service.add_play(conn, plays, 24, form(type="timeout", half=1, clock="05:00", team_id=6))
    games.delete_game(conn, plays, 20)
    assert games.get_game(conn, 20) is None
    assert conn.execute("SELECT COUNT(*) FROM stat_line WHERE game_id = 20").fetchone()[0] == 0
    assert play_service.list_plays(plays, 20) == []
    assert len(play_service.list_plays(plays, 24)) == 1  # other games untouched
