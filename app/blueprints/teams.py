# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.blueprints.forms import found_or_404, optional_int_arg
from app.db import get_db
from app.services import teams as service
from app.validation import ValidationError

bp = Blueprint("teams", __name__, url_prefix="/teams")


@bp.get("")
def list_teams():
    conn = get_db()
    search = request.args.get("q", "").strip()
    season_id = optional_int_arg("season_id")
    return render_template(
        "teams/list.html",
        teams=service.list_teams(conn, search=search, season_id=season_id),
        seasons=service.season_choices(conn),
        search=search,
        season_id=season_id,
    )


def _render_form(team, errors=None, status=200):
    return render_template(
        "teams/form.html", team=team, errors=errors or {},
        divisions=service.division_choices(get_db()),
    ), status


@bp.route("/new", methods=["GET", "POST"])
def create_team():
    if request.method == "GET":
        return _render_form({})
    try:
        team_id = service.create_team(get_db(), request.form)
    except ValidationError as error:
        return _render_form(request.form, error.errors, 400)
    flash("Team added.", "success")
    return redirect(url_for("teams.detail", team_id=team_id))


def _render_detail(conn, team, errors=None, form=None):
    """The team page; after a roster error, `form` keeps what was entered so it can be fixed."""
    return render_template(
        "teams/detail.html", team=team, errors=errors or {}, form=form or {},
        roster=service.get_roster(conn, team["team_id"]),
        available=service.available_players(conn, team["team_id"]),
    )


@bp.get("/<int:team_id>")
def detail(team_id):
    conn = get_db()
    team = found_or_404(service.get_team(conn, team_id))
    return _render_detail(conn, team)


@bp.route("/<int:team_id>/edit", methods=["GET", "POST"])
def edit(team_id):
    conn = get_db()
    team = found_or_404(service.get_team(conn, team_id))
    if request.method == "GET":
        return _render_form(team)
    try:
        service.update_team(conn, team_id, request.form)
    except ValidationError as error:
        return _render_form({**request.form, "team_id": team_id}, error.errors, 400)
    flash("Team saved.", "success")
    return redirect(url_for("teams.detail", team_id=team_id))


@bp.post("/<int:team_id>/delete")
def delete(team_id):
    conn = get_db()
    team = found_or_404(service.get_team(conn, team_id))
    try:
        service.delete_team(conn, team_id)
    except ValidationError as error:
        flash(error.errors["team"], "error")
        return redirect(url_for("teams.detail", team_id=team_id))
    flash(f"Deleted {team['name']} and its roster.", "success")
    return redirect(url_for("teams.list_teams"))


@bp.post("/<int:team_id>/roster")
def add_roster_player(team_id):
    conn = get_db()
    team = found_or_404(service.get_team(conn, team_id))
    try:
        service.add_roster_player(conn, team_id, request.form)
    except ValidationError as error:
        return _render_detail(conn, team, error.errors, request.form), 400
    flash("Player added to the roster.", "success")
    return redirect(url_for("teams.detail", team_id=team_id))


@bp.post("/<int:team_id>/roster/<int:player_id>/remove")
def remove_roster_player(team_id, player_id):
    found_or_404(service.get_team(get_db(), team_id))
    service.remove_roster_player(get_db(), team_id, player_id)
    flash("Player removed from the roster.", "success")
    return redirect(url_for("teams.detail", team_id=team_id))
