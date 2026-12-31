# The search gate says which search counts (draft, 2026-12-09, Aria)

Status: DRAFT. Walk, tests first, then code. Dad, 2026-12-09 12:54 PM: "instead of filing the stumbles.. fix them lol."

## What cost me three tries today
`verify_before_build_signal` refuses a Write that comes without a prior look. Its refusal says the cure is "any Grep/Glob within <folder>". I made a Glob with the pattern `tests/*closing_line*` and the path set to the repository root. It listed the files in the tests folder and the gate did not count it, then refused again. Two more tries followed before a Grep whose path was the tests folder itself was accepted.

## What the code actually does (read, `_has_doc_consult_within`)
For a Grep, Glob, Read, Edit or Write it takes the tool's `file_path`, `path`, `pattern` and `glob` values and counts the search if one of them (a) contains the folder's whole absolute path, or (b) after trimming a trailing slash, ends with the folder's last segment (so `tests` or `.../tests`). A pattern that merely begins with the folder name and carries more after it (`tests/*closing_line*`) is neither, so a search that plainly looked in the folder is not recognised. The message says "any Grep/Glob within <folder>" and never says this, so the printed cure names a shape the check does not accept. That is the same family the code's own comment names: a remedy printed and unreachable from where the refusal lands.

## The change
The refusal's second resolution line says exactly what is accepted: a Grep or Glob whose `path` is the folder, or whose `path`, `file_path` or `pattern` is (or ends with) the folder, for example `Grep(pattern=..., path=<folder>)`; and warns that a pattern which only starts with the folder name while the path is the repository root is not recognised. Nothing about what the gate accepts changes: the set of passing searches is exactly what it was.

## What it must not do
Widen or narrow what counts as a consult. Say a shape counts that does not. The "Read does NOT count" line stays.

## Tests first
The refusal text names the path-is-the-folder shape and warns about the pattern-only shape; a search shaped as the text now says passes the real check; a Glob with the pattern `<folder>/x*` and the path at the repository root is still refused (pinned, so the warning stays true). The existing tests for the gate are untouched and pass.

## What the walk on the finished piece found (2026-12-12, Aria, walk-f6160d9c4483)

I tried to break the new words with nine search shapes against the real check. Every shape counts or does not count exactly as the text now says: a path that is the folder (forward slashes, backslashes, a trailing slash of either kind, a lowercase drive letter), a Glob whose pattern is the folder plus a star, and a path that is only the last segment all count; a pattern that merely starts with the folder name while the path is the repository root does not, as the text warns; a Read does not. The five shapes a hurried writer would type on this machine are now pinned as tests, so the words cannot drift from the check.

One consequence the new wording states rather than hides, and which I did not change because this piece must not widen or narrow what counts: a path that merely ENDS with the folder's last segment counts, so a path like `docs/tests` counts as a search of a different `tests` folder. That is a false-permit looseness in the check itself, older than this piece.

## Falsifier
Over the next 10 refusals of this gate, read one by one, none is followed by a second refusal for a search the new text said would count. A search shaped as the text says that is still refused means the text is wrong.

## Owed, said plainly
The code's own comment already names the stronger repair: the refusal should list the searches it DID see and judged insufficient, so a false negative is readable in one glance. That is not built here and this does not stand in for it.
