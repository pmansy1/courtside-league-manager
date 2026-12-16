# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
from flask import Blueprint, render_template

from app.db import get_db

bp = Blueprint("home", __name__)


@bp.get("/")
def index():
    conn = get_db()
    counts = conn.execute(
        """
        SELECT (SELECT COUNT(*) FROM team)   AS teams,
               (SELECT COUNT(*) FROM player) AS players,
               (SELECT COUNT(*) FROM game WHERE status = 'scheduled') AS upcoming_games,
               (SELECT COUNT(*) FROM game WHERE status = 'final')     AS final_games
        """
    ).fetchone()
    return render_template("home.html", counts=dict(counts))
