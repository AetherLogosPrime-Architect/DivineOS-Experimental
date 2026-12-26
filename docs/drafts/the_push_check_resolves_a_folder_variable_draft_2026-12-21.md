# The push check resolves a folder variable (draft, 2026-12-21, Aether)

Status: written to carry PR #904 through the build flow. The change was made and signed first; this note, a walk over all three files and a reading line from Aria came after, because the board asked for them.

## What was wrong

The push check could not tell which folder a push runs in when the command set that folder through a shell variable (for example `D=/some/folder && cd "$D" && git push`). It read the variable as an unknown and could not name the folder the push would run in.

## What changes

`src/divineos/core/push_detection.py` now resolves a variable the same command assigns, and names the cure when it cannot (a variable set somewhere the check cannot see). Three tests in `tests/test_push_check_reads_the_pushed_tree.py` that typed a folder path with a space (`C:\DIVINE OS`) into a command with no quotes, and so failed on any Windows checkout under such a path, now quote the path. A new test file, `tests/test_the_push_check_resolves_a_folder_variable.py` (77 lines), pins the behaviour.

## Proof

Aletheia ran ten push commands with a variable against what a real bash does with the same variable (2026-12-21). Main's answer for all ten was "unread"; the new reader agrees with the shell on the common forms.

## Known limits, named

Four contrived scoping forms are answered confidently and wrongly: a variable set in a subshell then used outside it, set then unset, set after `||`, and set in a function. Nobody types those into a push command, and main's answer for them was also "unread", but the file should say so in a comment. That comment is filed for one follow-up PR with the small additions to #887, #913 and #922, so none of the four signed heads moves.

## Falsifier

If a push whose folder comes from a variable assigned earlier in the same command is read as the wrong folder, or a variable the check cannot see is not named as the cure, the change is wrong.
