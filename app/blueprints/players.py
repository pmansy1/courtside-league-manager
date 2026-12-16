# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.blueprints.forms import found_or_404
from app.db import get_db
from app.services import players as service
from app.validation import ValidationError

bp = Blueprint("players", __name__, url_prefix="/players")


@bp.get("")
def list_players():
    search = request.args.get("q", "").strip()
    return render_template(
        "players/list.html", players=service.list_players(get_db(), search=search), search=search
    )


def _form_values(player):
    """Shape a saved player (or a submitted form) the way the form template reads it."""
    if hasattr(player, "getlist"):  # a submitted form
        return {**player.to_dict(), "positions": player.getlist("positions")}
    return {**player, "phones": "\n".join(player.get("phones", []))}


def _render_form(player, errors=None, status=200):
    return render_template(
        "players/form.html", player=player, errors=errors or {},
        positions=service.POSITIONS, position_names=service.POSITION_NAMES,
    ), status


@bp.route("/new", methods=["GET", "POST"])
def create_player():
    if request.method == "GET":
        return _render_form({"positions": []})
    try:
        person_id = service.create_player(get_db(), request.form)
    except ValidationError as error:
        return _render_form(_form_values(request.form), error.errors, 400)
    flash("Player added.", "success")
    return redirect(url_for("players.detail", person_id=person_id))


@bp.get("/<int:person_id>")
def detail(person_id):
    player = found_or_404(service.get_player(get_db(), person_id))
    return render_template("players/detail.html", player=player, position_names=service.POSITION_NAMES)


@bp.route("/<int:person_id>/edit", methods=["GET", "POST"])
def edit(person_id):
    conn = get_db()
    player = found_or_404(service.get_player(conn, person_id))
    if request.method == "GET":
        return _render_form(_form_values(player))
    try:
        service.update_player(conn, person_id, request.form)
    except ValidationError as error:
        return _render_form({**_form_values(request.form), "person_id": person_id}, error.errors, 400)
    flash("Player saved.", "success")
    return redirect(url_for("players.detail", person_id=person_id))


@bp.post("/<int:person_id>/delete")
def delete(person_id):
    conn = get_db()
    player = found_or_404(service.get_player(conn, person_id))
    try:
        service.delete_player(conn, person_id)
    except ValidationError as error:
        flash(error.errors["player"], "error")
        return redirect(url_for("players.detail", person_id=person_id))
    flash(f"Deleted {player['first_name']} {player['last_name']}.", "success")
    return redirect(url_for("players.list_players"))
