# A letter can be read while the briefing is stale (draft, 2026-12-26, Aether)

**What broke.** `unread_letter` holds every tool until a rung letter is opened with Read.
`require_briefing` refused that Read when the briefing had gone stale. Each waited on the other,
and a window could sit frozen all night (Aria's diagnosis; I hit it myself tonight).

**The change (Aria's idea).** While stale, `require_briefing` lets one thing through: a Read of a
`.md` lying directly in the shared letters folder. The path is resolved first, so `..` cannot
carry another file in. Every other tool and every other read is refused as before.

**What it costs.** A letter can be read before the briefing is reloaded. Reading a letter changes
nothing in the house.

**Falsifier.** Any tool call other than that Read getting through while stale.
