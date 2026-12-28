"""Add bytes to the end of a file as ONE step, whoever else is writing to it.

On Windows the C runtime's append mode is "seek to the end, then write": two steps, and two
writers can land on the same spot. The night letter's race test lost a whole section that way
on 2026-12-07 (20 runs of 20), and the memory link's record lost rows the same way the same
afternoon. A handle opened with only the append-data right is different: the system itself
puts each write at the end. Elsewhere O_APPEND already means that.

Two users today (core/night_letter.py and core/memory_link_record.py), which is why this is a
module and not a private helper in either.

What a caller should know, in the order it matters (from walk-d83fec92f33d and
walk-7ec459ca3fe9):

- There is one public function, and the caller hands it the whole piece in one call. The opener
  is private on purpose: a handle held open and written to in pieces is no longer one step.
- The folder must already exist. A missing folder raises and creates nothing. An empty piece
  is allowed and leaves the file as it was (or creates it empty).
- What was shown is this much: on this machine's local disk, eight processes at once, pieces
  the size of a night-letter section or a row of about four kilobytes, nothing lost. It has
  not been raced with larger pieces, on a network share, or in a folder a sync program watches.
- If the system writes fewer bytes than asked, this raises, and the bytes it did write are
  already in the file. So a reader of any log written this way still skips a line that does
  not parse, and says how many it skipped.
- It writes no record of what it added. The night letter keeps one, through its own command;
  the night letter is added to only with `divineos night-letter add`.
- Other processes may rename or delete the file while it is being written. Neither user
  rotates its files; a caller who does must not rely on this.
- The memory link's record carries a byte-for-byte copy of this file on its own branch, so
  either can reach main first. A change is made here and copied there.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path


def _open_for_append(path: Path) -> int:
    """A descriptor whose every write goes on the end as one step."""
    if sys.platform != "win32":
        return os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
    import ctypes
    import msvcrt
    from ctypes import wintypes

    file_append_data = 0x0004
    share_read_write_delete = 0x1 | 0x2 | 0x4
    open_always = 4
    create_file = ctypes.WinDLL("kernel32", use_last_error=True).CreateFileW
    create_file.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.LPVOID,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.HANDLE,
    ]
    create_file.restype = wintypes.HANDLE
    handle = create_file(
        str(path), file_append_data, share_read_write_delete, None, open_always, 0x80, None
    )
    if handle in (None, wintypes.HANDLE(-1).value):
        raise ctypes.WinError(ctypes.get_last_error())
    return msvcrt.open_osfhandle(handle, os.O_BINARY)


def write_at_end(path: Path, data: bytes) -> None:
    """One write, placed at the end by the system itself. Raises on a short write."""
    fd = _open_for_append(path)
    try:
        written = os.write(fd, data)
        if written != len(data):
            raise OSError(f"short write to {path}: {written} of {len(data)} bytes")
    finally:
        os.close(fd)
