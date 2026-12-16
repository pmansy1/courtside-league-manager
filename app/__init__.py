# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
"""Courtside: a Flask web app for an adult rec basketball league.

The application factory wires the two stores (SQLite and MongoDB) and the page
blueprints together. Settings come from environment variables so nothing secret
or machine-specific lives in the code.
"""

import logging
import os

from flask import Flask, render_template

from app import db, mongo
from app.blueprints import games, home, players, reports, seasons, teams

DEFAULT_SETTINGS = {
    "DATABASE": None,  # filled in below, inside the instance folder
    "MONGO_URI": "mongodb://localhost:27017",
    "MONGO_DB": "courtside",
    "SECRET_KEY": "dev-only-not-secret",  # only signs flash messages; no logins exist
}


def create_app(overrides=None):
    app = Flask(__name__, instance_relative_config=True)
    os.makedirs(app.instance_path, exist_ok=True)

    app.config.from_mapping(
        DEFAULT_SETTINGS,
        DATABASE=os.path.join(app.instance_path, "courtside.db"),
    )
    app.config.from_prefixed_env("COURTSIDE")  # e.g. COURTSIDE_MONGO_URI
    if overrides:
        app.config.from_mapping(overrides)

    logging.basicConfig(level=logging.INFO)

    db.init_app(app)
    mongo.init_app(app)

    for blueprint in (home.bp, seasons.bp, teams.bp, players.bp, games.bp, reports.bp):
        app.register_blueprint(blueprint)

    register_error_pages(app)
    return app


def register_error_pages(app):
    @app.errorhandler(404)
    def not_found(_error):
        return render_template("error.html", message="That page or record doesn't exist."), 404

    @app.errorhandler(500)
    def server_error(error):
        app.logger.exception("Unhandled error: %s", error)
        return render_template("error.html", message="Something went wrong on our side."), 500
