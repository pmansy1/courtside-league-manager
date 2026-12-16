# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
import pytest

from app.services import seasons
from app.validation import ValidationError
from tests.conftest import form

# Seed facts: season 1 "Spring 2026" (division 1, teams 1-4); season 2 "Fall 2026"
# (divisions 2 Competitive and 3 Recreational).

WINTER = dict(name="Winter 2027", start_date="2027-01-07", end_date="2027-03-18", team_fee="725")


def test_list_seasons_with_counts_and_search(conn):
    fall = seasons.list_seasons(conn, search="fall")
    assert [s["season_id"] for s in fall] == [2]
    assert fall[0]["division_count"] == 2
    assert fall[0]["team_count"] == 8


def test_create_and_read_season(conn):
    season_id = seasons.create_season(conn, form(**WINTER))
    season = seasons.get_season(conn, season_id)
    assert season["name"] == "Winter 2027"
    assert season["team_fee"] == 725
    assert season["divisions"] == []


def test_season_validation(conn):
    with pytest.raises(ValidationError) as caught:
        seasons.create_season(conn, form(name="", start_date="2027-02-30", end_date="soon", team_fee="-5"))
    assert set(caught.value.errors) == {"name", "start_date", "end_date", "team_fee"}


def test_end_date_must_be_after_start(conn):
    with pytest.raises(ValidationError) as caught:
        seasons.create_season(conn, form(**{**WINTER, "end_date": "2027-01-07"}))
    assert "after" in caught.value.errors["end_date"]


def test_duplicate_season_name_is_a_friendly_error(conn):
    with pytest.raises(ValidationError) as caught:
        seasons.create_season(conn, form(**{**WINTER, "name": "Fall 2026"}))
    assert "already" in caught.value.errors["name"]


def test_update_season(conn):
    seasons.update_season(conn, 2, form(name="Fall 2026", start_date="2026-09-24",
                                        end_date="2026-12-17", team_fee="700.50"))
    season = seasons.get_season(conn, 2)
    assert season["end_date"] == "2026-12-17"
    assert season["team_fee"] == 700.5


def test_season_with_divisions_cannot_be_deleted(conn):
    with pytest.raises(ValidationError) as caught:
        seasons.delete_season(conn, 2)
    assert "division" in caught.value.errors["season"]
    assert seasons.get_season(conn, 2) is not None


def test_empty_season_can_be_deleted(conn):
    season_id = seasons.create_season(conn, form(**WINTER))
    seasons.delete_season(conn, season_id)
    assert seasons.get_season(conn, season_id) is None


def test_add_and_remove_division(conn):
    season_id = seasons.create_season(conn, form(**WINTER))
    seasons.add_division(conn, season_id, form(name="Open", skill_tier="B"))
    divisions = seasons.get_season(conn, season_id)["divisions"]
    assert [(d["name"], d["skill_tier"], d["team_count"]) for d in divisions] == [("Open", "B", 0)]
    seasons.remove_division(conn, season_id, divisions[0]["division_id"])
    assert seasons.get_season(conn, season_id)["divisions"] == []


def test_division_validation_and_duplicates(conn):
    with pytest.raises(ValidationError) as caught:
        seasons.add_division(conn, 2, form(name="", skill_tier="Z"))
    assert set(caught.value.errors) == {"division_name", "skill_tier"}
    with pytest.raises(ValidationError) as caught:
        seasons.add_division(conn, 2, form(name="Competitive", skill_tier="A"))
    assert "already" in caught.value.errors["division_name"]


def test_division_with_teams_cannot_be_removed(conn):
    with pytest.raises(ValidationError) as caught:
        seasons.remove_division(conn, 2, 2)
    assert "teams" in caught.value.errors["division"]
