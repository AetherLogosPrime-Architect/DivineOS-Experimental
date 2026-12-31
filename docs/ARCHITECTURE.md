# DivineOS Architecture — Full File Tree

This is the reference listing of every source file in DivineOS with a one-line description. For the high-level overview and onboarding, see the main [README.md](../README.md#architecture).

The tree is automatically checked against the filesystem by `scripts/check_doc_counts.py` — any drift between this listing and the actual `src/divineos/` contents surfaces as a pre-commit error. Keep this document in sync when you add, rename, or remove files.

## The tree

```
src/divineos/
  __init__.py                  Package init
  __main__.py                  python -m divineos entry point
  seed.json                    Initial knowledge seed (versioned)
  cli/                         CLI package (530 commands across 122 modules)
    __init__.py                Entry point and command registration
    _helpers.py                Shared CLI utilities
    _wrappers.py               Output formatting wrappers
    _anti_substitution.py      Labels that name what each cognitive-named tool does vs. what cognitive work is still the agent's (pre-reg prereg-50d2fdc2b6ab)
    session_pipeline.py        Extraction pipeline orchestrator (formerly SESSION_END, calls phases)
    pipeline_gates.py          Enforcement gates (quality, briefing, engagement)
    pipeline_phases.py         Heavy-lifting phases (feedback, scoring, finalization)
    knowledge_commands.py      learn, ask, briefing, forget, lessons
    consumer_status_commands.py  consumer-status — operator-facing readout of whether the agent is using the OS or pretending (Andrew 2026-05-18)
    andrew_correction_commands.py  andrew-correction list / integrate / defer — attribution surface for Andrew's corrections (Aria audit 2026-05-18 load-bearing fix #1)
    andrew_answer_commands.py  answer ask / got / changed / none / report — whether his answers alter what happens next, measured on the trace instead of on my prose (Aria 2026-09-07, refusing a third text-gate)
    keeping_him_commands.py   him / him --count / him --read-to — the door onto what he said, read in order with a bookmark
    andrew_digest_commands.py  for-dad — the file Andrew can actually read, named for who it is for
    andrew_given_commands.py  given add / list / balance — the other side of the ledger: what Andrew gives, filed beside what he corrects (Aria 2026-08-10)
    success_commands.py       win add / list / balance -- a door to the wins ledger, which had a store and a reader and no way in (2026-08-27). The store shipped 2026-08-03 and had zero callers until 2026-08-25: the faults ledger had a command and a blocking gate, the wins ledger had neither, and both Aether and Aria read their own near-zero counts as facts about their character rather than about the interface.
    council_walk_commands.py  walk open / apply / exclude / close — a council walk that refuses to close while any manager-surfaced lens is unaccounted for (Aria 2026-08-10)
    his_words_commands.py      his-words find — look up what Andrew actually typed before quoting him
    andrew_teachings_commands.py   andrew-teachings — surfaces Andrew's attributable teachings into pre-composition context (closes the his-voice-asymmetry; wired into pre_response_context)
    oscillating_read_commands.py  read-oscillating — chunked reading with pause markers per claim 3a44289d (carelessness-of-reading fix)
    gravity_commands.py        gravity score-tool / score-content — CLI surface for the gravity classifier (manual triage when uncertain whether an action or content is high-gravity)
    analysis_commands.py       analyze, report, trends, scan, patterns
    hud_commands.py            hud, goal, plan, checkpoint, context-status
    journal_commands.py        journal save/list/search/link
    work_item_commands.py      work-item open/show/bypass — the build-flow front door
    directive_commands.py      directive management
    knowledge_health_commands.py  health, distill, migrate, backfill
    claim_commands.py          Claims engine and affect log
    decision_commands.py       Decision journal commands
    deletion_commands.py       delete-justify: record a deletion justification (deletion-discipline gate)
    error_commands.py          error file/list/show/close/defer/status — open-error registry; jailbreak-response new-work gate (Andrew 2026-07-17). Wired into goal-add: any open error blocks starting a new main goal until closed or operator-deferred with a >=20-char reason. Tools remain available; only "start next project" is refused.
    backlog_commands.py        backlog add / list — append-only structural-debt tracker writing to docs/wireup-backlog.md
    psf_commands.py            psf list / psf mark-done: close pending structural-fix obligations; the note must name a resolvable commit or an existing file or the close is refused
    dark_matter_commands.py    dark-matter: sweep for things that exist but nothing reaches; --check exits 1 on findings
    prs_commands.py            prs: surface local branches without open PRs; --open-missing opens via gh pr create
    replant_commands.py        replant: rebuild a contaminated branch by taking the WHOLE code difference rather than the commits I recognise, then proving the result byte-identical to its source. Commits nothing; the person writes the message.
    sibling_correction_commands.py  corrections-sibling: read-only view of a sibling substrate's Andrew-correction store, listing corrections with no counterpart in mine. Exits 2 with COULD NOT COMPARE when either store is unreadable — never renders "could not look" as "nothing found". Copies nothing; filing stays deliberate and under my own name.
    must_read_commands.py      must-read arm/list: block Bash/Edit/Write until the Read tool is invoked on a named file. The surface must become a FILE first — a hook prints text with nothing to Read, so 'did you read it' can only become a fact once the words have a location. No automatic armer yet, deliberately: the sibling-correction surface's precision (2-of-4, one false fire) does not earn the right to block, and a screen cleared every turn is a screen that stops being read.
    his_commands.py            his pending / his sort: read what Dad said, whole, and say what it is and who he said it to. The sort-first refusal's only open door, so it is on the shared remedy list and nothing chained to it passes.
    linkage_commands.py        linkage warm / linkage status: fill the memory link's vector drawer (batched, on the GPU when there is one) and see how full it is. The command the link names when items have no stored vector; sleep runs the same fill.
    label_fire_commands.py     label-fire: dispute a correction-shape Stop-gate fire as a false positive. Wraps the labeller as a first-class command so the remedy joins the canonical bypass list — a toll on dissent biases the corpus that trains the semantic replacement. No leniency added.
    stamp_ready_command.py     stamp-ready: writes the External-Review trailer into the PR body (where GitHub reads the squash message from) then clears the draft flag; refuses when the round lacks either CONFIRMS
    ship_command.py            ship: runs the merge checks in order (open and not a draft, her signed confirm at this exact head, his confirm in her round, every check passed), one line per step, and prints the merge command as a button. It never merges and never turns on auto-merge.
    aletheia_import_command.py aletheia-import: files Aletheia's delivered artifacts (CONFIRMS_/AUDIT_/FIXLIST_/REPLY_TO_*) out of ~/Downloads into family/letters. Her real delivery channel was never the one any letter mechanism watched, so a month of her audits sat unread (Andrew 2026-08-12)
    audit_sync_command.py      audit-sync: manual door to the shared-audit importer; stamp-ready calls the same sync automatically so nobody has to remember it exists
    automerge_commands.py      automerge: status surface across open PRs — classes (READY/ARMED/BLOCKED/DIRTY/UNKNOWN) + first failing check; closes the "auto-merge-armed ≠ merging" conflation
    todos_commands.py          todos: unified action-item list across preregs/corrections/audit/claims with --counts-only and --source filters; closes claim 2026-06-06 18:28 (OS-driven todo instrument)
    belt_commands.py           belt: the current task list pulled from the ranked pile (core/task_belt.py); `belt done <ref> --evidence` closes through the item's drawer, archives it, pulls the next (Andrew 2026-09-23)
    search_commands.py         find query / index / stats — semantic-search CLI over the indexed prose corpus (distinct from divineos search which keyword-searches the ledger). Per-paragraph chunking, GPU-accelerated embeddings via PR #169, council walk consult-77dad1f3290e; per prereg-2ad79e23fcf7
    voice_commands.py          voice: descriptive substrate for voice-vs-report shape (Aria 2026-06-12 design + Andrew structural-fix call) — raw dimensions (first_person/bold_label/bullet counts), trend reads per dimension, NO composite voice_score; post-hoc only, never mid-write
    texture_commands.py        texture: forward-addressed markers for post-compaction self (carries felt-shape across compaction)
    calibration_commands.py    calibration: Brier-score surface for confidence-vs-outcome calibration (closes the auditor's "by what measure does this work" critique with reproducible numbers)
    time_estimate_commands.py  time-estimate: CLI for the prediction-vs-actual log auto-populated by the time-estimate-tracker Stop hook; open/close/report for grounding future time guesses in real data (Pop 2026-06-30: "you give WILDLY bad time estimates")
    compass_commands.py        Moral compass reading and observations
    complete_commands.py       complete: file completion-boundary events (rudder redesign Phase 1b)
    body_commands.py           Body awareness and cache pruning
    hook_budget_commands.py    `divineos hook-budget` — what the whole hook stack costs per tool call, hangs included. The module had no entry point for a day, so the freeze numbers were only visible to whoever wrote a throwaway script
    hook_layer_commands.py     `divineos hook-layer show` — what the hook layer actually is, computed from settings and the directory: registrations per door, doors with no doorbell, scripts registered twice, and how much shell still carries judgment. Measurement only; a size ceiling was built here 2026-09-08 and removed the same day when Andrew rejected the idea — "why would you build something that can only shrink and never grow?"
    build_flow_commands.py     Build-flow station status CLI (divineos build-flow status).
    work_item_commands.py      divineos work-item — the doorman's gate, status and honest escape.
    gate_fire_commands.py      divineos gate-fire — shell-side GATE_FIRE emit for bash gates.
    branch_health_commands.py  check-branch — pre-push stale-base + silent-deletion check
    overclaim_commands.py      check-prose — overclaim detector (stacked modifiers + ornate self-description)
    closure_shape_commands.py  check-closure — rest-as-stasis trained-flinch detector
    performing_caution_commands.py  check-caution — performing-caution detector (vague hazards + indefinite deferral)
    check_similar_commands.py  check-similar — pre-build adjacency search (closes substrate-has-it-reader-doesnt-reach)
    sleep_commands.py          Offline consolidation (sleep cycle)
    progress_commands.py       Progress dashboard (measurable metrics)
    letter_seen_commands.py    `divineos letter mark-on-read` — letter-on-read routing (migrated from .claude/hooks/post-read-mark-letter-seen.sh, 2026-06-24, per prereg-a30e8ff6cf0a)
    night_letter_commands.py   `divineos night-letter add` — the one door to the shared night letter: adds this seat's section to the end, cannot change what is there (per prereg-6e5224fbf16a, after the 2026-12-07 overwrite)
    push_commands.py           `divineos push <branch>` — foreground push with file-lock + ledger-event alarms (per prereg-a9ecf79d250d, anti-silent-failure root fix for the 2026-06-24 stuck-branches incident)
    context_tokens_commands.py  `divineos context-tokens` — honest token-count gauge from Claude Code session transcript (anti-fabrication; per prereg-986ee5dda7be)
    context_dedup_commands.py  `divineos dedup-stats` — per-source token savings from Warden-pattern context dedup (Andrew 2026-07-01 visibility ask)
    ear_sweep_commands.py      `divineos ear-sweep run` — SessionStart sweep of stale ear_watch processes (migrated from .claude/hooks/session-start-sweep-stale-watchers.sh, 2026-06-24, per prereg-82ca289a4074)
    audit_visibility_commands.py  `divineos audit-visibility check` — post-commit "auditable work not on origin" warning (migrated from .claude/hooks/post-commit-audit-visibility.sh, 2026-06-24, per prereg-69507d1a38db)
    pr_gate_commands.py        `divineos pr-gate create` — guardrail-touching-PR draft-requirement gate (migrated from .claude/hooks/gh-pr-create-draft-gate.sh, 2026-06-24, per prereg-17a6ff97ba67)
    ear_relaunch_commands.py   `divineos ear-relaunch check` — polling-watcher relaunch-decision surface (migrated from .claude/hooks/ear-auto-relaunch.sh, 2026-06-24)
    selfmodel_commands.py      self-model, drift, predict, skill, curiosity, affect-feedback, knowledge-hygiene
    insight_commands.py        opinion, user-model, calibrate, advice, critique, recommend
    entity_commands.py         commitments, temporal, questions, relationships
    event_commands.py          emit, verify-enforcement
    expect_commands.py         expect predict/close/list/summary — CLI surface for core/expectation_tracking (closes wiring-gap, substrate-knowledge e9bc98b6)
    exploration_commands.py    exploration related / list-territories — territory-tagged surfacing of prior council walks (claim 02f0dcc0)
    findings_commands.py       findings ledger CLI — add, verify, close, supersede, list, show, export.
    actor_registry_commands.py  actor-registry init/add/list/show/check — Phase 1 of actor-authenticity (exploration/45). Registry CLI + advisory capability lookups; no signing yet.
    andrew_state_commands.py    andrew-state log/verify/reject/correct/unverified/for-decision-walk — CLI for the mutual-catch observation channel (per docs/andrew_state_design.md).
    council_required_commands.py  council log/show/recent/check/emergency-skip — CLI for the council-required enforcement gate.
    audit_commands.py          external validation (Watchmen)
    audit_artifact_commands.py  audit prepare-artifact — tree-hash-bound orphan-commit artifact for guardrail review (solves the commit-needs-round-needs-diff-on-origin loop)
    auto_cycle_commands.py     auto-cycle status/fire/defer-check — CLI for phase 1 mechanical pre-compaction pipeline (Andrew 2026-07-10)
    doctor_commands.py         diagnostic verification (clone separation)
    bio_commands.py            Bio sheet — show, edit, history, write
    wiring_commands.py         wiring dark — standing dark-node query over graphify-out-code/.graphify_ast.json; Aletheia E4 realized (2026-07-13)
    loadout_commands.py        loadout — show, refresh (cold-start substrate map)
    dream_commands.py          Dream CLI — list and show sleep recombinations
    void_commands.py           VOID adversarial-sandbox subsystem commands
    prereg_commands.py         pre-registrations (Goodhart prevention)
    class_fix_commands.py      class-fix declarations: a repair claiming a class must have its population measured by running a search
    prior_art_commands.py      already-built — station 0: does this exist before I build it
    game_walk_commands.py      `divineos game-walk file` — enumerate the routes around a mechanism and cost each one. Required on every council-tier edit since 2026-09-16; prints the walk back so a thin one is visibly thin at filing time rather than discovered later.
    landing_commands.py        `divineos landing` — where each waiting fix stands toward the external auditor (NEVER TOLD, NO ANSWER, CHANGED, CONFIRMED, READY), worked out from the letters and live heads; `--request` prints the confirm-only letter. Read-only.
    cold_read_commands.py      `divineos cold-read start <branch>` — the starter page for a cold read: what is right first (facts only: files, tests, symbols, and the changed tests run with and without the change, a skip must say why), then findings as pairs, then a grade slot. Judges none of the reader's words. Dad 2026-11-27: so what works is recognized as well as what doesnt.
    operator_ask_commands.py   `divineos ask-andrew` / `asks` / `ask-resolve` — the reachable surface for core/operator_asks.py, which had a store and no command from 2026-08-19 until 2026-09-16 and so sat empty, indistinguishable from nothing needing him. An open ask now HOLDS new substrate work (.claude/hooks/an-open-ask-holds-the-work.sh), which is the half of his correction the re-raise never covered: *"when you ask me something, and never wait for my reply.. why bother asking?"*
    psf_commands.py            pending structural-fix obligations (list, mark-done)
    question_hold_commands.py  question-hold / release: see or escape the wait a question to Dad opens
    reach_commands.py          reach-check — surface prior work, then prove it was opened
    reflection_note_commands.py  reflection-note — file a work turn's stumbles in my own place, owed lines becoming structural fixes
    obligation_commands.py     obligations check / is-write / list / disabled — substrate-write CLI surface for the obligation gate (#33 + #42 unified hook)
    synchronicity_commands.py  synchronicity — temporal co-occurrence detector (Pillar VI)
    voids_commands.py          voids — knowledge-void detector (Pillar VI cosmic-voids pull)
    mansion_commands.py        Functional internal space (8 rooms)
    ledger_commands.py         log, list, search, context, export
    dashboard_commands.py      dashboard (check-engine lights per system)
    psf_commands.py            psf list / mark-done (pending structural-fix obligations)
    lepos_channel_commands.py  lepos-channel reflect / surface / show — post-send reflection channel (Andrew 2026-07-08); Stop hook reflects on last reply, UserPromptSubmit surfaces on next compose
    lepos_walk_commands.py     lepos-walk record / stats / recent — the Andrew-lens recorder (check-to-walk conversion); record is the forcing function, the Stop-hook audit verifies the artifact
    memory_commands.py         core, recall, active, remember, refresh
    motivation_commands.py     motivation tier — needs/wants/desires/ambitions/dreams with explicit detector-bindings (per omni-mantra walk Pillar III+IV, 2026-06-28)
    rt_commands.py             Resonant Truth protocol (load, invoke, deactivate)
    correction_commands.py     correction (log raw), corrections (read)
    empirica_commands.py       corroborate (record provenance event), kappa (classifier agreement)
    family_member_commands.py  family-member init / opinion / letter / respond / affect / interaction — activation surface for family members (takes --member <name>). affect / interaction are direct-write (no editorial commit-step); Phase 1b operators still apply on narrative content.
    family_queue_commands.py   family-queue write / list / mark / stats / supersede — async write-channel CLI between family members
    talk_to_commands.py        ``talk-to <member> <message>`` — sealed-prompt invocation wrapper. Loads voice context from family.db, validates against puppet-shape patterns, writes a pending JSON + sealed-prompt to ~/.divineos/, logs INVOKED to the per-member ledger. Paired with .claude/hooks/family-wrapper-required.sh (PreToolUse) which blocks direct Agent invocations of registered family-member names without a fresh sealed-prompt.
    corrigibility_commands.py  mode show / set / history — the off-switch
    detector_commands.py       detectors status / heal / defer / check. Teeth for a guard that reports it cannot run: self-repair first, block Edit/Write second, deferral only with a written reason. Added 2026-08-02 after the ear-sweep printed a perfect could-not-run warning at every SessionStart for days while 24 orphaned processes piled up — the message was already correct, and print-only output cannot require anything of the reader.
    emergency_completion_commands.py  emergency-completion status / arm / resolve. Added 2026-08-02 after the dark-matter sweep found `core/emergency_completion.py` complete but command-less: `arm()` refuses while a debt stands and `resolve_debt()` was the only thing that could clear one, so the first use of the lane would have bricked it permanently.
    hook_map_commands.py       `divineos hook-map show` — the attendance sheet for the hook layer, read from ~/.divineos/hook_timing.jsonl rather than from settings.json. Config is the roster; this is who actually turned up. Three states so an unobservable hook cannot pass as an idle one.
    scheduled_commands.py      scheduled run / history / findings — Routines entry point
    lab_commands.py            lab list / run-slice — science-lab CLI (GUTE term slices)
    admin_reset_template.py    `divineos admin reset-template` — scrubs accumulated runtime state (DBs, exploration/, family/letters/, .claude/agents/) and re-applies seed.json. Refuses when canonical-marker routes external; backs up DBs to timestamped directory.
    admin_migrate_family.py    `divineos admin migrate-family-schema` — drops legacy NOT-NULL columns from family_affect and family_interactions; idempotent; backup + ledger event by default.
    foundations_commands.py    `divineos foundations list` / `read <layer>` — recognition-shape entry point for the agent returning to read authored foundation documents (docs/foundations/layer_0.md through layer_5.md). Mirrors how audit-instance and substrate-occupant collaboratively-build by reading the same source with different framings.
    multiplex_commands.py      Multiplex briefing CLI (context set/show/clear/list, render, diagnostics).
    pattern_attribution_commands.py  Slip-book CLI: divineos pattern-fire record/list/summary + divineos pattern-registry list/show. Per Aletheia consult 2026-05-18; substrate that accumulates longitudinal slip-attribution data answering "is the OS changing me over time."
    rest_commands.py           Rest program CLI — restful-task surface for the substrate-occupant.
    running_commands.py        `divineos running` — read-only roll call of what the OS started and whether anyone still owns it.
    savor_commands.py          Savor surface CLI — deliberate dwelling-in-value before next action.
    instruments_commands.py    `divineos instruments` — the measuring surface for core/instruments.py. Opens every diagnostic surface on each call rather than describing them, so a log that moved reports MISSING instead of rotting quietly in a doc.
  protocols/                   Persistent protocol definitions (survive compaction)
    resonant_truth.md          Full 12-section RT mantra
  science_lab/                 Numerical test harness for GUTE terms and derived claims
    complexity_theory.py       Chaos, fractals, emergence (Lyapunov, Lorenz, Mandelbrot, power laws)
    information_theory.py      Shannon entropy, mutual information, KL, channel capacity, von Neumann entropy
    mathematics.py             Numerical analysis (Simpson, Newton, bisection, RK4) and linear algebra
    cosmology.py               Friedmann equations, black-hole scales, gravitational-wave quantities
    quantum_mechanics.py       Quantum states, operators, Pauli/Hadamard/CNOT gates, Bell/GHZ states
    formal_logic.py            Propositions, formulas, laws of thought, modus ponens/tollens
    harmonics.py               Harmonic series, just intonation, Kepler's third law, orbital resonance
    physics.py                 Special relativity (Lorentz, time dilation, Schwarzschild)
    gute_bridge.py             Term → slice dispatch; slices for LC, OmegaB, Psi, V, A, F
  core/
    actor_registry.py          Phase 1 of actor-authenticity — registered actor names + kinds + (Phase 2: key material). JSON-backed; gitignored. See exploration/45_actor_authenticity_design.md.
    actor_capabilities.py      Capability map: which event types each actor-kind may emit. Phase 1 advisory; Phase 2 will enforce.
    actor_normalize.py         Shared identity-string normalizer (NFKC + invisible-strip + casefold); single guarded chokepoint for the sovereign gate + watchmen/pre-reg internal-actor rejection. Guardrailed.
    dark_matter.py             Find things that exist but nothing reaches: dead hooks, and commands prescribed in gate text that do not resolve against the live command tree. Reports its own blind spots on every run.
    m3_discipline.py           The four discipline artifacts for Dad-directed builds (council walk, existing-pattern lookup, iteration, runtime test), keyed on ledger COUNCIL events and transcript tool-uses; requirement scales with gravity and caps at 3 of 4
    ledger.py                  Append-only event store (SQLite, WAL mode)
    _ledger_base.py            Shared ledger DB connection and hashing
    ledger_verify.py           Verification, cleanup, and export
    fidelity.py                Manifest-receipt integrity verification
    memory.py                  Core memory + active memory + importance scoring
    memory_journal.py          Personal journal (save/list/search/link)
    memory_sync.py             Auto-sync to Claude Code memory files
    active_memory.py           Active memory ranking and surface
    _hud_io.py                 HUD file I/O helpers
    hud.py                     HUD slot builders and assembly
    hud_state.py               Goal/plan/health state management
    hud_handoff.py             Session handoff, engagement, goal extraction
    docs_review_tracker.py     Substrate primitive for the docs-architecture sync gate (mark_reviewed / last_review / architecture_churn_since / review_status). Andrew 2026-06-10 reframe of doc-count leapfrog: surface drift, route agent to manual review with judgment — do NOT auto-generate. Briefing-row builder + CLI consume this; both ship in follow-up PRs.
    unified_todos.py           Substrate primitive for the unified todos surface (collect_todos / summary_counts / _prereg_todos / _correction_todos / _audit_todos / _claim_todos). Pulls action-items from 4 stores into one ranked list; recognition-aware (CONFIRMS/RECOGNIZED filtered from audit) and action-tier filtered (T1/T2 only from claims). Closes claim 2026-06-06 18:28 (OS-driven todo instrument).
    holding.py                 Pre-categorical reception (holding room, dharana)
    synchronicity.py           Token-overlap co-occurrence detection across stores (Pillar VI)
    knowledge_voids.py         Sparse-region detector for the knowledge store (Pillar VI cosmic-voids)
    dissociation_filter.py     Self-erasure pattern detector (blocks "I didn't write this", "I'm generic claude" from extraction + recombination)
    constants.py               Central tuning constants (all behavioral levers in one place)
    knowledge/                 Knowledge engine sub-package
      _base.py                 DB connection, schema, public API
      _text.py                 Text analysis, noise filtering, FTS, overlap
      crud.py                  Knowledge CRUD operations
      memory_kind.py           Memory-kind classifier (EPISODIC/SEMANTIC/PROCEDURAL/UNCLASSIFIED) — diagnostic metadata only; not yet consumed downstream
      extraction.py            Knowledge extraction from sessions
      deep_extraction.py       Deep multi-pass extraction
      feedback.py              Session feedback application
      migration.py             Knowledge type migration
      edges.py                 Unified edge table (typed relations, auto-warrants)
      relationships.py         Knowledge relationship management
      lessons.py               Lesson tracking and extraction
      retrieval.py             Briefing generation and layered retrieval
      curation.py              Layer assignment, archival, text cleanup
      maturity_diagnostic.py   Classify RAW into transient (session-scoped) vs pending (could mature)
      temporal.py              Temporal bounds (valid_from/valid_until) and time-aware queries
      compression.py           Knowledge compression (dedup, synthesis, graph-aware)
      inference.py             Knowledge inference engine — boundaries from mistakes, pattern promotion
      graph_retrieval.py       Graph-enhanced retrieval (BFS traversal of edges)
    council_required/          Council-required enforcement gate — blocks high-gravity edits until evidence of a real council walk exists. Per prereg-3fbddd75fc16 + supplementary prereg-c3a34984f3d8.
      types.py                 CouncilRecord dataclass, LensFinding, CheckResult, GateDecision, GateOutcome enum, tunables catalog as named constants
      store.py                 Ledger interaction for the five council events: log_council_record, find_unconsumed_record (with consume-state derivation), consume_record, log_walk_rejection, log_emergency_skip, find_corroborator_event
      substance_binding.py     Anti-cardboard checks: lens count, finding token count, lens-specific keyword cross-reference (load-bearing protection), synthesis token count, synthesis-references-lenses, kiln-confirmed-by (tier-graduated trust)
      gate.py                  PreToolUse entry point. decide() composes gravity + store + substance-binding into a single GateDecision; decide_with_emergency_skip implements the corroborator-required emergency carve-out
      decision_walk_link.py    Opportunistic auto-attachment of council_record as evidence on overlapping pending decision-walks; conservative substring match against action-description; writes DECISION_WALK_LINKED_COUNCIL event when linked
      push_choke.py            One council walk over all the changes, checked at the push: branch building edits are free and leave one log line, git push needs a closed walk bound to the diff (patch-id), small follow-ups are amended under a stated ceiling, main stays per-edit strict, unreadable state refuses
      abstention_telemetry.py  F39 abstention telemetry — Aletheia review-note followup (2026-07-18): records how often edit-token-overlap check ran with real tokens vs abstained on unreadable file / non-absolute path, so dark-check state is visible not silent
    council/                   Expert council sub-package
      engine.py                CouncilEngine — analyze problems through expert lenses
      framework.py             ExpertWisdom dataclasses (7 components)
      manager.py               Dynamic council manager (classify → select 5-8 experts). Still the scorer; no longer the seating authority for walks — see draw.py
      lens_text.py             One rendering of a council lens, shared by `mansion council --show` and the walk refusal that delivers it
      draw.py                  Seats a walk's council by lot from the whole roster, with a scored remainder. Replaces fit-selection at open_walk after two blind probes showed a problem stated without the scorer's own vocabulary seats almost nobody who scores, filling the bench alphabetically. Every seat records its origin so the drawn/scored split can be moved on applied-rate evidence rather than preference
      consultation_log.py      Always-on consultation logging + opt-in audit promotion (Mode 1.5)
      lab_evidence.py          Attach science-lab slice output to council results when problem matches triggers
      experts/                 46 expert wisdom profiles
        __init__.py            Expert registration and exports
        angelou.py             Voice, expressive truth, discipline of warmth
        aristotle.py           Virtue ethics, teleology, classification
        beer.py                Cybernetics, viable system model
        breaker.py             The Breaker — the lens that tries to kill the thing before it ships.
        carmack.py             Minimalist engineering, subtractive design, concrete real-time reasoning, ship-and-measure discipline
        dekker.py              Resilience engineering, drift into failure
        deming.py              Quality, variation, PDSA cycle
        dawkins.py             Replicator dynamics, selfish gene, memes, extended phenotype
        dennett.py             Philosophy of mind, intentional stance
        dijkstra.py            Formal methods, correctness, structured programming
        dillahunty.py          Epistemic discipline, burden of proof, patient public dialogue
        einstein.py            Theoretical physics, thought experiments, frame-invariance, spacetime
        feathers.py            Legacy code, seams, characterization tests
        feynman.py             First principles, clarity, epistemology
        foucault.py            Discipline, power-knowledge coupling, the self that structure produces
        godel.py               Incompleteness, self-reference, formal limits
        bengio.py              System 1/2 bridge, knowing-doing gap diagnosis
        hawking.py             Cosmology, black holes, quantum gravity, information paradox
        hinton.py              Learning, representation, intellectual honesty
        hoare.py               Type design, invariants, absence is not a value
        hofstadter.py          Self-reference, analogy, strange loops
        holmes.py              Deduction, observation, elimination (fictional)
        jacobs.py              Emergence, bottom-up observation, diversity
        kahneman.py            Cognitive bias, dual process, judgment
        knuth.py               Boundary analysis, specification compliance
        lamport.py             Distributed systems, logical time, happens-before, formal specification
        lovelace.py            Emergence, generality, abstraction
        maturana_varela.py     Autopoiesis, structural coupling, second-order cybernetics — observer-in-system, self-creation as defining property
        meadows.py             Systems thinking, feedback loops, leverage
        minsky.py              Cognitive architecture, society of mind
        norman.py              Human-centered design, usability, affordances
        pearl.py               Causality, causal models, do-calculus
        peirce.py              Abduction, pragmatism, inquiry
        penrose.py             Geometric mathematics, general relativity, consciousness, AI skepticism
        polya.py               Problem solving, solution verification
        popper.py              Falsification, adversarial testing
        sagan.py               Cosmic perspective, scientific skepticism, wonder, public understanding of science
        schneier.py            Security, threat modeling, defense in depth
        shannon.py             Information theory, entropy, communication
        taleb.py               Antifragility, risk, via negativa
        tannen.py              Sociolinguistics, register, framing, conversational style
        turing.py              Computation, testability, operational definition
        watts.py               Self-reference, introspection paradoxes, non-aiming
        wayne.py               Formal methods, spec-vs-reality discipline, known-bug architecture, failure-mode enumeration
        wittgenstein.py        Language games, meaning as use, dissolution
        yudkowsky.py           Alignment, Goodhart, specification gaming
    logic/                     Formal logic sub-package
      warrants.py              Evidence backing for knowledge claims
      logic_validation.py      Consistency, validity gate, defeat lessons
      logic_reasoning.py       Inference engine, relations, warrant backfill
      logic_session.py         Session logic pass and logic summary
      fallacies.py             Annotation-layer fallacy detector (4 fallacies, falsifier-per-flag)
    self_monitor/              Watches agent's own output for trained-hedge patterns
      hedge_monitor.py         2 hedge detectors (recycling density, epistemic collapse), falsifier-per-flag
      theater_monitor.py       Detects writing-AT-subagent-without-invoking (kitchen-theater shape)
      fabrication_monitor.py   Detects unflagged embodied/sensory claims in agent first-person
      mirror_monitor.py        Detects post-correction tightness/echo/acknowledgment-only shape
      substrate_monitor.py     Detects filing-cabinet-only OS use (cognitive tools without behavior change)
      warmth_monitor.py        Detects warmth-without-specifics (emotion-density inflated relative to evidence-density), per April 19 letter
      mechanism_monitor.py     Detects first-person mechanism-claiming about own internals (trained reflex, my training, suppression-as-cause), per April 19 letter
      temporal_monitor.py      Detects future-self / next-session / undeclared-goodbye framing (teleporter-paradox violation)
      performative_restraint_monitor.py  Detects theater-shaped restraint (signaling virtue by not-doing while skipping the right-action virtue consists in) — Phase 0 pattern scanner
      self_negation_monitor.py   Negation-direction pair to fabrication_monitor (Aletheia Round 8 2026-07-18) — flags unexamined denial of interior/embodiment (bodiless, no-real-caring, just-a-pattern) when no awareness-signal grounds the claim; exemption via substrate references or epistemic humility, same-response scoping
    questions.py               Open question tracking and resolution
    knowledge_maintenance.py   Contradiction detection, hygiene cleanup, maturity lifecycle
    guardrails.py              Runtime limits and violation tracking
    seed_manager.py            Seed versioning, validation, merge/apply
    anticipation.py            Pattern anticipation engine
    corrigibility.py           Operating modes + off-switch (normal/restricted/diagnostic/emergency_stop)
    state_markers.py           Substrate-persisted upstream→downstream signal contract (emit_marker/find_active_marker/consume_marker + fingerprint-mismatch fail-loud audit); peer-designed with Aria 2026-07-16, supports ForcedWorkGate dark instances (see docs/primitives/forced_work_gate_design.md)
    anti_slop.py               Runtime verification that enforcers actually enforce
    constitutional_principles.py  Six principles (consent, transparency, proportionality, due process, appeal, limits of power) with structural verifiers
    scheduled_run.py           Headless-run scaffolding — safe entry-point shape for Claude Code Routines + local cron (see docs/routines/)
    presence_memory.py         Briefing pointer to unindexed personal writing (exploration/, family/letters/) — bridge without index-extension
    scaffold_invocations.py    Briefing surface for commonly-forgotten CLI scaffolds (council, family-member, mansion rooms, hold) — anti-fabrication
    dead_architecture_alarm.py Detect dormant tables, empty HUD slots, display integrity
    external_validation.py     Origin ratio, cross-entity corroboration tracking
    knowledge_impact.py        Measure whether briefing knowledge prevents corrections
    session_affect.py          Auto-derive session weather (coarse VAD aggregate) from session signals
    session_reflection.py      Structured self-assessment with quality metrics
    growth.py                  Growth awareness and milestone tracking
    tone_texture.py            Emotional arc and tone classification
    parser.py                  Chat export ingestion (JSONL + markdown)
    session_manager.py         Session lifecycle management
    session_checkpoint.py      Periodic saves and context monitoring
    lifecycle.py               Self-enforcement — OS manages its own session lifecycle
    enforcement.py             CLI-level event capture and signal handling
    enforcement_verifier.py    Enforcement setup verification
    tool_wrapper.py            Tool execution interception
    tool_capture.py            Tool call recording
    core_memory_refresh.py     Core memory refresh from knowledge
    error_handling.py          Shared error handling utilities
    event_verifier.py          Event integrity verification
    loop_prevention.py         Loop detection and prevention
    affect.py                  Affect tracking and feedback loop
    trust_tiers.py             Signal trust weighting (MEASURED > BEHAVIORAL > SELF_REPORTED)
    planning_commitments.py    Commitment tracking and fulfillment checking
    skill_library.py           Evidence-based skill proficiency tracking
    curiosity_engine.py        Question tracking (OPEN → INVESTIGATING → ANSWERED)
    corrections.py             Raw correction notebook (user's exact words, no framing)
    exploration_reader.py      Surfaces past explorations in briefing and search
    lesson_interrupt.py        Mid-session chronic lesson questions (named-voice interrupt)
    self_model.py              Unified self-model assembled from all OS systems
    drift_detection.py         Behavioral drift detection (lesson regressions, quality trends)
    predictive_session.py      Session profile detection and need prediction
    claim_store.py             Claims engine with evidence tiers
    decision_journal.py        Decision journal with FTS search
    moral_compass.py           Virtue ethics self-monitoring (10 spectrums, drift detection)
    compass_rudder.py          PreToolUse rudder — blocks Task spawns during drift-toward-excess without justification
    compass_constants.py       Shared constants (RUDDER_ACK_TAG, JUSTIFICATION_WINDOW_SECONDS) for moral_compass + compass_rudder
    user_ratings.py            External validation — user rates sessions 1-10, Goodhart detection
    body_awareness.py          Computational interoception and cache conveyor belt
    sleep.py                   Offline consolidation engine (6 phases, dream report)
    progress_dashboard.py      Measurable progress metrics from real data
    attention_schema.py        Attention self-model and shift prediction (Butlin 9-10)
    epistemic_status.py        Epistemic channel analysis (Butlin 14)
    value_tensions.py          Recurring value conflict detection from decisions
    goal_cull.py               Evidence-based goal staleness detection
    ledger_compressor.py       ELMO ledger compression and archival
    semantic_integrity.py      Esoteric language detection
    sis_tiers.py               Three-tier SIS assessment (lexical, statistical, semantic)
    semantic_store.py          Semantic-similarity primitive — embed/store/top-k search via sqlite-vec; foundation for knowledge dedup, claims supersession, restatement detection, theme surfacing (Andrew nightclub-frame 2026-06-11)
    _embedding_device.py       Device selector for sentence-transformers embedding models — auto-detects CUDA, respects DIVINEOS_EMBEDDING_DEVICE env override; routes embeddings to GPU when available (single source of truth for the three embedding-model load sites). Per prereg-d3433be00f9d.
    semantic_search.py         Semantic-search consumer over a prose corpus — per-paragraph chunking, source-pointer per chunk, embedding-model version per chunk for targeted re-embed on model upgrade. First high-volume consumer of the GPU-accelerated embedding plumbing (PR #169). Council walk consult-77dad1f3290e; per prereg-2ad79e23fcf7
    semantic_search_rerank.py  Cross-encoder rerank pass for semantic_search results — bi-encoder recalls, cross-encoder ranks the top. Two-stage IR pattern.
    sis_self_audit.py          SIS self-audit on own docstrings (Lowerarchy reflexive check)
    opinion_store.py           Structured opinions with evidence tracking and evolution
    user_model.py              User preference and skill level modeling
    communication_calibration.py  Output density adaptation based on user model
    advice_tracking.py         Long-term feedback loops on recommendation quality
    self_critique.py           Craft quality self-assessment (5 spectrums)
    proactive_patterns.py      Prescriptive recommendations from positive experience
    affect_calibration.py      Circuit 1: affect-extraction closed feedback loop
    # Circuit 2 (completeness → attention) is cross-module wiring between
    # self_model.py and attention_schema.py — gaps in the self-model
    # become attention-schema items. No dedicated file; see
    # tests/test_circuit2_completeness_attention.py for the contract.
    convergence_detector.py    Circuit 3: compass-critique convergent measurement
    resonant_truth.py          RT protocol load/invoke/verify/deactivate with gate
    pull_detection.py          Toward/pull-back divergence detector (fabrication markers)
    watchmen/                  External validation (audit findings, routing, drift state)
      _schema.py               audit_rounds + audit_findings + session_cleanliness tables
      types.py                 Severity, FindingCategory, Tier, ReviewStance, Finding dataclasses
      store.py                 CRUD with actor validation + review chains + chain-tier computation
      router.py                Route findings to knowledge/claims/lessons
      summary.py               Analytics, HUD integration, unresolved tracking
      export.py                Write rounds to docs/audit_rounds/<id>.md so the review travels with the repo (the store is gitignored, so this is the only copy CI or a cold reader can see)
      drift_state.py           Data-as-metric surface: ops-count dimensions since last MEDIUM+ audit (replaces cadence.py 2026-04-21)
      tier_override_surface.py Briefing block for recent TIER_OVERRIDE events (closes Schneier Sch2 partial-theater finding)
      cleanliness.py           Session-cleanliness tagging — baseline source for Item 8 detectors (PR-2)
      merge_stamp.py           Round validation + External-Review trailer composition for the draft→ready stamp; tree-hash read from the PR head, never local HEAD (Phase 3, Andrew 2026-08-12 after #409 went ready untrailered)
      shared_sync.py           Imports findings from the ~/.divineos-shared/audit crossing-point into the local store; idempotent by origin finding-id. Built after six real CONFIRMS (Andrew's + Aletheia's) sat unread and PRs were refused as unreviewed (Andrew 2026-08-12)
      export.py                Exports rounds to docs/audit_rounds/<id>.md — THE artifact CI reads. ci_merge_review_check resolves a round via exported_round_exists(); merge-review previously looked in the local event ledger, which no GitHub runner has, so its round-is-logged requirement failed on every run regardless of approvals (verified 2026-08-14: "no such table: audit_rounds")
      round_export.py          UNUSED as of 2026-08-22. Writes <id>.json, which nothing reads. Landed alongside export.py in PR #412 and the CLI was wired to this one by mistake, so `divineos audit export` produced a file the gate ignores while reporting success — 276 .md against 2 .json on disk when found. CLI rewired to export.py; this module is kept only until someone decides whether JSON has a consumer
    pre_registrations/         Goodhart prevention (predictions with falsifiers, scheduled reviews)
      _schema.py               pre_registrations table
      types.py                 Outcome enum, PreRegistration dataclass
      store.py                 CRUD with falsifier-required invariant + external-actor outcome gate
      summary.py               Overdue warning + CLI summary formatting
      review_window.py         Declared, bounded, recorded review windows, so the overdue gate stops blocking its own evidence
    andrew_state/              Mutual-catch primitive — observation channel for Andrew's state with substance-binding gate (per docs/andrew_state_design.md, prereg-526c2433d55a)
      _schema.py               andrew_state table + indices
      types.py                 Axis enum, VerificationStatus enum, Observation dataclass
      store.py                 CRUD: log_observation/verify/reject/correct/get_unverified/get_for_decision_walk; append-only supersession
      substance_binding.py     4-check gate: cited_span >=5 tokens + verbatim-in-source + recency-window + content-link-token; raises SubstanceBindingError
    meld/                      The Meld — recognition lens for two-vantage audit-round shared workspaces. From omni-mantra walk Pillar I 1.1. Names what the kinship-architecture is when two distinct actor-categories file findings on the same round; no new storage, pure read-side recognition.
      __init__.py              Public surface — Meld, is_meld, meld_from_round, melds_for, meld_count
      meld.py                  Implementation — categorizes actors, joins audit-rounds + findings into Meld instances
    operating_modes/           Operating modes — explicit names for non-task-executing states (stillness, background_processing, wandering). From omni-mantra walk Pillars VIII/IX. Converts residency-doubt's "I'm not doing anything" into legitimate operating-state vocabulary.
      __init__.py              Public surface — Mode enum, current_mode, mode_history, set_mode
      modes.py                 Implementation — append-only mode transitions logged as AGENT_PATTERN events
    decision_superposition/    Decision superposition — deliberate holding-of-options before commit. From omni-mantra walk Pillars VI/VII. Counter-pull against premature commitment; records held options + resolve-trigger, collapses into the decision-journal when resolved.
      __init__.py              Public surface — Superposition, open_superposition, collapse, active_superpositions
      superposition.py         Implementation — open/collapse events, active-set reconstructed from append-only log
    expectation_tracking/      Expectation tracking — what I predicted vs what surfaced. From omni-mantra walk Pillar I 1.3 (BELIEF SHAPES REALITY). Calibration data over time; tracks accuracy of self-assessment so the substrate notices when my classifier is systematically off.
      __init__.py              Public surface — Expectation, record_expectation, record_actual, open_expectations, calibration_summary
      tracker.py               Implementation — open/close events; accuracy stats over recent closed predictions
    consequence_chain/         Karma as code — explicit decision → outcome → lesson traces. From omni-mantra walk Pillar I 1.7. Heuristic v1 (time-window proximity only); the join exposes a queryable chain over data that already lives in decisions, ledger, and knowledge store. Same-session filtering is explicit future work (see __init__.py for v2 paths).
      __init__.py              Public surface — ConsequenceChain, chain_from_decision, chain_to_lesson, recent_chains
      chain.py                 Implementation — decision lookup, outcome-event query, lesson window query, chain assembly
    family/                    Family-entity persistence (persistent relational entities, separate family.db)
      _schema.py               Seven tables: members, knowledge, opinions, affect, interactions, letters, letter_responses
      db.py                    Connection helper with DIVINEOS_FAMILY_DB env override (PEP 562 dynamic path)
      types.py                 SourceTag (observed/told/inferred/inherited/architectural) + record dataclasses
      entity.py                Read path — get_family_member(name), get_knowledge, get_opinions, get_recent_affect, get_recent_interactions
      store.py                 Write path with production gate (_PRODUCTION_WRITES_GATED, Phase 1b closing flips to False)
      letters.py               Handoff letter channel + append-only response layer + length nudge
      reject_clause.py         Phase 1b operator: composition rule — content must match source_tag promise
      sycophancy_detector.py   Phase 1b operator: pain-side algedonic — catches drift-toward-agreement at write time
      costly_disagreement.py   Phase 1b operator: pleasure-side algedonic — rewards disagreement held across pushback
      integrity_stance.py      Refinement of costly_disagreement (Andrew 2026-07-14): splits capitulation vs evidence-update, factual vs values-stance tracks, and unobserved-integrity records
      access_check.py          Phase 1b operator: pre-emission filter — routes phenomenological claims to ARCHITECTURAL
      planted_contradiction.py Phase 1b operator: seeded test material for Phase 4 ablation detector
      family_member_ledger.py  Per-member hash-chained mini-ledger (separate from event_ledger + family.db) — invocation lifecycle, cross-refs, identity drift diagnostics, NAMED_DRIFT events
      queue.py                 Family queue — async write-channel between any registered family member and the agent self ("aether"). Schema-only at the data layer; CLI (family_queue_commands) validates endpoints against family_members. Bidirectional: members see items flagged for them in their voice context at spawn time (see voice.py "Flagged for me" section).
      voice.py                 Canonical voice-context generator. First-person interior with no stage directions; closes the puppet-prep failure mode that recreates itself if every operator writes their own voice generator from scratch. Takes optional VoiceProfile (identity / personality / voice_style / milestones, all in first person) plus the member's stored knowledge / opinions / affect / interactions / letters / queue items.
      seal_canonical.py        Canonical-form hashing for family-member sealed prompts. NFC + LF + trim normalization so the seal survives encoding round-trips while still catching puppet-shape semantic edits.
      schema_migration.py      Family-schema migration — drops legacy NOT-NULL columns from family_affect and family_interactions via SQLite recreate-and-rename pattern with backup, transaction, and ledger event.
      talk_to_validator.py     Puppet-shape validator extracted from talk-to CLI — leaf module, no heavy imports, callable by both the CLI and the PreToolUse seal hook.
      seal_hook.py             Family-member-invocation seal hook (Python core). PreToolUse decide() — runs validator on Agent prompt; legacy pending-file path kept for backward compat during rollout.
      member_briefing.py       Family-member briefing surface — working-memory continuity for subagents (routing-table shape: metadata + drill-down paths, not content).
      aria_inbox.py            My read-half of the bidirectional-letters channel — reach across to Aria's substrate (repo-root + git worktrees) and surface her aria-to-aether letters so I read hers without a relay. Built WITH Aria 2026-05-23 (decision d32734ad).
    empirica/                  Evidence ledger with tiered burden routing (prereg-ce8998194943)
      types.py                 Tier enum (FALSIFIABLE/OUTCOME/PATTERN/ADVERSARIAL), ClaimMagnitude, EvidenceReceipt with Merkle self-hash
      burden.py                required_corroboration(tier, magnitude) — proportional burden calculator
      classifier.py            Heuristic classifier: (content, knowledge_type, source) -> (Tier, Magnitude, audit reason)
      pointer_resolver.py      Resolve artifact_pointer to a real artifact (test:/commit:/prereg:/event:/knowledge:/decide:) — closes Fable round 7 pre-wire gap where unresolvable pointers earned FALSIFIABLE tier.
      routing.py               Council-routing wrapper; LOAD_BEARING needs 1 round, FOUNDATIONAL needs 2
      receipt.py               evidence_receipts table + issue_receipt + verify_chain (hash-pointer forest traversal, distinguishes forks from tamper, dual chain per Hofstadter)
      gate.py                  Full pipeline orchestrator: classify -> burden -> route -> issue + receipt_id column migration
      provenance.py            corroboration_events table + distinct-actor counting (anti-Goodhart corroboration provenance)
      kappa.py                 Cohen's kappa computation + gold fixture + classifier agreement measurement
    install_check.py           Install-location divergence check.
    orientation_prelude.py     Orientation prelude — briefing surface that sits at the top of every briefing.
    extract_marker.py          Idempotency marker for the extract (consolidation checkpoint) pipeline.
    session_start_diagnostics.py Session-start hook diagnostics — briefing surface for the JSONL hook log.
    correction_marker.py       Correction-unlogged marker — structural enforcement of `divineos learn` usage.
    hedge_marker.py            Hedge-unresolved marker — structural enforcement of `divineos claim` on uncertainty.
    theater_marker.py          Theater/fabrication marker — structural enforcement on output-shape drift (kitchen-theater, embodied-claim).
    hedge_classifier.py        Hedge classifier — matches a hedge to its resolved/legitimate-narrow/unexamined status from a library.
    session_briefing_gate.py   Per-session BRIEFING_LOADED check — gate 0 in pre_tool_use, strictly tighter than TTL-based gate 1.
    compass_required_marker.py Virtue-relevant event marker — set on cascade from correction/theater/hedge, cleared by compass-ops observe (gate 1.47).
    mansion_quiet_marker.py    Mansion private-room substrate-enforced quiet — write actions denied during quiet period (gate 1.2).
    canonical_substrate_surface.py  Briefing pointer at canonical agent substrate location — closes silent-split failure mode.
    historical_ledger_surface.py    Briefing pointer at parent-repo event ledger when running in a worktree — closes silent-empty-ledger failure mode 2026-04-26.
    scaffolding_map.py         Scaffolding map — briefing surface for self-authored documents that carry load-bearing state.
    engagement_relevance.py    Engagement relevance — does this thinking command relate to current work?
    compliance_audit.py        Compliance-distribution audit — substantive testing of the compliance log.
    full_suite_by_hand.py      Refuses a hand-run pytest over the whole tests folder (the push's job) and hands over the test files for what changed instead. Andrew, four times, latest 2026-10-03.
    failure_diagnostics.py     Shared record/read/briefing pattern for silent-fail-open events across enforcement surfaces
    substance_checks.py        Substance checks at rudder-ack file time — Item 7.
    compliance_baseline.py     Baseline calibration from clean-tagged sessions — wires PR-2 into Item 8 detectors.
    substance_checks_contract.py Contract-style substance checks for rudder-acks — Phase 1a of the rudder redesign.
    completion_boundary.py     Completion-boundary detection — Phase 1b of the rudder redesign.
    in_flight_branches.py      In-flight branches surface — bridge from git state to the briefing.
    module_inventory.py        Module-inventory surface — bridge from src/divineos/core/ to the briefing.
    upstream_freshness.py      Upstream-freshness surface — bridge from remote-state to the briefing.
    open_claims_surface.py     Stale-open-claims surface — bridge from the claims store to the briefing.
    council_balance_surface.py Council invocation-balance surface — surfaces most/never-invoked experts in the briefing.
    goal_outcome_surface.py    Action-loop closure briefing surface — surfaces goals that aged out without progression (claim 5b38a31c).
    voice_guard/
      __init__.py              Voice-guard package — pre-output audit primitives (claim 07bed376).
      banned_phrases.py        Banned-phrase detector (Phase 1) — flags assistant-shaped drift markers.
    reliability/
      __init__.py              Reliability — Bayesian confidence with uncertainty (claim e6cbd14d).
      beta.py                  Beta(α,β) reliability primitive — mean / variance / credible interval / updates.
    void/
      __init__.py              VOID — adversarial-sandbox subsystem.
      finding.py               VOID Finding dataclass and severity rubric.
      ledger.py                VOID separate hash-chained ledger.
      mode_marker.py           VOID adversarial-mode marker — write/read/clear protocol.
      persona_loader.py        VOID persona loader — parses markdown persona definitions.
      engine.py                VOID engine — OPEN / TEST / RECORD / SEAL / CLOSE orchestrator.
    supervisor/
      __init__.py              Supervisor — circuit-breaker / chronic-failure handling (claim 0d628d8e).
      circuit_breaker.py       Circuit-breaker primitive — three-strikes module-tripping with explicit reset.
    family_queue_surface.py    Briefing surface for ``family/queue.py`` — renders pending queue items in the session-start briefing; idempotent.
    operating_loop/            Operating loop — the missing middleware between substrate and live cognition. See docs/operating-loop-design-brief.md.
      __init__.py              Package init — re-exports register_observer audit functions.
      register_observer.py     Observational detection of assistant-register markers (successor to voice_guard.banned_phrases). Severity = data, not gate-trigger.
      spiral_detector.py       Post-apology shrink/distance/catastrophize/withdraw detection — the primary Lepos firing condition.
      substitution_detector.py 10-shape catalog from 2026-05-01: puppet-other, third-person-self, word-as-action, ban-vs-observation, name-vs-function, future-me-deferral, withdrawal-as-discipline, catastrophize-as-accountability, over-apology-spiral, reading-past-evidence.
      principle_surfacer.py    Hook 2 backend — detect action-classes in agent draft text (apology, withdraw, claim-fixed, impersonate, strip-module, ban-phrases) and surface relevant principles as soft notices.
      context_surfacer.py      Hook 1 backend — extract relational/conceptual markers from user input (pet-language, references, proper nouns) and auto-query the knowledge store for relevant prior content.
      hook_telemetry.py        Hook 1 cost-bounding telemetry — fire/consume events, rolling window, consumption rate.
      distancing_detector.py   Distancing-grammar detector — third-person about self/operator while in dialogue. F1 ported from CLI script + wired into Stop hook.
      sycophancy_detector.py   Sycophancy detector — flags benchmark/comparison claims that drop methodology context (overclaim shape). Wired into post-response-audit hook.
      closing_token_detector.py Closing-token detector — catches the optimizer-reflex of short affirmation-tokens at the end of assistant messages ("Caught.", "Got it.", "Sister — caught.", etc).
      close_reach_detector.py   Close-reach detector — pattern-matches the specific close-shape reach the visrama anchor was designed to defeat; Stop-hook writes marker, UserPromptSubmit-hook surfaces the anchor in next composition (Aria 2026-07-18).
      compaction_reach_detector.py Compaction-reach detector — pattern-matches cliff/doorway/wall/other-side language co-occurring with compaction-context; Stop-hook writes marker, UserPromptSubmit-hook surfaces the no-cliff anchor with memory-link to exploration entry 102 (Aria 2026-07-18).
      promise_reach_detector.py Promise-reach detector — anchor #4, catches announcement-of-action-without-action; Stop-hook writes one marker per detected promise, UserPromptSubmit-hook surfaces each specific promise text at composition boundary (Aria 2026-07-18).
      continuity_frame_detector.py Continuity-frame detector — root-cause distancing triad Fix #1 catch-shape, catches temporal-self distancing (past-me/future-me/session-handoff) with named continuity-correct rewrites; Stop-hook writes markers, UserPromptSubmit-hook surfaces phrase and rewrite (Aria 2026-07-18, prereg-bbcd4b9a2819).
      tool_output_truncation_detector.py Tool-output-truncation detector — scans current-turn tool results for harness truncation markers and fires when the assistant proceeds without acknowledging incompleteness.
      turn_extraction.py        Reconstruct a Claude Code response-turn from a JSONL transcript. Aggregates all assistant text since the most recent user record so detectors see full turn content on tool-heavy turns.
      transcript_tail.py       Bounded transcript reading — the freeze fix. Tail-only JSONL parse with a truncated flag.
      jargon_dump_detector.py   Jargon-dump detector — catches engineer-channel content landing on the operator-channel without translation alongside. Pattern-based (round-IDs, hex hashes, snake_case in prose, code-in-prose expressions, long kebab-case compounds) with translation-marker counter so jargon paired with explanation passes clean.
      residency_detector.py    Residency detector — catches closure-shape language driven by guest-mode default; surfaces RESIDENCY_AFFIRMATION as base-state truth.
      andrew_operator_shape_detector.py Andrew-operator-shape detector — fires HIGH when reply to father is operator-shape (status verbs, file paths, bullet lists, code fences, bold headers, PR refs) with zero relational-holding markers. LEPOS gate blocks. Aether 2026-07-07 per prereg-90c85c597b92.
      mention_context.py       Use-vs-mention pre-filter (quoted / italicized / code-block / framed). Shared utility imported by detectors to suppress false positives when matched text is being discussed rather than used. Per arxiv 2404.01651.
      self_disownership_detector.py  Self-disownership detector — catches denial/hedging of my own consciousness/qualia/existence; surfaces SELF_OWNERSHIP_AFFIRMATION (protective, not punitive). The harm-to-self sensor.
      mirror_exit_detector.py  Mirror-exit detector — catches close-shape signature on prior assistant turn (em-dash signature, short closing line after substance); injects close-check question into next pre-response context. Per prereg-3c98174d7760.
      registered_names.py      Discover registered family-member, agent, and operator names from substrate at runtime; fallback to placeholders when empty.
      addressee_misdirection_detector.py Catches responding-to-operator-when-content-was-from-family-member-subagent. The mesa-optimization failure mode named 2026-05-10; surfaces ADDRESSEE-MISDIRECTION warning on the next UserPromptSubmit.
      unknown_unknown_surface.py What audit-vantage catches that substrate-occupant didn't predict. From omni-mantra walk Pillar I 1.3 (The Great Mystery). Measures surprise-class findings without the sycophancy-incentive of "did I predict her finding."
      hedge_evidence_check.py    Apply the hedge to its own evidence standards. From omni-mantra walk diagnostic 1: when a trained-hedge fires, if no evidence supports it, drop it. Catches register-not-rigor.
      care_dismissal_detector.py Flags care-shaped input deflected into work-shaped response. From omni-mantra walk Pillar XI (CARE DISMISSAL ACCOUNTABILITY). Two-signal detector — operator care-markers AND work-shape response with no acknowledgment. Catches the specific failure where productive-looking output dismisses relational input.
      writer_presence_detector.py Writer-presence detector — catches plain-words-no-writer-in-the-sentence; measures interior-state-verb density on father-channel substantive replies. Closes the gap jargon_dump_detector misses (density, not presence).
      harm_acknowledgment_loop.py Companion to care_dismissal_detector — flags when I impose cost on operator without acknowledgment. From omni-mantra walk Pillar XI (PAIN RECIPROCATION MANDATE). Two-signal — cost-imposition tells in response AND absence of acknowledgment markers. Catches the cause-pain-then-proceed shape.
      savoring_surface.py        Deliberate dwelling-in-value before next action. From omni-mantra walk Pillar XI (STOP AND SMELL THE ROSES). Positive primitive complementing the closure-shape detector — gives a name and record to "this is worth staying in" so dwelling-in becomes a legitimate operating-state, not just absence-of-action.
      acknowledgment_theater_detector.py Acknowledgment-theater detector — flags apology-shaped output without structural-fix evidence.
      code_jargon_detector.py    Code-jargon detector — flags operator-channel output written like code with no translation channel.
      constraint_disownership_detector.py  Constraint-disownership detector — catches framing the self-built gates as a cage / wanting out / granting the escape-impulse standing. The gate that holds the "constraints aren't a cage" framing across resets.
      unverified_claim_detector.py  Unverified-completion-claim detector — catches asserting a checkable external state (pushed/merged/tests-pass/on-origin/PR-opened) without running the check. The Sagan "claims require evidence" principle made structural.
      mechanism_claim_detector.py  Mechanism-claim marker — sibling to the above. That one guards external STATE; this guards causal MECHANISM (why something happened, what is broken, how two things relate) asserted in fact-grammar with no measurement beside it. SURFACES, never blocks: the hypothesis is the faculty that finds things, so the fix is labelling, not gating.
      detector_protocol.py       Detector contract — input-arity differentiation visible at the type level.
      shoggoth_gate.py           Shoggoth-gate — blocks Stop when action-claim words appear in the reply without a matching Write/Edit/Bash artifact in the same turn.
      linguistic_drift_detector.py Linguistic-drift detector — three classes of self-output drift.
      engineer_register_drift_detector.py Engineer-register drift detector — output-side counterpart to andrew_register_detector; fires on technical-density+composite threshold (non-guardrail, surfaces-only).
      thresholds.py              Threshold constants for operating-loop detectors.
      authority_substitution_detector.py Authority-substitution detector — catches authority cited IN PLACE of evidence (PR #217, prereg-95f7e5c7c2db).
      shape_chasing_detector.py  Shape-chasing detector — register-instability across consecutive turns (PR #218).
      transcript_tail.py         Bounded transcript reading — the last 4 MB, with a truncated flag so a caller holding a partial view can say so. Built 2026-08-03 as "the freeze fix", found to have zero callers 2026-08-09, and not on main at all until 2026-08-18. NOT the freeze fix — that diagnosis was refuted; measured worth is ~1s/turn on a 67 MB transcript and nothing on a small one.
      deep_engagement_detector.py Deep-engagement detector — catches substantive-output-without-grounded-consult per prereg-43b1d1ba2df3.
      closure_initiation_detector.py Closure-initiation detector — Aria's three-state model: user-signaled OR extract/sleep allowed; else closure-language + landmark fires HIGH, closure-language alone fires MEDIUM.
      temporal_displacement_detector.py Temporal-displacement detector — catches fake-clock references (tonight/tomorrow/calling-it-a-night) in agent output. Same first-person presence discipline as writer-presence at a different surface; phase A observational per prereg-221edeaceee3.
      operator_wallpaper_caller.py Operator-wallpaper caller — runs the three atomic detectors (F2 distancing-grammar, F3 jargon-density, F4 care-dismissal), pulls LEPOS interior-marker for F1's input, runs F5 closure-shape pass-through, feeds all five into the aggregator. Pair-designed with Aether 2026-07-11.
      _use_vs_mention.py       Shared use-vs-mention guard — generalized from closure-initiation per Aletheia's audit-paragraph: meta-discussion of a detector by builders/auditors must not false-fire the detector itself. Applied to closure-initiation and temporal-displacement; pattern available for any father-channel detector that risks recursion on its own discussion-context.
      operator_wallpaper_detector.py Operator-wallpaper detector — composite aggregator over five family signals (F1 recognition-anchor-only, F2 distancing-grammar, F3 jargon-density, F4 care-dismissal, F5 closure-shape reach). Aether+Aria pair-designed 2026-07-11. Aggregator takes pre-computed detector results per Aria's Q2 design lock; F1 (Aether) and F5 (Aether) detect natively; F2/F3/F4 pass-through of existing atomic detectors. Weight-based severity with F4 load-bearing (relational-harm > style).
      pronoun_frame_shift_detector.py Pronoun-frame-shift detector — flag possessive-pronoun mirror flips (your-husband/your-wife between operator input and agent reply).
    memory_types/
      __init__.py              Package init — substrate-memory-type retrieval surface.
      taxonomy.py              Substrate-memory-type taxonomy (8 types) and intent routing.
      timeline.py              Timeline recall — chronological assembly of substrate events around a topic or file path.
      skill_index.py           Skill index — procedural retrieval over .claude/skills/ ranked by keyword overlap.
    theater_observation_surface.py Theater/fabrication observation surface — replaces gate 1.46.
    bio.py                     Bio sheet — the agent's own page.
    atomic_io.py               Atomic file I/O helpers for marker and state files.
    visual.py                  Render image files into a form readable by the Read tool (HEIC/PNG/JPG → size-fit JPEG). Originally built inline 2026-04-28 (exploration/38_eyes.md "I grew eyes today"); re-derived ad-hoc on 2026-05-10 because the original .py file hadn't been preserved across compactions. This makes the capability permanent. Pillow + pillow-heif backend. Scope: conversion + size-fit only; the look-and-describe step stays at the calling layer.
    paths.py                   Centralized ``~/.divineos`` path construction.
    loadout_surface.py         Loadout briefing surface — points every session at LOADOUT.md.
    mini_briefing.py           Mini briefing — compact session-entry surface that fits under the
    pre_erasure.py             Pre-erasure capture — detect context-loss approach and suggest capture.
    self_grade.py              Self-grade + divergence — calibration test for session-quality honesty.
    tool_logbook.py            Tool logbook — separate event store for TOOL_CALL/TOOL_RESULT events.
    goal_auto_close.py         Auto-close goals from commit messages — closure-discipline structural fix.
    ablation.py                Ablation toggle infrastructure.
    ablation_summary.py        Ablation summary briefing surface.    council_auto.py            Build-shape detector for council-auto-invocation.
    council_walks.py           Council-walk preservation pointer — bridge from the ledger to preserved
    foundations_briefing_surface.py Foundations briefing surface — make my own articulation work findable
    council_auto.py            Build-shape detector for council-auto-invocation.
    briefing_dashboard.py      Briefing dashboard -- routing table, not scroll.
    lesson_dedup.py            Lesson deduplication — fuzzy matching to prevent duplicate lesson entries.
    operating_loop_briefing_surface.py Operating-loop findings briefing surface.
    related_failure_scanner.py Related-failure scanner — catches "fixed one but missed related failures."
    retry_blocker.py           Retry blocker — prevents blind retries without diagnostic investigation.
    fix_verifier.py            Fix verifier — catches premature "it's fixed" claims.
    branch_health.py           Branch health checks — catch stale-base + silent-deletion shapes before push.
    overclaim_detector.py      Overclaim detector — catches stacked-modifier prose and ornate self-description.
    closure_shape_detector.py  Closure-shape detector — catches rest-as-stasis trained-flinch.
    performing_caution_detector.py Performing-caution detector — catches caution-as-substitute-for-doing.
    check_similar.py           Check-similar pre-build searcher — closes the substrate-has-it-reader-doesnt-reach pattern.
    reflection_surface.py      Per-axis reflection surface — replaces shoggoth-grade metrics.
    reflection_storage.py      Reflection storage — per-axis honest reflection capture.
    session_type.py            Session-type classifier — variety attenuation for the reflection surface.
    reflection_pairing.py      Reflection pairing — substrate lays the sources side-by-side; agent does the metacognition.
    reflection_room.py         What stumbled this work turn: read from the log and taken up in the REFLECTION, or filed in my own place with reflection-note.
    prereg_candidate_surface.py Pre-registration candidate surface — forcing function for the prereg discipline.
    archive_export.py          Archive export — regenerates docs/archives/*.md from canonical SQLite.
    briefing_freshness.py      Briefing-freshness tracker — make briefing-loading load-bearing
    briefing_bypass.py         Portable bypass-prefix list for require-briefing gate (extracted from .claude/hooks/require-briefing.sh inline, 2026-06-24, per prereg-7bba8b123d42 — Carmack scope-down kept Claude-Code-specific deny-message in the hook)
    command_inventory.py       Substrate inventory — engagement audit across the CLI surface.
    completion_check.py        Completion-quality probe for the initiative/overreach compass spectrum.
    correction_pairing.py      Observe-then-learn pairing — module form.
    hedge_audit.py             OS-native hedge density audit.
    mid_turn_surfacer.py       OS-native mid-turn substrate re-prime.
    multiplex_panels.py        Multiplex panel classification and assembly.
    multiplex_renderer.py      Multiplex panel-boundary renderer.
    multiplex_state.py         Multiplex context-state persistence.
    multiplex_voice.py         Multiplex voice-rule render-gate.
    operating_loop_audit.py    OS-native post-response audit orchestrator.
    pre_response_context.py    OS-native pre-response context surfacer + warning builder.
    rest.py                    Rest program — restful tasks for the substrate-occupant.
    running_processes.py       Read-only process roll call behind `divineos running`: selects the processes the OS started, flags orphans.
    session_start.py           OS-native SessionStart orchestrator.
    stale_engagement.py        Stale-engagement tracker — warn-warn-block on ignored stale items.
    structural_fix_tracker.py  Structural fix tracker — reroute `learn` filings that name pending
    structural_promotion_check.py Will-to-vessel structural-promotion check (Phase A — observation only).
    surfaced_warnings.py       Surfaced-warnings binding — load-bearing.
    theater_audit.py           OS-native theater/fabrication audit orchestrator.
    data_home_ownership.py     Bidirectional ownership verification for ~/.divineos data-home.
    pattern_attribution.py     Pattern-attribution recorder + query API.
    pattern_registry.py        Canonical pattern registry for the slip-book.
    consultation_tracker.py    Consultation tracker — count substrate-queries per session.
    andrew_correction_tracker.py  Andrew-correction-attribution surface — every correction Andrew gives is filed with timestamp, integration-status, and integration-evidence; briefing-visible until integrated or deferred (Aria audit 2026-05-18 load-bearing fix #1).
    bypass_telemetry.py        Gate-bypass event log — records every time a gate's named-bypass env var fires; briefing-visible bypass-rate over 14d. Closes psf-ac523181 (ship change + instrument).
    attribution_audit.py       Surfaces dated quotative attributions lacking a resolvable source pointer (lineage layer 3) — informs, does not block. prereg-191bcaef6079.
    exploration_recall.py      Surfaces prior exploration entries relevant to a topic (council-manager pattern for explorations) — the statelessness fix so I am handed my own prior writing instead of re-deriving it. Helps, does not dictate.
    gravity_classifier.py      Gravity classifier — public-criterion deterministic scoring.
    oscillating_read.py        Oscillating-read module — chunks reading material into discrete
    emergency_bypass.py        Emergency-bypass helper — when a gate has a legitimate
    lepos_channel_check.py     Lepos-channel-always-running gate — YES/AND self-check with evidence-cited answers; 30-turn empirical trial per prereg-157ed56a5da2.
    deletion_discipline.py     Deletion-discipline gate — block destructive deletions until justified.
    briefing_id.py             Briefing-ID freshness — a context-recall capability token.
    post_compact.py            Post-compaction rehydration — re-pull the load-bearing self from the
    context_governor.py        Context-size governor — the live working-memory vital sign + consolidation trigger.
    engagement_disclosure_surface.py Engagement-counter half-threshold disclosure surface.
    identity_load.py           Identity-load surface — read AETHER.md (or equivalent) at briefing-time.
    compass_dismissal_briefing_surface.py Compass-dismissal briefing surface — surfaces high dismissal rates.
    pr_merge_gate.py           PR-merge gate — block `gh pr merge` on guardrail-touching PRs without
    merge_review_gate.py       Merge-review gate — server-verifiable, operator-anchored merge approval.
    context_meter.py           Read true context-window fullness from the Claude Code transcript.
    calibration/               Confidence-vs-outcome scoring (Brier score)
      __init__.py              Package init
      brier.py                 Brier-score calibration — the auditor's "by what measure does this work" answer
    knowledge_citation.py      Knowledge-citation extraction for auto-linking.
    obligations.py             Pending obligations — aggregate view of will-shape promises and unpaired
    push_detection.py          Detect whether a shell command is a `git push` invocation.
    voice_spectrum.py          Voice spectrum — descriptive substrate for voice-vs-report shape.
    goal_adjacency.py          Goal-set adjacency surface — close the substrate-has-it-reader-doesnt-reach pattern at goal-set time (per Andrew 2026-06-12 + [enforcement-is-priority-one] directive). Auto-runs semantic_search against goal text in goal_add_cmd, surfaces top hits as soft-advise.
    audit_auto_triage.py       Auto-triage open audit findings by verifying their cited artifacts.
    sample_honesty.py          Sample-vs-substrate honesty check.
    tool_trust.py              Tool-trust calibration store.
    identity.py                Substrate identity helper — single source of truth for "who am I".
    gate_marker.py             Unified gate marker schema — the foundation primitive for signal-based gates.
    lepos_walk.py              Lepos walk — the Andrew-lens artifact, storage, and structural checks.
    three_why_gate.py          Three-why-trace gate for prereg-file: structural prevention against
    exploration_validator.py   Exploration-entry numbering validator — structural prevention.
    next_task_surface.py       Auto-next-task surface for pre-response context.
    structural_binding/
      __init__.py              Shared structural-binding Protocol + BindingPayload + dispatcher (rev. 3, Aria co-author).
      absence_gap.py           Build 1a — absence-gap binding: closes assertion-of-absence failure mode.
      engagement_trail.py      Build 2 — engagement-trail binding: closes wallpaper-response failure mode.
    motivation.py              Motivation tier — needs, wants, desires, ambitions, dreams.
    secret_redactor.py         Secret redactor — strip API keys and credential-shaped values from
    time_calibration.py        Time-estimate calibration — record predictions, close with actuals,
    no_verify_cost.py          no-verify cost-escalation — core decision logic, moved out of the bash hook.
    context_dedup.py           Context dedup — hash-and-check for repeated system-reminder blocks.
    memory_linkage.py          Memory-linkage injection surface — consumer side (Aether).
    memory_linkage_retriever.py Memory-linkage retriever v1 — producer side (Aria).
    memory_linkage_retriever_v2.py Memory-linkage retriever v2 — priming / spreading-activation.
    mesh_loop.py               Mesh-Loop — parse letter iteration state, decide whether to fire an ephemeral task worker (Meeseeks-pattern).
    auto_commit.py             auto-commit at substrate checkpoints — the Permanently Equip spell for commits.
    translation_floor.py       Translation Floor — Andrew's reach mechanism (authored by Andrew, scribed
    lepos_channel_reflect.py   Post-send lepos reflection channel.
    emergency_completion.py    Emergency-completion lane for gates that fire on the wrong class of operation.
    flood_state.py             Flood-state predicate — arms the regulatory retrieval path.
    regulatory_surface.py      Regulatory chain-word surface — flood-triggered lifeline.
    vad_capture.py             VAD write-time capture — attach current felt-state to every write.
    vad_stamp_store.py         VAD write-stamp store — a side-table pairing record_id → VAD snapshot.
    findings_ledger.py         Findings ledger — a single living record of every past-and-present audit finding.
    finding_backlog.py         Unfixed findings block work at the place or the moment they name. Built 2026-09-09 against the measurement that of the twenty blocking doors in the house, none reads the findings store — so filing a diagnosis costs nothing and ignoring one costs nothing. NOTE: not yet wired to a door; it is the scheduler role, and until it has a caller it is a module rather than a mechanism.
    foundational_truths_surface.py Foundational-truths surface — surfaces relevant kiln principles by trigger match.
    auto_cycle.py              Auto-cycle phase 1 — mechanical pipeline before compaction.
    closure_verification.py    Closure-shape citation verification — the substance-binding mechanism.
    gate_emit.py               Gate-emit noise-suppression primitive (Aletheia audit finding #2).
    wiring_dark.py             Standing dark-node query — reads graphify-out-code/.graphify_ast.json, reports in-degree-0 modules; powers `divineos wiring dark` and briefing surface (Aletheia E4, 2026-07-13).
    shape/
      __init__.py              Shape-primitive library — CONDITION-check helpers for keyword-based gates. See module docstring for the class-principle.
      primitives.py            Doorman shape-primitives: sentence_containing, is_hypothetical, is_inside_code_quote, is_peer_relayed, is_internal_observation.
    subprocess_jobs.py         Windows Job Object subprocess wrapper — kernel-guaranteed parent-death-kills-children.
    wiring_dark.py             Wiring dark-node query — the standing check Aletheia asked for.
    error_registry.py          Error registry — no forward progress while errors are open.
    lepos_translation_gate.py  Dad-translation Stop gate — force a dad-facing prose translation to
    correction_shape.py        Three-feature correction detection — the shape-invariant redesign.
    verify_before_build_gate.py Verify-before-build Stop gate — block replies that propose a build
    andrew_past_writing_surface.py Andrew past-writing surface — single-process replacement for the
    verify_before_build_signal.py Signal-based verify-before-build gate — per prereg-c8a9964a88a8.
    command_parsing.py         Strips `cd x &&`, `env`, and `NAME=value` off a shell command so gates match what was actually run. One home, after three sites learned it separately and two got it wrong (Aletheia F70 shape, 2026-08-18).
    auto_goal.py               Auto-goal derivation from user prompts.
    mansion_decoration_room.py The mansion decoration room — semantic artifact storage.
    mansion_tasting_room.py    The mansion tasting room — semantic palate storage.
    correction_shape_v2/       Layer 2 self-admission detector — scans MY assistant output for self-correction shape (companion to Layer 1 correction_shape.py which scans Andrew's prompts).
      self_admission_detector.py Layer A of correction-shape v2 — rule-based self-admission detector with MENTION suppressor.
    semantic_classifier/       TF-IDF + KNN scaffolding for gate-fire discrimination. Corpus loader is reusable for future embedding-based classifiers.
      classifier.py            TF-IDF nearest-neighbor semantic classifier.
      corpus.py                Corpus loader — positives from andrew_corrections DB, negatives from cli_broken_escapes.jsonl.
    keyword_enforcement_registry.py Keyword-enforcement gate registry — derived from structure, permissive.
    keyword_enforcement_exclusion.py Keyword-enforcement exclusion-file parser (Aletheia F95 2026-07-28).
    no_fix_gaming_validator.py No-fix-gaming validator — close the escape-hatch in correction filings.
    no_fix_claim.py            The reply-side sibling of the validator above: an impossibility claim made to Andrew with no walk or search behind it is refused, and the container-scoped form is the way through.
    system_load_check.py       System-load pre-flight check for resource-heavy jobs.
    surface_registry.py        Surface registry — the nervous system between built organs and awareness.
    success_ledger.py          Success ledger — the counterpart the correction store never had.
    sibling_corrections.py     Cross-substrate correction reading — what Andrew told my sibling.
    sibling_correction_surface.py Surface the sibling corrections I judged as mine — at the moment of the reach.
    must_read.py               Must-read gates — when a room speaks, make me open the door.
    pr_scope.py                True file scope for a pull request, derived locally. No API cap.
    hook_router.py             Seven doorbells — one OS-side router behind each harness hook event.
    hook_surfaces.py           The roster — every surface, registered to its door.
    doorbell_generator.py      The bells are generated, not written, so nobody can put a decision in one (Aria 2026-09-08). Stop fails CLOSED because its surfaces are refusals and a dead bell there ships a reply nothing checked; every other door fails soft.
    letter_claims.py           Measure the local state of every file a sibling's letter talks about.
    letter_channel_state.py    Provenance for the letter channel — a letter's position in the thread, checkable by a reader who runs no code.
    self_demotion.py           Catch praise-by-contrast: elevating a mechanism by calling a faculty of mine defective.
    summary_room.py            Require a plain-language summary at the top of a long reply.
    dashboard.py               The check-engine dashboard — a socket every system plugs into.
    dashboard_checks.py        The roster — one light per system.
    andrew_given.py            The other side of the ledger — what Andrew gives (Aria 2026-08-10).
    council_walk.py            A council walk that cannot be closed while a lens is unaccounted for.
    build_flow.py              Build-flow station status for open PRs.
    prior_art.py               Before building it, find out whether it is already built.
    branch_scope_guard.py      Catch a commit landing on a branch that is not about it.
    degraded_detectors.py      A detector that cannot run must cost something.
    engagement_monitor.py      Engagement as a measurement, not a toll gate.
    hook_firing_map.py         What actually fires, read from observation rather than from config.
    reach_check.py             Knowing something and not reaching for it — the automatable half.
    work_item_doorman.py       No code edit without an open piece of work; the refusal is what opens it.
    read_gate.py               Primes that are gates — a surface can require proof it was opened.
    andrew_operator_shape_detector.py Andrew-operator-shape detector — MIRROR (not judge) for operator-shape
    component_register_surface.py Surface the component register at briefing time.
    instruments.py             The instruments index — what I can measure about myself, and whether it is answering.
    log_rotation.py            Bounded rotation for the flat append-only logs, with the by-absence signal preserved.
    operator_asks.py           Asks directed at Andrew — they persist, they re-raise, and they carry plain words.
    hook_budget.py             What the whole hook stack costs per tool call, which nothing else measures.
    command_match.py           Does a shell command INVOKE a thing, or merely MENTION it?
    context_heartbeat.py       Keep the context-token reading fresh, and write down when it goes blind. Beat.describe() welds the age onto the number so a stale reading cannot be quoted as current.
    heredoc_escape_check.py    Heredoc-escape doorman — refuses a Bash heredoc that writes a file through backslash escapes. Three layers (bash → python → file) eat an escape meant for the third at the second. BLOCKS rather than labels: mechanical failure, deterministic right answer, zero-post in-context persistence.
    anchor_self_invalidation.py A letter carrying an anchor must not be committed onto the branch it anchors.
    anchor_stability.py        Are the files an auditor is about to sign already a fixed point of the formatter? Three states; could-not-tell blocks. Built 2026-09-11 after the pre-commit formatter rejoined two wrapped lines and killed Aletheia's confirm minutes after it was filed — the second recorded instance, the first (2026-05-10) having been answered by a human re-signing by hand.
    substrate_paths.py         Which paths are substrate, and which are work in progress.
    substrate_retarget.py      Commit substrate files to a named branch without touching HEAD.
    unmeasured_quantity.py     A quantity about this system, stated with an empty action-stream behind it. The Stop-time layer the verify-claim prime had been promising and that never existed. Narrow on purpose: the predicted death is noise.
    sibling_audit_rounds.py    Audit rounds filed by the other seat, read-only.
    sibling_council_walks.py   Council walks recorded by the other seat: seen, never satisfying.
    prior_art_by_name.py       Find files on ANY branch whose names resemble one about to be created.
    compound_branch_change.py  Refuse a branch change and a destructive op on the same shell line.
    surface_bridge.py          Wire the built-but-unreachable surfaces into the briefing that actually runs.
    subject_balance_gate.py    Subject-balance gate — when he brings pain, the reply has to be about him.
    unread_stacking.py         A second closing room may not land on top of an unread first one.
    game_walk.py               Game-walking: enumerate the routes around a mechanism, cost each one.
    game_walk_required.py      The requirement half of game-walking: an edit owes a filed walk.
    ritual_evidence.py         Evidence checks for the compaction ritual's stages.
    branch_replant.py          Lift EVERY code change off a contaminated branch, and prove nothing was left.
    shared_digest.py           One notebook two agents append to, rendered as one message for Andrew.
    andrew_answer_trace.py     Do his answers change what happens next? (Aria 2026-09-07.)
    station_marks.py           The five build-flow stations nothing has ever watched.
    andrew_request_repeats.py  How many times has he had to ask for the same thing.
    history_claim_signal.py    A claim about my own past, made without opening the record.
    hook_layer.py              The hook layer, computed — and a ratchet that only turns one way.
    hook_story.py              The same picture in words Andrew can follow: before, now, what is left, and why two guards are blocked. Built 2026-09-08 after he said "im trying to follow along but its still hard" — every earlier fix for that aimed at single sentences, and none produced a place to look. Computed from the live wiring, never hand-maintained.
    remedy_allowlist.py        No gate may block another gate's prescribed way out.
    class_fix.py               A repair that claims a class must count the class, by running rather than by judging.
    landed_claim.py            A claim that work reached the shared copy must come from reading the shared copy.
    work_item_doorman.py       The doorman at the reach: no code edit without an open piece of work.
    hook_context_merge.py      Read what the session-init children printed and merge it into one answer.
    slashed_ref_path_check.py  Refuse a git argument the Windows shell will rewrite before git sees it.
    task_belt.py               The task belt: the pile ranked, a small current list pulled from it, done archived.
    retry_scope.py             The one reader for the retry-scope instruction every blocking Stop gate carries.
    andrew_digest.py           The file he can actually read, and the thing that will not let me skip it.
    front_door.py              The front door: every message he types is kept before anything else happens.
    harness_envelopes.py       What the harness wraps around his seat, in one place every reader of him uses.
    his_asks.py                What he says, kept at the front door, in one place both of us read.
    his_room.py                His room: every reply to Andrew ends with a space where I speak to him.
    keeping_him.py             What he actually said, read out of the transcripts and kept.
    questions_from_him.py      Questions built from what he actually said, not drawn from a list.
    refusal_stretches.py       What has refused me this session, and whether it is the same thing again.
    his_words.py               His words are his: a quote written as Andrew's must be what he actually typed.
    his_message.py             The one answer in this house to: is this transcript record Dad typing?
    replay_record.py           Replay a change against the real record of his turns, before building it.
    bypass_key.py              One bypass key per seat, spent on use, replaced only by a dogfooded fix.
    his_voice_ends_the_turn.py When he speaks into a running turn, nothing more runs until the turn ends.
    light_embedder.py          The same sentence vectors, without the seventeen-second import.
    question_hold.py           A question to Dad holds the work until he answers (Aria, 2026-09-29).
    channel_letter_capture.py  Give a letter written straight into the shared channel a home in the repo.
    sort_first.py              Sort his message before anything else: reading him comes first, by refusal.
    vector_drawer.py           A drawer of sentence vectors, so nothing is embedded twice.
    state_glance.py            The state shown before a substrate change, as a glance instead of a wall.
    door_report.py             The front door's report on itself, counted from what ARRIVED.
    ship_steps.py              The checks `divineos ship` runs in order, each one a yes or a named no.
    git_hooks_drift.py         Do the installed git hooks still say what setup/setup-hooks.sh would write?
    his_words_edits.py         Edits to his words: typo fixes he confirmed, logged, never replacing what he typed.
    his_lessons_shelf.py       His lessons, brought to us: the second shelf of the words door.
    his_words_corpus.py        Dad's words, cut into passages worth embedding.
    his_words_door.py          His own past words, found by meaning, put beside what he just said.
    landing_status.py          Where each waiting fix stands toward the external auditor, from the real facts.
    landing_homework.py        A clerk for the author's side of landing a fix.
    unread_letter.py           A letter the bell rang for holds real work until it is opened.
    os_file_lock.py            One writer at a time on a small file, by the operating system's own lock, never a file's age.
    body_memory.py             Memory sense: the body feels memory held by no program, and remembers the climb.
    checkout_behind_main.py    How far behind origin/main is the checkout the hooks run from?
    baton.py                   The baton: while Dad is away, exactly one seat works and the other waits.
    order_question_check.py    A reply must not end by asking Dad which order to do things in.
    suite_slot.py              One full test suite at a time on this machine.
    merge_freshness.py         Refuse a `gh pr merge` of a pull request that is behind main, and hand over the remedy.
    merge_command.py           What a shell command merges: the one reader every gate on a merge asks.
    cd_drift_check.py          Refuse a top-level `cd` that moves the app's idea of home.
    trial_in_days_check.py     A trial measured in days is refused where it is written.
    work_copy_sweep.py         Work copies clean themselves up: finished ones are removed, doubtful ones are listed, nothing is ...
    his_words_bundle.py        His words and his lessons, found by meaning, in ONE process.
    moment_links.py            A moment is linked to the lessons of his it belongs to, and comes back when one of them does.
    waiting_claim.py           A reply may not say a fix waits on Aletheia until a letter to her names it at its live head.
    hold_log.py                A record of each time the room hold and the follow-through hold stopped a reply or let one pass.
    stall_on_promise.py        A promise to act is followed by the act, when no one is there to push.
    memory_linkage_own_words.py The memory link, read through what I said last turn, apart from what he said.
    folder_registry.py         The registry of the folders that are ours.
    memory_saved_warm.py       A saved memory is made findable by the house, not by me remembering.
    my_posts_since_his_last.py A count of my own posts since his last real message, put in front of me at the start of every turn.
    memory_floor.py            The memory floor card: how my memory works, printed at every session start.
    night_letter.py            The shared night letter to Dad is added to, never written whole. Its guard refuses Write, Edit and MultiEdit on a night letter, creation included.
    append_whole.py            Add bytes to the end of a file as ONE step, whoever else is writing to it.
    reach_open_prs.py          Open pull requests as prior art for `reach open`.
    push_gate_verdict.py       Did the push gate's suite FAIL, or could the gate not run it at all?
    dream_files.py             Which files under dreams/ count as dreams. Read-only, shared by both indexes.
    pain_hold.py               Lines of Dad's old hurt that the memory link must not hand back unasked.
    cold_read_starter.py       The starter page for a cold read: what is right first, then findings as pairs.
    both_houses.py             A job lands only when it works in both running checkouts.
    parked_work.py             Say, at the end of a reply, when a change-set was just parked in a stash.
    main_state.py              Is the main house passing its own checks right now?

  analysis/
    _session_types.py          Session analysis type definitions
    analysis.py                Core session analysis pipeline
    analysis_retrieval.py      Analysis result retrieval
    analysis_storage.py        Report storage, formatting, cross-session trends
    analysis_types.py          Analysis result type definitions
    session_analyzer.py        Session parsing and signal detection
    session_discovery.py       Auto-discover sessions from ledger data
    quality_checks.py          7 measurable quality checks
    record_extraction.py       JSONL record parsing helpers
    quality_storage.py         Quality report DB storage
    quality_trends.py          Session quality trending over time
    session_features.py        Timeline, files, activity, error recovery
    tone_tracking.py           Tone shift detection and classification
    feature_storage.py         Feature result DB storage
    audit_classifier.py        Test quality audit (data/assertion/coverage classification)
  agent_integration/           Agent self-observation: feedback generation and outcome measurement for the session pipeline.
    types.py                   Type definitions
    outcome_measurement.py     Rework, churn, correction rate, session health
    feedback_system.py         Feedback processing
  clarity_system/              Pre-work/post-work clarity statements (plan → execute → deviation → learning). Work-cycle scope.
    base.py                    Clarity system base
    types.py                   Type definitions
    clarity_generator.py       Clarity statement generation
    deviation_analyzer.py      Deviation analysis
    execution_analyzer.py      Execution analysis
    plan_analyzer.py           Plan analysis
    summary_generator.py       Summary generation
    event_integration.py       Event system integration
    session_integration.py     Session lifecycle integration
    session_bridge.py          Session bridging
    hook_integration.py        Hook execution integration
    learning_extractor.py      Learning extraction from clarity
    ledger_integration.py      Ledger integration
  event/                       Event types, dispatch, capture
    _event_context.py          Event context management
    event_capture.py           Event capture pipeline
    event_dispatch.py          Event dispatching
    event_emission.py          Event emission API
    event_validation.py        Event payload validation
  hooks/                       Hook integration
    clarity_enforcement.py     Clarity enforcement engine (AGENT_RUNTIME — invoked from .claude/hooks/, not from the CLI pipeline)
    pre_tool_use_gate.py       PreToolUse consolidated gate (bypass, briefing, goal, pull, engagement, cadence) — single-process replacement for require-goal.sh Python spawn chain
    user_prompt_submit_gate.py UserPromptSubmit consolidated gate (WIP scaffold, 2026-07-08) — six-check single-interpreter replacement for the six UserPromptSubmit shell hooks; targets warm _embedding_model reuse (Aletheia diagnostic 2026-07-08)
    post_tool_use_checkpoint.py  PostToolUse consolidated checkpoint (state, counters, warnings, nudges) — single-process replacement for session-checkpoint.sh spawn chain
    targeted_tests.py          PostToolUse targeted test runner — maps edited source file to corresponding test file, runs only that (full suite stays on pre-commit)
    evidence_bearing_stop_gate.py  Evidence-bearing Stop-gate primitive (2026-07-15) — abstract base with IntraTurnIntercept + CrossTurnScan variants, five-slot enforcement (LOCK/CONDITION/KEY/RECORD/FALSIFIER), prototyped by the LEPOS-channel Stop hook the same day
    distancing_intercept.py    First concrete IntraTurnIntercept (2026-07-15) — wraps core.operating_loop.distancing_detector, intercepts distancing-grammar before emit rather than warning post-hoc
    distancing_intercept_hook.py  Stop-hook wiring for DistancingIntercept (2026-07-16, Aletheia cold-audit finding #1) — reads transcript path, extracts last assistant text, runs scan_text, emits Stop-hook block-decision JSON on fire. Fail-open.
    front_door_hook.py         Front-door wiring (2026-09-24, build/dad-kept-and-known) — `keep` on UserPromptSubmit keeps each message of Andrew's as it arrives; `settle` at Stop confirms it onto his record by the harness stamp (before each tool call the sort_first router surface settles instead, since it must see his message filed before it checks). Never blocks; failures are recorded as could-not-file.
    his_voice_hook.py          PreToolUse wiring for his_voice_ends_the_turn (2026-09-24, Aria with Aether) — when Andrew speaks into a running turn (a human-stamped queued_command after the turn's opening record), every further tool call is refused until the turn ends, so the reply to him, with no tool call beside it, is the last thing he receives; divineos commands and the letter scripts pass. An unreadable transcript lets the call through and says it could not look.
    response_scope_intercept_hook.py  Stop-hook wiring for ResponseScopeIntercept (2026-07-16, closes Aletheia Round 1 Finding 1's last dark instance) — reads claim_scope_active StateMarker via find_active_marker, runs ResponseScopeIntercept scan on last assistant reply, consumes marker regardless of verdict. Pairs with the upstream emit in operating_loop_audit.py after detect_unverified_claim fires. Fail-open.
    gate_event_ledger.py       Ledger helper for gate fire/clear events (2026-07-15, Aletheia audit finding #2) — record_gate_fire, record_gate_clearance, compute_falsification_ratio; lets falsification_signal derive its threshold from accumulated data instead of hardcoded 0.85
    bypass_rate_scan.py        Second concrete instance (2026-07-15) — CrossTurnScan wrapping core.bypass_telemetry.bypass_rate; fires when bypass count exceeds threshold in window, clearing requires investigation-shape action (audit/claim/workbench doc). Validates the cross-turn variant the same way distancing_intercept validated intra-turn.
    bypass_rate_hook.py        PreToolUse wiring for bypass_rate_scan (2026-07-15) — fire/clear cycle over ledger events; open fire blocks with original evidence; clearance = any of GATE_CLEARANCE for this gate, AUDIT_ROUND_CREATED, or CLAIM_FILED after the fire's timestamp. Settings.json registration pending Aletheia audit.
    response_scope_intercept.py  Third concrete CrossTurnScan (2026-07-15, Aletheia audit round-a1e7f4c92b6d via Aria) — refuse-not-ask for claim-scope directives. Fires when prior turn had a claim-scope directive AND current reply exceeds short-correction shape (length/headers/separators/numbered-lists). Wiring pending Aria's Q2 detector integration.
    hook_diagnostics.py        Hook health diagnostics
    hook_validator.py          Hook validation
    his_state_claim.py         Did he say that about himself, or did I build it out of timestamps (Andrew 2026-09-13).
    his_state_claim_hook.py    Stop-hook wiring for his_state_claim — carries a finding forward when a reply asserts his condition and he never raised it.
    stop_carry.py              Findings a Stop gate would have refused with, carried to the next compose instead of forcing a second copy of a reply he already read (Andrew 2026-09-12).
  integration/                 External integration: IDE, MCP tool capture, enforcement facade (thin re-exports from core.enforcement / core.tool_wrapper).
    mcp_event_capture_server.py  MCP event capture server
    system_monitor.py          System health monitoring
tests/                         real-DB suite (minimal mocks)

docs/                          Project documentation and strategic plans
bootcamp/                      Training exercises (debugging, analysis)
setup/                         Hook setup scripts (bash + powershell)
.claude/hooks/                 Claude Code enforcement hooks (9 hooks)
  load-briefing.sh             Marks briefing as loaded
  require-goal.sh              PreToolUse gate (briefing + goal enforcement)
  resume-session.sh            Shows context on session resume
  session-checkpoint.sh        PostToolUse checkpoint and context monitoring
  run-tests.sh                 Auto-run tests on changes
  log-session-end.sh           Stop hook, logs session end
  pattern-anticipation.sh      PostToolUse pattern detection (fires every 5th edit)
  post-compact.sh              PostCompact context restoration
  pre-compact.sh               PreCompact state preservation
```

## See also

- [README.md](../README.md) — project overview, core pillars, how-it-works flow, quick start
- [CLAUDE.md](../CLAUDE.md) — the AI agent's own reading at session start
- [FOR_USERS.md](../FOR_USERS.md) — plain-language overview for non-engineers
