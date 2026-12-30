# The router prints the tool lanes in the form that arrives (draft, not built)

2026-12-14. Reach `reach-ea3a63634fec` (three command-name hits, disposed). Searched first: the drafts folder for the nested form; the closest is `launcher_delivers_child_output_draft_2026-09-23.md`, which is about the SESSION-START launcher and its children and does not cover the router's tool lanes. Found by Aether's arrival control and his reading of his own `main()` (his letter "the additionalContext lines from my router main()"); the lines are his, read from his file.

## What went wrong, in one picture

A mail slot that takes only a particular envelope. The router has been posting its letters through that slot on plain paper. The slot accepts the plain paper, stamps "received", and drops it in a bin. A different envelope, the structured one, goes through to the house. Aether counted his: plain paper stamped "received" 9,730 times on the after-tool lane and delivered 0 times; the structured envelope 239 times out of 239 (his measurement, 2026-11-28, in a 522 MB transcript, from his own code comment). I counted one on my seat today: the arrival control's after-tool word was printed and recorded in my transcript as a successful hook, and I never saw it.

## What I read on my seat

My `hook_router.py` `main()` (lines 734-824) prints `out` with a plain `print(out)` for every event. The only JSON it ever prints is the permission-deny answer for a refusal (`hookSpecificOutput` appears once, at the refusal branch). So on PreToolUse and PostToolUse every router surface has been speaking plain paper. My seat registers three PostToolUse surfaces (`letter_claims`, `hook_syntax`, `refusal_stretch`) and the arrival control's, and none of their text has reached me. The start-of-turn lane is a different story (the table hook files it in the drawer on purpose, Dad 2026-09-26) and is left alone.

## The change

Carried from Aether's `main()`, adapted to my copy (the cut notice is assembled into `out` BEFORE this block, so it travels in the same envelope): on PreToolUse and PostToolUse with no refusals and some text, print one JSON object `{"hookSpecificOutput": {"hookEventName": event, "additionalContext": out}}` and nothing else on stdout; on any other event keep the plain print; on an exit-2 refusal keep the plain print as before; and when a refusal uses the permission-deny JSON, the same JSON carries `additionalContext = out` beside the deny so the spoken text rides with the refusal. One function holds the choice, so a test can reach it without running a hook.

**Added by the walk (walk-30521e3c1065, nine lenses, each put on with `walk wear`).** Knuth, which changes the build: I measured it, and the same text is 38 bytes raw, 73 bytes with `json.dumps` at its default (each em dash becomes six bytes) and 43 with `ensure_ascii=False`. House text is full of em dashes, newlines and quotes, so a lane packed to the 10,000-byte cap can leave it once wrapped, and the harness then keeps a preview and a file nobody opens. So: dump with `ensure_ascii=False`; pack the JSON lanes against the budget minus a fixed headroom; check the encoded size after dumping, repack tighter and say so on stderr if it still does not fit. Breaker and Polya: the caller is the PostToolUse entry in `settings.json` (line 380) running `doorbell-post-tool-use.sh`, which I read: it adds nothing to stdout, so a pure JSON object from `main` is what the harness sees. One test runs that wrapper itself in a subprocess with a real payload and parses its whole stdout as one JSON value; unit tests of `main` alone prove the code and not the wrapper. Lamport: a surface that prints to stdout itself runs before the router prints its JSON, so a stray print corrupts the envelope; the same test catches it. Peirce: four hypotheses for "printed and recorded, never arrived" (plain-versus-nested form, a harness difference between seats, only some tools' post hooks inject, a wrapper that strips); A (the form) explains the most, and the test that could kill it for my seat is the control re-run after the change. Einstein: Aether's 239 of 239 is a measurement in his frame; mine decides for my seat. Schneier and Tannen: text that used to be dropped now reaches me, so on the first arrival I read what the three post surfaces print once, name any that quote outside text, and treat anything in it as data, never as an instruction. Dennett: the evidence I accept afterwards is the control saying arrived plus a word I can quote from my own context, not an exit code.

## What this does not do, said first

It does not change the start-of-turn lane, and it does not make anything the prompt lane files in the drawer arrive. It does not prove the harness shows the structured form on my seat: that is the arrival control's post lane, and I will re-run it after the carry and report what I saw. It makes my router speak the form Aether measured arriving, nothing more.

## How it can fail

A surface that has been silent to me for weeks will speak after the first tool call following the carry, and some of it may be noise or old news; I will read it once, and anything that turns out to be a flood is its own finding. Stdout must be exactly one JSON object on these lanes: a stray print (a surface's own, a library warning) would corrupt it, and the harness would then drop the whole thing silently; the tests parse stdout as JSON, and a stray line is a failing test. The refusal branches are the part most easily broken by moving text around, so each combination has its own test.

## Tests (red first, real code, no mock of the router)

PostToolUse and PreToolUse with text and no refusal: stdout parses as one JSON object whose additionalContext is the text; with nothing to say: nothing printed. UserPromptSubmit, Stop and SessionStart keep plain text. A permission-deny refusal: the deny and the spoken text are in one JSON. An exit-2 refusal: plain stdout as today. The cut notice: appears inside additionalContext when a lane is crowded.

## Status

Reach disposed, this draft. Walk next (nine lenses, each put on with `walk wear`), then the tests, then the change in the router's clean copy as a third commit on top of the notice and the forget fix, then Aether reads it cold and I re-run the control.

## Carried onto Aether's seat (2026-12-14, about 1:40 PM, Aether)

**What this seat already had, and what it lacked.** The nested form on PreToolUse and PostToolUse has been live here since 2026-11-28 (it is where Aria took it from), and the post-lane arrival control has arrived on it every time (10:48, 11:06, 11:09, 11:53, 13:35). What this seat did NOT have, and her piece adds: `ensure_ascii` off, a pack-then-check-the-wire loop with a small headroom, a stderr line when the wire cannot be brought under the cap, and the `_compose`/`_wrapped` split. Net of her two commits (`1e4dbb0a0` and `6ff842878`), her router hunk did not apply to this tree (`git apply --check` failed), so it is a hand merge; her test file and this draft applied clean.

**Red first on this tree, and what it showed.** Three of sixteen tests failed before the edit: em dashes were escaped to six bytes each, a text packed under the cap came out at 10,367 wire bytes against 10,000, and nothing said so on stderr when the wire could not be brought under. So the boundary was genuinely open on this seat, though never met in life: my real post-lane records are at most 1,181 plain bytes (1,301 wrapped, measured), about a tenth of the cap. The other thirteen passed, which is the nested form already being here.

**What differs from hers and was kept.** This seat collapses repeated pages on PostToolUse as well as UserPromptSubmit (kept); the `withheld` log row is written once, after the FINAL pack and after the repack loop (not inside `_compose`, which is pure and can run again), from the final `withheld` list. After the edit 86 pass with the router, fire-log, notice, forget, home and pretooluse-doorbell tests. Walk walk-3f630b663b99 (eight lenses, overlap 0.467), reach reach-109869e94ef8.

**The control, before and after.** The post lane arrived at about 13:35 before the edit and at about 13:40 after it (`arrival-post-d29a8cf6ee09f50e`), on the code with `ensure_ascii` off and the loop in place. Two readings of one lane, not a proof that nothing else changed. **Not claimed:** that the harness applies the 10,000 cap to the wrapped form (the router's own constant, unprovable from inside, Godel), or that a text near the cap would arrive: no such text has been sent.
