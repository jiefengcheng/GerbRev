"""Portable edges for the GerbRev CLI.

macOS behavior stays on fcntl and the existing explicit workspace. This module
does not claim a Windows run. A simulated platform check is not qualification.
"""
import os
import sys


def windows_execution():
    if sys.platform != "win32":
        return "NOT_RUN"
    return "NOT_ESTABLISHED"


def regular_file_flags():
    flags = os.O_RDONLY
    for name in ("O_NOFOLLOW", "O_NONBLOCK"):
        flags |= getattr(os, name, 0)
    return flags


def physical_artifact_name(artifact_id):
    """Map a logical kind:hash id to an ordinary filename.

    The logical id keeps its colon. The stored name does not, because a colon
    is an NTFS stream separator and is rejected as a Windows file name.
    """
    import ntpath
    kind, separator, sha = artifact_id.partition(":")
    if (not separator or not kind or not sha or ":" in sha or "/" in artifact_id
            or "\\" in artifact_id or sha.lower() != sha):
        raise ValueError("ARTIFACT_ID_NOT_PORTABLE")
    name = kind + "--" + sha
    if ntpath.isreserved(name) or any(character in name for character in '<>:"|?*'):
        raise ValueError("ARTIFACT_NAME_NOT_PORTABLE")
    return name


def exclusive_lock(fileobj, *, nonblocking=False):
    if sys.platform == "win32":
        import msvcrt
        try:
            msvcrt.locking(fileobj.fileno(), msvcrt.LK_NBLCK if nonblocking else msvcrt.LK_LOCK, 1)
        except OSError as exc:
            raise BlockingIOError("WINDOWS_FILE_LOCK_BUSY") from exc
        return
    import fcntl
    fcntl.flock(fileobj, fcntl.LOCK_EX | (fcntl.LOCK_NB if nonblocking else 0))


def release_lock(fileobj):
    if sys.platform == "win32":
        import msvcrt
        msvcrt.locking(fileobj.fileno(), msvcrt.LK_UNLCK, 1)
        return
    import fcntl
    fcntl.flock(fileobj, fcntl.LOCK_UN)


def pid_exists(pid):
    """Existence check. Signal 0 is not delivered to the process."""
    if type(pid) is not int or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def process_identity_without_ps(pid):
    """Do not invent a live identity for a pid that does not exist."""
    if not pid_exists(pid):
        return None
    import socket
    return dict(host=socket.gethostname(), pid=pid, start=None)


def check_runtime(expected, *, expected_geos=None):
    """Compare installed packages with the pinned runtime. Nothing is installed."""
    import importlib.metadata as metadata
    found = {}
    mismatches = []
    for name, version in expected.items():
        try:
            actual = metadata.version(name)
        except metadata.PackageNotFoundError:
            mismatches.append(name + ":MISSING")
            continue
        found[name] = actual
        if actual != version:
            mismatches.append(name + ":" + actual + "!=" + version)
    geos = None
    try:
        import shapely
        geos = shapely.geos_version_string
    except Exception:
        mismatches.append("geos:MISSING")
    if expected_geos is not None and (geos is None or not str(geos).startswith(expected_geos)):
        mismatches.append("geos:" + str(geos) + "!=" + expected_geos)
    return dict(python=sys.version.split()[0], platform=sys.platform, packages=found, geos=geos,
                mismatches=mismatches, passed=not mismatches, windows_execution=windows_execution())
