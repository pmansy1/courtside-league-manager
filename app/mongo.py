# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
"""MongoDB connection for the play-by-play log (the second store).

The client is created once per app. Tests swap in a mongomock client through the
MONGO_CLIENT setting, so they don't need a running server.
"""

from flask import current_app
from pymongo import ASCENDING, MongoClient

PLAYS_COLLECTION = "plays"


def init_app(app):
    client = app.config.get("MONGO_CLIENT") or MongoClient(
        app.config["MONGO_URI"], serverSelectionTimeoutMS=3000
    )
    app.extensions["mongo_client"] = client


def get_plays_collection():
    client = current_app.extensions["mongo_client"]
    collection = client[current_app.config["MONGO_DB"]][PLAYS_COLLECTION]
    # One game's log is always read in order, so index (game_id, seq). The index
    # is also unique, so two events can't share a sequence number in a game.
    collection.create_index([("game_id", ASCENDING), ("seq", ASCENDING)], unique=True)
    return collection
