# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
"""Small helpers shared by the page blueprints."""

from flask import abort, request


def optional_int_arg(name):
    """Read an optional whole-number query parameter, ignoring junk instead of crashing."""
    raw = request.args.get(name, "").strip()
    return int(raw) if raw.isdigit() else None


def found_or_404(record):
    if record is None:
        abort(404)
    return record
