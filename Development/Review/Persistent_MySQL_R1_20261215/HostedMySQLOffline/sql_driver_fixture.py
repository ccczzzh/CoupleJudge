"""Non-activating DB-API row-shape adapter for the reviewed offline SQL capture."""
from authorization import Hold, need
from trusted_helper import SESSION_QUERY, REVISION_QUERY

_SEQUENCE = (SESSION_QUERY, REVISION_QUERY, SESSION_QUERY)


def _ascii(value, limit):
    need(type(value) in (bytes, str) and 0 < len(value) <= limit, "invalid SQL text field")
    value = value.decode("ascii") if type(value) is bytes else value
    need(value.isascii() and value.isprintable(), "invalid SQL text field")
    return value


class OfflineCursorRows:
    """Single-coordinator adapter for one capture and a caller-owned fixture cursor.

    Never opens, owns or replaces a connection. Does not establish cursor
    provenance. Use ReadOnlySessionCapture for Helper and database identity checks.
    """
    def __init__(self, cursor):
        self._cursor = cursor
        self._position = 0
        self._closed = False

    def __call__(self, statement):
        try:
            need(not self._closed and self._position < len(_SEQUENCE)
                 and type(statement) is str and statement == _SEQUENCE[self._position],
                 "fixture SQL query outside fixed sequence")
            self._position += 1
            self._cursor.execute(statement)
            rows = self._cursor.fetchmany(2)
            need(type(rows) in (tuple, list) and len(rows) <= 1, "fixture SQL row cardinality")
            if not rows:
                need(statement == REVISION_QUERY, "missing SQL identity row")
                return ()
            row = rows[0]
            need(type(row) in (tuple, list), "invalid SQL row")
            if statement == REVISION_QUERY:
                need(len(row) == 1, "invalid revision row")
                return ((_ascii(row[0], 128),),)
            need(len(row) == 4 and type(row[0]) is int and row[0] > 0, "invalid SQL identity row")
            return ((row[0], _ascii(row[1], 36), _ascii(row[2], 64), _ascii(row[3], 384)),)
        except Exception:
            self._closed = True
            raise Hold("offline SQL cursor rejected") from None
        finally:
            if self._position == len(_SEQUENCE):
                self._closed = True


def activate_live(*args, **kwargs):
    raise Hold("live DB-API integration not authorized")
