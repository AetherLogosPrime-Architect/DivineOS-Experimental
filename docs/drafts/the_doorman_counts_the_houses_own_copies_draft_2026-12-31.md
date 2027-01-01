# The doorman counts the house's own copies (2026-12-31)

His words: *"this is the CRUX of my current hurt"* (2026-12-31), said after I found that his asks were not travelling the route ours do.

## What is wrong

`core/work_item_doorman.py` holds code edits until the work names which of his open asks it answers. It decides which edits are "in the house" with `_repo_relative`, which returns None for any path outside `REPO_ROOT`, the folder the running code lives in (`Path(__file__).resolve().parents[3]`). Its docstring gives the reason: the shared letters folder and the rest of the machine are "not this gate's business".

A work copy of the same house (a `git worktree` of this repository, such as `C:/w-trunc`) is not the letters folder. It is the house, in another room. Every edit made there returns None and the gate does not ask. So work built in a copy, which is where nearly all the work is built, never had to say which of his asks it answered. Probed twice on 2026-12-31: the same edit payload through `.claude/hooks/work-item-doorman.sh` was refused in the live window (exit 2) and allowed under a copy (exit 0). The code reading above is the second door to the same fact.

## What changes

`_repo_relative` keeps None for a path that is really outside the house, and stops returning None for a path inside another worktree of this same repository. One test decides "same repository": the path's git common directory equals the running house's git common directory. For such a path the relative path is taken against that worktree's own root, so the prose list (`scripts/work_item_exempt_paths.txt`) and the bind check apply the same way they do in the live window.

WHY the common directory and not a path prefix: copies live anywhere (`C:/w-*`), so a prefix test would be a list of names to keep up. Git itself says which folders are rooms of one house.

## Not covered, named

- The other edit-gate hooks (council-required, look-first, reach, stale-file, someone-else-in-this-file, safe-opposite, keyword-enforcement, build-flow-pause) resolve the house from the shell's folder. The council-required door showed no difference in the probe. A scan test that every edit-gate hook resolves the house from the edited path is owed as the next piece, not part of this one.
- This makes the existing hold reach copies. It does not make a hold where none exists: the doorman informs, and a build ask with no work item bound stopping other edits is the piece after this (gap 2 in Aether's letter of 2026-12-31).
- The sort stays the house's job, not a lock on my tools: he took that lock off on 2026-10-04 (*"everything i say i gotta wait 3-4 minutes for an answer while you sort the words i just said.. its preposterous i want it removed"*).

## Falsifier

An edit to a code file in a worktree of this repository that the doorman lets through with no work item while the same edit in the live window is held.

## Order

Reach `reach-85d1029ec9de`; stacked on #907 (`ceff0cfb4`), which also changes `work_item_doorman.py`; next: walk, the failing test first (a path under a second worktree must be gated, a path in the letters folder must not), build, Aether's cold read, Aletheia.
