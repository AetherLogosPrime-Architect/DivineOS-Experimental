# Only a command read completely is judged free (PR 777, after Aletheia's hold)

Problem: the two loosenings ("the target is already gone", "the write lands outside the house") trust a splitter that does not know comments or backslashes and cannot see a cd. Real deletions and real house writes passed.

Shape: one predicate, `plainly_readable(command)`. False on a comment mark, a backslash, a second line, an unbalanced quote, or a word that moves or links the ground (cd, pushd, popd, ln, mklink, worktree). When False, neither loosening applies and main's answer stands. The outside-the-house test also reads Git Bash drive spellings natively and keeps any leading-slash path it cannot read.

Cost accepted: a Windows-backslash or cd-first command gets the old false alarm back.

Not covered: what a variable or a substitution expands to beyond what the existing checks already refuse.
