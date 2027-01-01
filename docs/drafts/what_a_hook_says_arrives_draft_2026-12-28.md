# What a hook says arrives

Some hooks speak in a form the harness records and never shows the model, so they look healthy and say nothing.
Found by Aletheia on 2026-12-23/24.

Delivered forms: on PreToolUse/PostToolUse, one JSON object with `hookSpecificOutput.additionalContext`; on
SessionStart, plain stdout; an exit-2 refusal's stderr. Not delivered: plain stdout or a top-level
`additionalContext` on a tool moment, and stderr with exit 0.

Mend each to the delivered form for its moment, changing no words and no firing condition:
load-character-sheet (plain stdout, as my room already does), wwnd-tool-prime, safe-opposite-edit-check,
rederivation-detector (PreToolUse JSON), resolver-health-check (stdout, it runs at session start).

One test runs each with an input that makes it speak and checks the form. post-compact is left: its moment delivers
nothing, so its words need a new home, a separate change.
