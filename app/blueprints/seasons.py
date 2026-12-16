# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.blueprints.forms import found_or_404
from app.db import get_db
from app.services import seasons as service
from app.validation import ValidationError

bp = Blueprint("seasons", __name__, url_prefix="/seasons")


@bp.get("")
def list_seasons():
    search = request.args.get("q", "").strip()
    return render_template("seasons/list.html", seasons=service.list_seasons(get_db(), search=search),
                           search=search)


def _render_form(season, errors=None, status=200):
    return render_template("seasons/form.html", season=season, errors=errors or {}), status


def _render_detail(season, errors=None, form=None, status=200):
    return render_template("seasons/detail.html", season=season, errors=errors or {}, form=form or {},
                           skill_tiers=service.SKILL_TIERS), status


@bp.route("/new", methods=["GET", "POST"])
def create_season():
    if request.method == "GET":
        return _render_form({})
    try:
        season_id = service.create_season(get_db(), request.form)
    except ValidationError as error:
        return _render_form(request.form, error.errors, 400)
    flash("Season added. Next, add its divisions.", "success")
    return redirect(url_for("seasons.detail", season_id=season_id))


@bp.get("/<int:season_id>")
def detail(season_id):
    return _render_detail(found_or_404(service.get_season(get_db(), season_id)))


@bp.route("/<int:season_id>/edit", methods=["GET", "POST"])
def edit(season_id):
    conn = get_db()
    season = found_or_404(service.get_season(conn, season_id))
    if request.method == "GET":
        return _render_form(season)
    try:
        service.update_season(conn, season_id, request.form)
    except ValidationError as error:
        return _render_form({**request.form, "season_id": season_id}, error.errors, 400)
    flash("Season saved.", "success")
    return redirect(url_for("seasons.detail", season_id=season_id))


@bp.post("/<int:season_id>/delete")
def delete(season_id):
    conn = get_db()
    season = found_or_404(service.get_season(conn, season_id))
    try:
        service.delete_season(conn, season_id)
    except ValidationError as error:
        flash(error.errors["season"], "error")
        return redirect(url_for("seasons.detail", season_id=season_id))
    flash(f"Deleted {season['name']}.", "success")
    return redirect(url_for("seasons.list_seasons"))


@bp.post("/<int:season_id>/divisions")
def add_division(season_id):
    conn = get_db()
    season = found_or_404(service.get_season(conn, season_id))
    try:
        service.add_division(conn, season_id, request.form)
    except ValidationError as error:
        return _render_detail(season, error.errors, request.form, 400)
    flash("Division added.", "success")
    return redirect(url_for("seasons.detail", season_id=season_id))


@bp.post("/<int:season_id>/divisions/<int:division_id>/remove")
def remove_division(season_id, division_id):
    conn = get_db()
    found_or_404(service.get_season(conn, season_id))
    try:
        service.remove_division(conn, season_id, division_id)
        flash("Division removed.", "success")
    except ValidationError as error:
        flash(error.errors["division"], "error")
    return redirect(url_for("seasons.detail", season_id=season_id))
