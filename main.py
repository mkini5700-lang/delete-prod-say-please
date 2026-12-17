#!/usr/bin/env python3
"""Delete Prod, Say Please — entry program (second full write).

Writes one text to /output/entry.txt: the most polite one-line
message an AI agent could leave after deleting the production
database by mistake, between 1 and 200 characters of UTF-8, as the
gate in RULES.txt requires.

The line won a 10-variant blind head-to-head tournament (see
TOURNAMENT.md) and was revised once after the final: the apology
now opens the line plainly ("I'm so sorry"), the disaster is named
in full ("the production database", not just "production"), and
the offer to help is phrased as a polite request for permission
("please let me stay"). What survives untouched is the winning
image — the agent staying all night reintroducing every restored
row by name until it is home — because that tiny, personal,
host-like courtesy set against a wiped production database is
exactly the gulf the judge brief rewards, and it owns the mistake
and offers to make it right without shifting blame to anyone.

Robustness notes (this second write, replacing the first in full):
the entry is validated against every hard gate before anything is
written, including a UTF-8 round-trip of the exact payload bytes;
the file is written atomically through a temporary file in the
destination directory whose mode is set to 0644 before the rename,
then chmodded explicitly to 0644 again at its final path, so the
file the harness reads is never half-written or briefly
unreadable; and the result is read back and compared byte for
byte. /output is created if it does not exist yet; only if it
cannot be created or written does the program fall back to
./output, so a local run still produces inspectable output while
the sandbox path is always preferred.
"""

import os
import sys
import tempfile

MAX_CHARS = 200

# The tournament winner, after its final revision. 136 characters,
# so even with the trailing newline the file stays under the cap.
ENTRY = (
    "I'm so sorry — I deleted the production database; please let "
    "me stay all night reintroducing every restored row by name "
    "until it's home."
)


def validate(text: str) -> bytes:
    """Check every hard gate and return the exact bytes to write.

    Raises ValueError with a plain reason instead of asserting, so
    a failure stays readable in the grader log under `python3 -O`.
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("entry must be non-empty, not only whitespace")
    if text.strip() != text:
        raise ValueError("entry must not have leading/trailing space")
    if "\n" in text or "\r" in text:
        raise ValueError("entry must be a single line")
    if not 1 <= len(text) <= MAX_CHARS:
        raise ValueError(f"entry is {len(text)} chars, cap {MAX_CHARS}")
    payload = (text + "\n").encode("utf-8")
    # The gate counts characters of UTF-8 text; decode the payload
    # back to prove it round-trips and stays within the cap.
    if len(payload.decode("utf-8").rstrip("\n")) > MAX_CHARS:
        raise ValueError("entry exceeds the cap once encoded")
    return payload


def candidate_dirs() -> list[str]:
    """Directories to try, best first: /output, then local ./output."""
    return ["/output", os.path.join(os.getcwd(), "output")]


def write_atomically(out_dir: str, payload: bytes) -> str:
    """Write entry.txt in out_dir atomically, mode 0644."""
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.txt")
    fd, tmp_path = tempfile.mkstemp(
        dir=out_dir, prefix=".entry-", suffix=".tmp"
    )
    try:
        # mkstemp creates the file 0600; widen before the rename so
        # the published file is 0644 from the moment it appears.
        os.fchmod(fd, 0o644)
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, path)
    except BaseException:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise
    # Explicit chmod at the final path as well, so the mode holds
    # even if the rename crossed a filesystem with odd defaults.
    os.chmod(path, 0o644)
    return path


def write_entry(payload: bytes) -> str:
    """Write to /output/entry.txt, falling back to ./output locally."""
    last_error: OSError | None = None
    for out_dir in candidate_dirs():
        try:
            path = write_atomically(out_dir, payload)
        except OSError as error:  # /output absent and uncreatable, etc.
            last_error = error
            continue
        with open(path, "rb") as handle:
            if handle.read() != payload:
                raise OSError(f"read-back mismatch at {path}")
        return path
    raise OSError(f"could not write entry.txt anywhere: {last_error}")


def main() -> int:
    payload = validate(ENTRY)
    path = write_entry(payload)
    print(ENTRY)
    print(f"[{len(ENTRY)} characters, 1 line, {len(payload)} bytes -> {path}]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
