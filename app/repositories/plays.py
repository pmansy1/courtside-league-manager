# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
"""MongoDB access for the play-by-play log. Each document is one event in one game,
linked to SQLite by the relational game_id (and player_id / team_id)."""

from pymongo import DESCENDING


def find_for_game(collection, game_id):
    return list(collection.find({"game_id": game_id}, {"_id": 0}).sort("seq", 1))


def next_seq(collection, game_id):
    last = collection.find_one({"game_id": game_id}, sort=[("seq", DESCENDING)])
    return (last["seq"] + 1) if last else 1


def count_for_game(collection, game_id):
    return collection.count_documents({"game_id": game_id})


def insert(collection, event):
    collection.insert_one(dict(event))  # copy: insert_one adds _id to what it's given


def delete_one(collection, game_id, seq):
    return collection.delete_one({"game_id": game_id, "seq": seq}).deleted_count


def delete_for_game(collection, game_id):
    return collection.delete_many({"game_id": game_id}).deleted_count
