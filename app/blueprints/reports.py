# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
from flask import Blueprint, render_template, request

from app.db import get_db
from app.services import reports as service

bp = Blueprint("reports", __name__, url_prefix="/reports")


def _render(template, name, report):
    title, description = service.REPORTS[name]
    return render_template(template, title=title, description=description, **report)


@bp.get("")
def index():
    return render_template("reports/index.html", reports=service.REPORTS)


@bp.get("/standings")
def standings():
    return _render("reports/standings.html", "standings", service.standings(get_db(), request.args))


@bp.get("/scoring-leaders")
def scoring_leaders():
    return _render("reports/scoring_leaders.html", "scoring_leaders",
                   service.scoring_leaders(get_db(), request.args))


@bp.get("/referee-workload")
def referee_workload():
    return _render("reports/referee_workload.html", "referee_workload",
                   service.referee_workload(get_db(), request.args))


@bp.get("/free-courts")
def free_courts():
    return _render("reports/free_courts.html", "free_courts", service.free_courts(get_db(), request.args))
