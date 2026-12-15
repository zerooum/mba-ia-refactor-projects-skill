import re
from datetime import datetime, timezone

EMAIL_REGEX = re.compile(r'^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$')


def format_date(date_obj):
    if date_obj:
        return str(date_obj)
    return None


def calculate_percentage(part, total):
    if total == 0:
        return 0
    return round((part / total) * 100, 2)


def validate_email(email):
    return isinstance(email, str) and re.match(EMAIL_REGEX, email) is not None


def utcnow():
    """Agora em UTC, naive (mesmo formato que o banco guarda e a API serializa).

    Substitui datetime.utcnow(), deprecated no Python 3.12.
    """
    return datetime.now(timezone.utc).replace(tzinfo=None)
