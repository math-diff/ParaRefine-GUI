"""How a ForceBalance run ended, judged from its output.

ForceBalance exits with code 0 even when it stops with an error, so the closing banner is checked.
"""
import re

CONVERGED = "converged"
NOT_CONVERGED = "not converged"
FAILED = "failed"
STOPPED = "stopped"

_ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
_ERROR_LINE = re.compile(r"\b\w*(Error|Exception)\b|Fatal|not found|No such file", re.I)


def outcome(exit_code, normal_exit, log):
    """Return (state, last error line of a failed run)."""
    if not normal_exit:
        return STOPPED, ""
    text = _ANSI.sub("", log)
    if exit_code == 0 and "Calculation Finished." in text:
        return CONVERGED, ""
    # closing message when the optimizer ends without meeting the criteria, e.g. at the step limit
    if exit_code == 0 and "It is possible to commit no mistakes" in text:
        return NOT_CONVERGED, ""
    errors = [line.strip() for line in text.splitlines() if _ERROR_LINE.search(line)]
    return FAILED, errors[-1][:300] if errors else ""
