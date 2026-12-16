# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
import pytest

from app.services import games, plays as play_service
from app.validation import ValidationError
from tests.conftest import form

# Seed facts: game 24 is scheduled, team 6 vs team 5, Elm Street (venue 1) court 1,
# referee 56, 2026-11-12 19:00. Teams 5-12 are Fall 2026; team 1 is Spring 2026.
# Game 20 is final and has stat lines. Team 9 has no game at either of those times.


def game_form(**changes):
    fields = dict(home_team_id=6, away_team_id=8, court="2:1", referee_id=55,
                  scheduled_at="2026-12-03T19:00", status="scheduled", home_score="", away_score="")
    return form(**{**fields, **changes})


def test_create_and_read_game(conn):
    game_id = games.create_game(conn, game_form())
    game = games.get_game(conn, game_id)
    assert (game["home_team"], game["away_team"]) == ("Pick and Rollers", "Fast Break Union")
    assert (game["venue_id"], game["court_number"]) == (2, 1)
    assert game["scheduled_at"] == "2026-12-03 19:00"
    assert game["season_name"] == "Fall 2026"


def test_referee_is_optional(conn):
    game_id = games.create_game(conn, game_form(referee_id=""))
    assert games.get_game(conn, game_id)["referee_id"] is None


def test_game_field_validation(conn):
    with pytest.raises(ValidationError) as caught:
        games.create_game(conn, game_form(home_team_id="", away_team_id="999", court="9:9",
                                          referee_id="1", scheduled_at="Thursday", status="maybe"))
    assert set(caught.value.errors) == {"home_team_id", "away_team_id", "court", "referee_id",
                                        "scheduled_at", "status"}


def test_a_team_cannot_play_itself(conn):
    with pytest.raises(ValidationError) as caught:
        games.create_game(conn, game_form(away_team_id=6))
    assert "itself" in caught.value.errors["away_team_id"]


def test_teams_must_be_in_the_same_season(conn):
    with pytest.raises(ValidationError) as caught:
        games.create_game(conn, game_form(away_team_id=1))
    assert "same season" in caught.value.errors["away_team_id"]


def test_final_game_needs_two_different_scores(conn):
    with pytest.raises(ValidationError) as caught:
        games.create_game(conn, game_form(status="final", home_score="61", away_score=""))
    assert "away_score" in caught.value.errors
    with pytest.raises(ValidationError) as caught:
        games.create_game(conn, game_form(status="final", home_score="61", away_score="61"))
    assert "tie" in caught.value.errors["away_score"]


def test_unplayed_game_has_no_scores(conn):
    with pytest.raises(ValidationError) as caught:
        games.create_game(conn, game_form(status="scheduled", home_score="50", away_score="40"))
    assert "blank" in caught.value.errors["home_score"]


def test_court_already_booked_is_a_friendly_error(conn):
    with pytest.raises(ValidationError) as caught:
        games.create_game(conn, game_form(home_team_id=10, away_team_id=11, court="1:1", referee_id="",
                                          scheduled_at="2026-11-12 19:00"))
    assert "court" in caught.value.errors["court"].lower()


def test_referee_already_booked_is_a_friendly_error(conn):
    with pytest.raises(ValidationError) as caught:
        games.create_game(conn, game_form(home_team_id=10, away_team_id=11, court="3:2",
                                          referee_id=56, scheduled_at="2026-11-12 19:00"))
    assert "referee" in caught.value.errors["referee_id"].lower()


def test_team_already_playing_at_that_time(conn):
    with pytest.raises(ValidationError) as caught:
        games.create_game(conn, game_form(court="3:2", referee_id="", scheduled_at="2026-11-12 19:00"))
    assert "Pick and Rollers" in caught.value.errors["home_team_id"]


def test_record_a_final_score(conn, plays):
    games.update_game(conn, plays, 24, game_form(away_team_id=5, court="1:1", referee_id=56,
                                                 scheduled_at="2026-11-12 19:00", status="final",
                                                 home_score="70", away_score="65"))
    game = games.get_game(conn, 24)
    assert (game["status"], game["home_score"], game["away_score"]) == ("final", 70, 65)


def test_teams_cannot_change_once_a_game_has_stat_lines(conn, plays):
    with pytest.raises(ValidationError) as caught:
        games.update_game(conn, plays, 20, game_form(home_team_id=6, away_team_id=9, court="1:2",
                                                     referee_id=54, scheduled_at="2026-10-29 19:00",
                                                     status="final", home_score="80", away_score="52"))
    assert "stat lines" in caught.value.errors["form"]


def test_teams_cannot_change_once_a_game_has_plays(conn, plays):
    team_6_player = conn.execute("SELECT player_id FROM roster WHERE team_id = 6 LIMIT 1").fetchone()[0]
    play_service.add_play(conn, plays, 24, form(type="foul", half=1, clock="10:00",
                                                player_id=team_6_player, foul_type="personal"))
    with pytest.raises(ValidationError) as caught:
        games.update_game(conn, plays, 24, game_form(away_team_id=9, court="1:1", referee_id=56,
                                                     scheduled_at="2026-11-12 19:00"))
    assert "play-by-play" in caught.value.errors["form"]
