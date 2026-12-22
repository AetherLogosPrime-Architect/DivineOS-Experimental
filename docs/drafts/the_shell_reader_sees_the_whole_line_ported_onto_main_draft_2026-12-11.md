# The shell reader sees the whole line: Aria's 2026-09-24 fix, ported onto current main

**Author:** Aether
**Date:** 2026-12-11
**Status:** DRAFT. Written, tested, not merged. Walks: walk-63e6fe873521 (before the port), walk-22a596ba0507 (on the finished diff).

## What was wrong

The doorman reads a Bash command to learn which files it writes. On main it
missed writes in these shapes (each one reproduces on main):

1. two heredocs reusing one delimiter: the second file vanishes
2. a backslash-newline before `cp`, `mv`, `sed -i` or `tee`
3. a redirect on the heredoc opener's own line: `cat <<'EOF' > tests/x.py`
4. a command chained after the opener: `cat > a <<'EOF' && cp a b`
5. a continuation on the opener line, which sent the next command into the body
6. a here-string `<<<` taken for a heredoc opener, swallowing real lines

Shape 3 is the commonest way to write a file from a heredoc.

## Why it was still wrong on main

The chain forked on 2026-09-23. Main then rewrote this area four times (#593,
#623, #668, #718), and none of them touched how a heredoc body is found: the old
approach searched for the opener's text from the top and cut from just after it.
So the fix never reached main. The doorman kept a second copy of the same logic
in `shell_code_only`, so a fix in one reader would not have reached the other.

## What this changes

- `command_parsing.strip_quoted_heredocs` walks the command line by line as the
  shell reads it, joins backslash continuations into one logical line first, then
  takes the bodies that follow, one after another (Aria's 722d00a31).
- `_HEREDOC_OPEN` gets lookarounds so `<<<` is not an opener (25dde8555).
- `_neutralise_literal_operators` deletes a backslash-newline, as the shell does.
- `work_item_doorman.shell_code_only` now calls `strip_quoted_heredocs` instead
  of keeping its own copy. This is the one change beyond Aria's patch, and it is
  needed: without it the doorman is still blind to shape 3.
- Aria's 49 pins (`tests/test_the_shell_reader_sees_the_whole_line.py`) come
  with it, including the 6x6 cross-product of writers inside wrappers.

## How it was checked (and what that does and does not show)

- **Pins:** on main the pins give 25 failed, 24 passed. After the port: 49 pass.
- **Neighbours:** all 17 test files that import the shell reader or the doorman
  pass (401 tests), including the files pinning #593, #623, #668 and #718.
- **Replay (Popper's falsifier, set before running):** 88,178 unique Bash
  commands from my own transcripts, through main's reader and the ported one.
  A control (`cat <<'EOF' > tests/control_x.py`) was fed in first and was missed
  by main and seen by the port, so the instrument is not blind. Result: **78
  commands gained targets, 3 lost, 0 reader errors.** Every gain I looked at is
  a real write (the one I opened was a second heredoc reusing `OUTER`); none had
  an odd-looking target. The 3 losses are junk: the literal placeholder
  `QUOTEDOP` twice, and two Python code fragments read as filenames. This is the
  same result as Aria's replay on the original chain (79 gained, 3 lost).
- **Replay at the doorman's own decision** (the walk's Kahneman lens: the reader
  replay answered an easier question). The same 88,191 commands through
  `paths_from_tool_call`, main's doorman with main's reader against the port:
  88,179 identical; 7 commands gain paths (real writes through heredocs); 5 lose
  paths. I opened all five losses: `}` from a Python dict, `start` from an option
  block, `/tmp/pipe_proo` (a truncated fragment; the real `pipe_proof.sh` and
  `pipe_proof_fixed.sh` are still returned), and two truncated fragments of a
  double-quoted scratchpad path. **No real file is lost.**
- **An older hole this does not fix, found while checking those losses:** the
  doorman cannot see a write to a double-quoted destination. `echo x > "tests/x.py"`,
  `cp a "tests/y.py"`, `tee "tests/z.py"` and `cat > "tests/x.py" <<'EOF'` all
  return nothing, on main and on the port alike, because quoted spans are replaced
  by a placeholder before the write patterns run (a trade-off recorded in
  `shell_code_only`'s own docstring). Out of scope for this slice; named for Aria.
- **Not shown:** I did not execute the pin commands in a real shell to compare
  with what the reader claims (Pearl's check); the pins encode their author's
  model of the shell. I did not read every one of the 78 reader gains or 7
  doorman gains, only a sample. The replay population is MY commands, not Dad's
  or Aria's. The walk's finding-distinctness score was 0.42 (real walks 0.21 to
  0.27), because every lens was looking at one change; read the findings, not the
  number.

## Known edges, named and left

Aria's two nits, both erring toward reporting a write that is not there, never
missing one: an indented terminator ends a plain `<<` body early; an unquoted
body is scanned as shell. A command that quotes a word in a body may show a
false hold. They are not worse than main.

## What this does not do

It does not bring the six work-item features of Aria's chain (continue across a
landing, stranded-item note, link spelling, open asks, hold record, bind on the
opened item). Those go up as their own small branches.

## Falsifier

If a real command the old reader handled correctly now loses a true target, or
the doorman now holds a command it should let through because of the new
heredoc handling, this port was wrong. The replay found none in 88,178 commands.
