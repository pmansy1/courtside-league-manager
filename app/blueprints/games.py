# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
from flask import Blueprint, flash, redirect, render_template, request, url_for
from pymongo.errors import PyMongoError

from app.blueprints.forms import found_or_404, optional_int_arg
from app.db import get_db
from app.mongo import get_plays_collection
from app.services import game_form
from app.services import games as service
from app.services import plays as play_service
from app.services import teams as team_service
from app.validation import ValidationError

bp = Blueprint("games", __name__, url_prefix="/games")

MONGO_DOWN = "The play-by-play log is unavailable right now (can't reach MongoDB). Is it running?"


@bp.get("")
def list_games():
    conn = get_db()
    season_id = optional_int_arg("season_id")
    status = request.args.get("status", "")
    return render_template(
        "games/list.html",
        games=service.list_games(conn, season_id=season_id, status=status or None),
        seasons=team_service.season_choices(conn),
        season_id=season_id,
        status=status,
    )


def _render_form(game, errors=None, status=200):
    return render_template("games/form.html", game=game, errors=errors or {},
                           court_value=game_form.court_value, **game_form.choices(get_db())), status


def _form_values(game):
    """Turn a stored game into the values the form shows."""
    return {**game, "court": game_form.court_value(game["venue_id"], game["court_number"]),
            "scheduled_at": game["scheduled_at"].replace(" ", "T")}


@bp.route("/new", methods=["GET", "POST"])
def create_game():
    if request.method == "GET":
        return _render_form({"status": "scheduled"})
    try:
        game_id = service.create_game(get_db(), request.form)
    except ValidationError as error:
        return _render_form(request.form, error.errors, 400)
    flash("Game scheduled.", "success")
    return redirect(url_for("games.detail", game_id=game_id))


@bp.route("/<int:game_id>/edit", methods=["GET", "POST"])
def edit(game_id):
    conn = get_db()
    game = found_or_404(service.get_game(conn, game_id))
    if request.method == "GET":
        return _render_form(_form_values(game))
    try:
        service.update_game(conn, get_plays_collection(), game_id, request.form)
    except ValidationError as error:
        return _render_form({**request.form, "game_id": game_id}, error.errors, 400)
    except PyMongoError:
        flash(MONGO_DOWN + " The game was not saved.", "error")
        return redirect(url_for("games.detail", game_id=game_id))
    flash("Game saved.", "success")
    return redirect(url_for("games.detail", game_id=game_id))


def _render_detail(game_id, errors=None, form=None, status=200):
    conn = get_db()
    game = found_or_404(service.get_game(conn, game_id))
    try:
        plays, mongo_error = play_service.list_plays(get_plays_collection(), game_id), None
    except PyMongoError:
        plays, mongo_error = [], MONGO_DOWN
    players = service.game_players(conn, game_id)
    return render_template(
        "games/detail.html", game=game, plays=plays, mongo_error=mongo_error,
        players=players, player_names={p["player_id"]: p for p in players},
        event_types=play_service.EVENT_TYPES, foul_types=play_service.FOUL_TYPES,
        errors=errors or {}, form=form or {},
    ), status


@bp.get("/<int:game_id>")
def detail(game_id):
    return _render_detail(game_id)


@bp.post("/<int:game_id>/plays")
def add_play(game_id):
    found_or_404(service.get_game(get_db(), game_id))
    try:
        play_service.add_play(get_db(), get_plays_collection(), game_id, request.form)
    except ValidationError as error:
        return _render_detail(game_id, error.errors, request.form, 400)
    except PyMongoError:
        flash(MONGO_DOWN, "error")
        return redirect(url_for("games.detail", game_id=game_id))
    flash("Play added.", "success")
    return redirect(url_for("games.detail", game_id=game_id) + "#log")


@bp.post("/<int:game_id>/plays/<int:seq>/delete")
def delete_play(game_id, seq):
    try:
        play_service.delete_play(get_plays_collection(), game_id, seq)
        flash("Play removed.", "success")
    except PyMongoError:
        flash(MONGO_DOWN, "error")
    return redirect(url_for("games.detail", game_id=game_id) + "#log")


@bp.post("/<int:game_id>/delete")
def delete(game_id):
    conn = get_db()
    found_or_404(service.get_game(conn, game_id))
    try:
        plays = get_plays_collection()
    except PyMongoError:
        # Refuse rather than delete the game and leave its log behind in MongoDB.
        flash(MONGO_DOWN + " The game was not deleted.", "error")
        return redirect(url_for("games.detail", game_id=game_id))
    warning = service.delete_game(conn, plays, game_id)
    flash(warning or "Game deleted, along with its stat lines and play-by-play log.",
          "error" if warning else "success")
    return redirect(url_for("games.list_games"))
