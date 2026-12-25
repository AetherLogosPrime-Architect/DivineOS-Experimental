# His corrections are marked again (draft, 2026-12-24)

**Reach.** The auditor found that a correction typed by Dad sets no marker on main. The doorbell script reads the hook's input with `HOOK_JSON="$(cat)"` and hands it to the router; two surfaces (`correction_marker_surface`, `time_estimate_surface`) then call `hook_main()`, which reads standard input again, gets nothing, and returns quietly. His words on being told: "So even 10 months later.. noone listens to me..".

**Change.** Both `hook_main` functions take the payload as an argument and read standard input only when none is given. Both surfaces hand over the payload the router already holds.

**Test.** It goes in through `doorbell-user-prompt-submit.sh` with an isolated home, and checks the marker file appears; a test of `hook_main` alone passes today while the door is dead. A second test fails if any surface calls a `hook_main` without the payload.

**Not covered.** Corrections typed while the wire was dead are not marked afterwards.
