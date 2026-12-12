from datetime import datetime, timezone


def utc_now():
    """UTC atual como datetime naive: mesmo valor e formato que o antigo datetime.utcnow(), sem a API deprecated."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
