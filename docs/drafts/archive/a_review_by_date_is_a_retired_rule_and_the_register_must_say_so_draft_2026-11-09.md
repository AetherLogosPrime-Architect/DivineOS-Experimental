# A review by date is a retired rule, and the register must say so (draft, 2026-11-09, Aether)

Status: DRAFT. Walk closed (walk-7b312a56a86c, eight lenses, written in the chat first). Sits on main, after #865. It was stacked on Aria's branch aria/review-by-use-not-date-in-the-teaching-pages, which fixed the pages first; that branch has landed (as #865), so this request's base is main and it merges alone (corrected 2026-12-09 from Aria's cold read, which found the stale "stacked" claim).

Checked for this request: the three patterns match zero lines in the surfaces the checker scans, run with a control that finds the checker's own header, so the register does not fail the day it merges. Owed and not claimed: a test that runs the checker's scan over a file holding the old wording and checks it is reported, and that `RETIRED-RULE-OK` silences it; the checker has its own tests and I have not checked they cover this.

## What Dad said

> *"at no point should time duration be used as a falsifier.. it should all be based on N-events or something similar."* (2026-08-12), and on 2026-11-09 that time keeps appearing as a metric and asked whether the council was why.

Aria checked the lens cards and found none prescribes a test by date. The habit was in the pages that teach pre-registration: CLAUDE.md, the prereg skill, the briefing-fresh skill.

## The idea

One register entry so the checker catches that wording if it returns: `--review-days`, "review clock", "Reviews whose date has passed". Its text also gives the successor (review by use) and says what it cannot see.

## What reading changed (Holmes, in the walk)

My first list had five phrases. Reading the source showed the machinery still carries legacy dated rows and `prereg overdue` still reports them as overdue by days, so "review date has passed" and "ledger-scheduled review date" in source comments are accurate for that data. Registering them would flag true statements, so I left them out and the entry says so. Related earlier work, found by search: docs/drafts/a_trial_measured_in_days_is_refused_where_it_is_written_draft_2026-10-21.md refuses a trial measured in days where it is written; this entry covers the instruction pages, not new filings.

## Amended 2026-12-10, after Aria's cold read

Aria ran the entry's three patterns against variants and found two real forms of the habit that slipped through: `review-clock` with a hyphen, and the plural `review clocks`. The second pattern is now `(?i)\breview[- ]clocks?\b` (the register's own line, so the checker reads it). A fourth test pins both forms with controls (the singular still hits; `reviewclockwise` and "a review of the clocks in the hall" do not). She also named a third variant, lowercase `reviews whose date has passed`, and I kept it out on purpose for the reason this page already gives: it is true of the legacy dated rows, which the machinery still reports. The checker still exits 0 on this tree after the change, so the wider pattern adds no false site today.

## Falsifier

If after this the checker finds any of the three phrases on a scanned surface without the deliberate-mention marker, or the entry flags a true statement about legacy rows, the build is wrong and reopens.
