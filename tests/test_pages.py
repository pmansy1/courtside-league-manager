# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
"""End-to-end checks through the web pages: forms post, errors show, pages render."""


def test_pages_render(client):
    for url in ["/", "/teams", "/teams/6", "/teams/new", "/players", "/players/53",
                "/players/new", "/games", "/games/20"]:
        response = client.get(url)
        assert response.status_code == 200, url


def test_missing_record_is_a_404_page(client):
    response = client.get("/teams/9999")
    assert response.status_code == 404
    assert b"doesn&#39;t exist" in response.data


def test_create_team_through_the_form(client):
    response = client.post("/teams/new", data={"name": "Swish City", "division_id": "3"}, follow_redirects=True)
    assert b"Swish City" in response.data
    assert b"Team added" in response.data


def test_invalid_team_form_shows_message_not_database_error(client):
    response = client.post("/teams/new", data={"name": "Pick and Rollers", "division_id": "2"})
    assert response.status_code == 400
    assert b"already a team" in response.data
    assert b"IntegrityError" not in response.data


def test_blocked_delete_explains_why(client):
    response = client.post("/teams/6/delete", follow_redirects=True)
    assert b"games" in response.data
    assert client.get("/teams/6").status_code == 200


def test_play_by_play_through_the_form(client, conn):
    team_6_player = conn.execute("SELECT player_id FROM roster WHERE team_id = 6 LIMIT 1").fetchone()[0]
    response = client.post("/games/20/plays", data={"type": "foul", "half": "2", "clock": "08:15",
                                                    "player_id": team_6_player, "foul_type": "shooting"},
                           follow_redirects=True)
    assert b"shooting" in response.data


def test_season_and_game_pages_render(client):
    for url in ["/seasons", "/seasons/2", "/seasons/new", "/seasons/2/edit", "/games/new", "/games/24/edit"]:
        response = client.get(url)
        assert response.status_code == 200, url


def test_create_season_and_division_through_the_forms(client):
    response = client.post("/seasons/new", data={"name": "Winter 2027", "start_date": "2027-01-07",
                                                 "end_date": "2027-03-18", "team_fee": "725"},
                           follow_redirects=True)
    assert b"Season added" in response.data
    season_url = response.request.path
    response = client.post(season_url + "/divisions", data={"name": "Open", "skill_tier": "B"},
                           follow_redirects=True)
    assert b"Division added" in response.data


def test_schedule_game_through_the_form(client):
    response = client.post("/games/new", data={"home_team_id": "6", "away_team_id": "8", "court": "2:1",
                                               "referee_id": "55", "scheduled_at": "2026-12-03T19:00",
                                               "status": "scheduled"}, follow_redirects=True)
    assert b"Game scheduled" in response.data
    assert b"Fast Break Union" in response.data


def test_double_booked_court_shows_message_not_database_error(client):
    response = client.post("/games/new", data={"home_team_id": "10", "away_team_id": "11", "court": "1:1",
                                               "scheduled_at": "2026-11-12T19:00", "status": "scheduled"})
    assert response.status_code == 400
    assert b"already a game on that court" in response.data


def test_report_pages_render(client):
    for url in ["/reports", "/reports/standings", "/reports/standings?season_id=1", "/reports/scoring-leaders",
                "/reports/referee-workload?min_games=1", "/reports/free-courts?at=2026-11-12T20:00"]:
        response = client.get(url)
        assert response.status_code == 200, url


def test_report_shows_results_and_filter_errors(client):
    assert b"Glass Cleaners" in client.get("/reports/standings").data
    response = client.get("/reports/free-courts?at=not-a-time")
    assert response.status_code == 200
    assert b"real date and time" in response.data


def test_roster_error_keeps_the_chosen_player_and_number(client):
    response = client.post("/teams/6/roster", data={"player_id": "53", "jersey_number": "8"})
    assert response.status_code == 400
    html = response.get_data(as_text=True)
    assert "already wears that jersey number" in html
    assert 'value="53" selected' in html
    assert 'name="jersey_number" min="0" max="99" value="8"' in html
