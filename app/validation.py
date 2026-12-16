# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
"""Form validation helpers.

Each helper reads one field from a submitted form and either returns a clean
value or records a message for that field. Services collect the messages and
raise ValidationError, so pages can show them next to the form instead of a
database error.
"""

import re
from datetime import date, datetime

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MONEY_PATTERN = re.compile(r"^\d{1,7}(\.\d{1,2})?$")


class ValidationError(Exception):
    """Raised when user input can't be saved. `errors` maps field name to message."""

    def __init__(self, errors):
        super().__init__("; ".join(errors.values()))
        self.errors = dict(errors)


class FormReader:
    """Reads fields from a form-like mapping and collects error messages."""

    def __init__(self, form):
        self._form = form
        self.errors = {}

    def _raw(self, field):
        return (self._form.get(field) or "").strip()

    def text(self, field, label, required=True, max_length=100):
        value = self._raw(field)
        if not value:
            if required:
                self.errors[field] = f"{label} is required."
            return None
        if len(value) > max_length:
            self.errors[field] = f"{label} must be {max_length} characters or fewer."
            return None
        return value

    def integer(self, field, label, required=True, minimum=None, maximum=None):
        raw = self._raw(field)
        if not raw:
            if required:
                self.errors[field] = f"{label} is required."
            return None
        try:
            value = int(raw)
        except ValueError:
            self.errors[field] = f"{label} must be a whole number."
            return None
        if (minimum is not None and value < minimum) or (maximum is not None and value > maximum):
            self.errors[field] = f"{label} must be between {minimum} and {maximum}."
            return None
        return value

    def email(self, field, label):
        value = self.text(field, label)
        if value and not EMAIL_PATTERN.match(value):
            self.errors[field] = f"{label} doesn't look like an email address."
            return None
        return value

    def iso_date(self, field, label, latest=None):
        raw = self.text(field, label)
        if raw is None:
            return None
        try:
            value = datetime.strptime(raw, "%Y-%m-%d").date()
        except ValueError:
            self.errors[field] = f"{label} must be a real date (YYYY-MM-DD)."
            return None
        if latest is not None and value > latest:
            self.errors[field] = f"{label} can't be in the future."
            return None
        return value.isoformat()

    def money(self, field, label):
        """A dollar amount: zero or more, at most two decimal places."""
        raw = self.text(field, label, max_length=12)
        if raw is None:
            return None
        if not MONEY_PATTERN.match(raw):
            self.errors[field] = f"{label} must be an amount in dollars, like 650 or 650.50."
            return None
        return float(raw)

    def date_time(self, field, label):
        """A date and time from a datetime-local input, stored as 'YYYY-MM-DD HH:MM'."""
        raw = self.text(field, label, max_length=16)
        if raw is None:
            return None
        try:
            value = datetime.strptime(raw.replace("T", " "), "%Y-%m-%d %H:%M")
        except ValueError:
            self.errors[field] = f"{label} must be a real date and time."
            return None
        return value.strftime("%Y-%m-%d %H:%M")

    def choice(self, field, label, options, required=True):
        value = self._raw(field)
        if not value:
            if required:
                self.errors[field] = f"Choose a {label.lower()}."
            return None
        if value not in options:
            self.errors[field] = f"{label} isn't one of the choices."
            return None
        return value

    def raise_if_errors(self):
        if self.errors:
            raise ValidationError(self.errors)


def today():
    return date.today()
