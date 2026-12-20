"""Non-activating Engine trust preflight. No Engine requests or runtime defaults."""
import stat

from authorization import Hold, need
from transport import Generation, _generation_shape, open_peer


def observe_endpoint(pin, *, lstat, process_start):
    """Validate an independently acquired pin; never TOFU from a path alone."""
    need(_generation_shape(pin), "invalid Engine pin")
    parent, _, _ = pin.path.rpartition("/")
    try:
        def sample():
            directory = lstat(parent)
            endpoint = lstat(pin.path)
            started = process_start(pin.pid)
            need(stat.S_ISDIR(directory.st_mode) and directory.st_uid == pin.uid
                 and directory.st_mode & 0o022 == 0, "untrusted Engine directory")
            need(stat.S_ISSOCK(endpoint.st_mode) and endpoint.st_uid == pin.uid
                 and endpoint.st_mode & 0o022 == 0,
                 "untrusted Engine endpoint")
            observed = Generation(pin.path, endpoint.st_dev, endpoint.st_ino,
                                  pin.pid, started, endpoint.st_uid)
            need(observed == pin, "Engine generation drift")
            return directory.st_dev, directory.st_ino, directory.st_mode
        first = sample()
        need(first == sample(), "Engine parent generation drift")
    except OSError as exc:
        raise Hold("Engine observation unavailable") from exc
    return pin


def bind_fixture(pin, *, lstat, process_start, socket_factory, deadline, clock):
    observation = dict(lstat=lstat, process_start=process_start)
    observe_endpoint(pin, **observation)
    connection = open_peer(pin, **observation, socket_factory=socket_factory,
                           deadline=deadline, clock=clock)
    try:
        observe_endpoint(pin, **observation)
    except BaseException:
        connection.close()
        raise
    return connection


def activate_live(*_args, **_kwargs):
    raise Hold("Engine live activation remains unauthorized")
