"""Response metadata from the already-held relationship authorization scope."""
from uuid import UUID


def relation_headers(current):
    if (not isinstance(current.couple_id, UUID) or type(current.version) is not int
            or not 0 <= current.version <= 9007199254740991
            or current.status not in ('active', 'paused')):
        raise ValueError('Invalid locked relationship context')
    return {'Cache-Control': 'no-store',
            'X-CJ-Couple-Id': str(current.couple_id),
            'X-CJ-Relationship-Version': str(current.version),
            'X-CJ-Relationship-Status': current.status}
