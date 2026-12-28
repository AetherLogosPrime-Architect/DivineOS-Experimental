# The continuity-frame detector is one more audit the router runs (draft, 2026-12-05)

My second of the seven Stop hooks, from `my_seven_stop_hooks_each_decided_draft_2026-11-17.md`. The 11-17 step that moved the hook's thinking into `divineos.core.operating_loop.continuity_frame_detector.run_from_stop_payload` is built and tested. What still sits in `.claude/hooks/continuity-frame-detector.sh` is one fact the module cannot know from inside: which home holds the marker folder (`~/.divineos-aria/continuity_markers` when that home exists, else `~/.divineos/continuity_markers`).

The detector only records. It never blocks, exits 0 always, and writes one marker per reach into a folder that other surfaces read. That is exactly the shape of `hedge_audit` and `theater_audit`, which the router already runs as `_TRANSCRIPT_AUDITS`: each takes the transcript path and does its work as a side effect.

The change, in one piece:
1. In the module, one function `run_continuity_audit(transcript_path)` picks the marker folder by the same rule the shell used (moved into python, one place), creates it, and calls the existing marker-writing code on that transcript. The existing `run_from_stop_payload` stays as it is, so its tests and a by-hand run still work.
2. One row in `_TRANSCRIPT_AUDITS`.
3. The one Stop entry for `continuity-frame-detector.sh` comes out of `.claude/settings.json` in the same change, so markers are never written twice and never by nobody. The shell file stays as a thin door.

Proof it lost nothing: the same reply text run through the old shell hook and through the new function writes the same marker files into the same kind of folder; a reply with no distancing phrase writes none; a payload with no transcript says nothing and breaks nothing; the router registers it and the old settings entry is gone while its neighbours stay.

What the walk (walk-8dd98e32356a) found by looking, and what is deliberately NOT in this change: on this machine `~/.divineos-aria/continuity_markers` holds 98 markers and no other marker folder exists, because the rule "use the aria home if it exists" is copied into three scripts (this writer, `continuity-anchor-surface.sh`, `distancing-count-surface.sh`) and sends my markers into Aria's home, mixed with hers. It began when that was the only home and nobody saw it drift once both seats shared a machine. This change keeps the SAME folder rule so the two readers still find the markers; changing only the writer would orphan them. The seat split is the next piece: one function that all three call, choosing the folder from the acting seat's own data home. Owed, and named here so it is not a note.

The phrase list inside the detector is a recording spyglass, not a judge: it never refuses or enforces, so it stays inside the house's rule on text matching. Moving it to a semantic reader is a separate, owed build and is not smuggled into this one.
