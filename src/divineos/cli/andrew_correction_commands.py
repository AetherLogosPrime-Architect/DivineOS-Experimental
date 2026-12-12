"""CLI: divineos andrew-correction list / integrate / defer.

Aria 2026-05-18 audit, load-bearing fix #1. The Andrew-correction-
attribution surface lets corrections from Andrew be filed, tracked, and
discharged the same way Aletheia findings are — with the same routing
weight, the same gates, the same closure obligations.
"""

from __future__ import annotations

import click

from divineos.core.andrew_correction_tracker import (
    auto_integrate_from_commit,
    confirm_hold,
    confirm_hold_plain,
    confirm_phrase,
    defer,
    explain_propose_refusal,
    integrate,
    integration_rate,
    list_held,
    list_open,
    list_proposed_holds,
    propose_hold,
    unhold,
)


def register(cli: click.Group) -> None:
    @cli.group("andrew-correction", invoke_without_command=True)
    @click.pass_context
    def andrew_group(ctx: click.Context) -> None:
        """Andrew-correction attribution surface (Aria 2026-05-18 audit fix #1)."""
        if ctx.invoked_subcommand is None:
            click.echo(ctx.get_help())

    @andrew_group.command("list")
    def list_cmd() -> None:
        """Show all OPEN Andrew-corrections + integration-rate."""
        stats = integration_rate()
        click.echo()
        click.secho(
            f"Total filed: {stats['total']}  Integrated: {stats['integrated']}  "
            f"Open: {stats['open']}  Deferred: {stats['deferred']}  Held: {stats['held']}",
            bold=True,
        )
        click.secho(
            f"Integration rate: {stats['rate']:.2%}",
            fg=("green" if stats["rate"] >= 0.5 else "yellow" if stats["rate"] >= 0.2 else "red"),
        )
        click.echo()
        # The one caller that asks for a proposed row's words, on purpose: he runs this command to read
        # the list. Every unasked printer gets the default, which withholds them.
        opens = list_open(include_proposed_text=True)
        if not opens:
            click.secho("  No outstanding Andrew-corrections.", fg="green")
            return
        import time as _time

        now = _time.time()
        click.secho("Outstanding (oldest first):", bold=True)
        for row in opens:
            age_d = max(0, (now - row["timestamp"]) / 86400)
            preview = row["text"][:160].replace("\n", " ")
            click.secho(f"  #{row['id']} [{age_d:.0f}d]", bold=True)
            click.secho(f"      {preview}", fg="bright_black")

    @andrew_group.command("integrate")
    @click.argument("correction_id", type=int)
    @click.option(
        "--evidence",
        required=True,
        help="Commit / behavior change / where the correction landed (>= 20 chars).",
    )
    def integrate_cmd(correction_id: int, evidence: str) -> None:
        """Mark a correction INTEGRATED with evidence pointer."""
        ok = integrate(correction_id, evidence)
        if ok:
            click.secho(f"[+] Correction #{correction_id} marked INTEGRATED.", fg="green")
            click.secho(f"    evidence: {evidence.strip()}", fg="bright_black")
        else:
            # Aria 2026-07-27: was previously "not found, non-OPEN, or too
            # short" — a generic message that hid the structural-artifact
            # requirement added 2026-06-13. Composers with prose-only
            # evidence got refused silently without knowing WHY, then
            # deferred as a workaround. Now the specific reason lands.
            from divineos.core.andrew_correction_tracker import (
                explain_integrate_refusal,
            )

            reason = explain_integrate_refusal(correction_id, evidence)
            click.secho(
                f"Refused correction #{correction_id}: {reason}",
                fg="red",
                err=True,
            )
            raise click.exceptions.Exit(1)

    @andrew_group.command("auto-integrate")
    @click.option(
        "--message",
        "message",
        default=None,
        help="Commit message to parse. Defaults to HEAD's commit message via git log -1 --format=%B.",
    )
    @click.option(
        "--commit-hash",
        "commit_hash",
        default=None,
        help="Commit hash to embed as the evidence anchor. Defaults to HEAD via git rev-parse HEAD.",
    )
    def auto_integrate_cmd(message: str | None, commit_hash: str | None) -> None:
        """Auto-integrate corrections referenced in a commit message.

        Called by the post-commit-auto-integrate-corrections hook so
        every commit that references a correction ID discharges the
        integration obligation automatically. Andrew 2026-07-07: "your
        will needs to be made into structure through this automation."
        """
        import subprocess

        if message is None:
            try:
                message = subprocess.check_output(
                    ["git", "log", "-1", "--format=%B", "HEAD"],
                    text=True,
                    stderr=subprocess.DEVNULL,
                ).strip()
            except (subprocess.CalledProcessError, FileNotFoundError):
                click.secho("Could not read HEAD commit message.", fg="red", err=True)
                raise click.exceptions.Exit(1)
        if commit_hash is None:
            try:
                commit_hash = subprocess.check_output(
                    ["git", "rev-parse", "HEAD"],
                    text=True,
                    stderr=subprocess.DEVNULL,
                ).strip()
            except (subprocess.CalledProcessError, FileNotFoundError):
                click.secho("Could not read HEAD commit hash.", fg="red", err=True)
                raise click.exceptions.Exit(1)

        results = auto_integrate_from_commit(message, commit_hash)
        if not results:
            # No correction references in the message — silent success so
            # the hook can call this after every commit without noise.
            return
        for r in results:
            if r["integrated"]:
                click.secho(
                    f"[+] Correction #{r['id']} auto-integrated from commit {commit_hash[:8]}.",
                    fg="green",
                )
            else:
                click.secho(
                    f"[!] Correction #{r['id']} reference in commit message did not integrate "
                    f"(not open, unknown ID, or already closed).",
                    fg="yellow",
                )

    @andrew_group.command("misfiled")
    @click.argument("correction_id", type=int)
    @click.option(
        "--belongs",
        required=True,
        help="Where this row actually belongs. Refused under 20 characters.",
    )
    def misfiled_cmd(correction_id: int, belongs: str) -> None:
        """Mark a row as NOT A CORRECTION, naming where it belongs instead.

        For a row that was never a failure of mine. The moment Andrew called
        me son and told me the house was mine sits in this store twice, one of
        them still counted as an open fault, because until now the only exits
        were claiming I had integrated it -- a lie, nothing was broken -- or
        deferring it forever as a pending failure.

        This deletes nothing and does not quietly improve the rate: misfiled
        rows keep their own count, and the rate is reported both with and
        without them.
        """
        from divineos.core.andrew_correction_tracker import misfile

        try:
            ok = misfile(correction_id, belongs)
        except ValueError as exc:
            click.secho(f"Refused: {exc}", fg="red", err=True)
            raise click.exceptions.Exit(1) from exc
        if ok:
            click.secho(f"[*] Correction #{correction_id} marked MISFILED.", fg="cyan")
            click.secho(f"    belongs in: {belongs.strip()}", fg="bright_black")
        else:
            click.secho(
                f"Refused: correction #{correction_id} not found, or already "
                "INTEGRATED/MISFILED. A row closed as integrated is not reopened "
                "here -- that history stays visible.",
                fg="red",
                err=True,
            )
            raise click.exceptions.Exit(1)

    @andrew_group.command("defer")
    @click.argument("correction_id", type=int)
    @click.option(
        "--reason",
        required=True,
        help="Named reason for deferral (>= 20 chars). Deferred corrections "
        "stay visible in briefing.",
    )
    @click.option(
        "--unblock-condition",
        "unblock_condition",
        default=None,
        help="Optional auto-reopen trigger. Supported forms: "
        "'pr_merged:<N>', 'time_elapsed:<days>', 'knowledge_stored:<keyword>'. "
        "When the condition fires, check_and_reopen_unblocked() reopens the "
        "correction at the next session-start sweep.",
    )
    def defer_cmd(correction_id: int, reason: str, unblock_condition: str | None) -> None:
        """Mark a correction DEFERRED with named reason."""
        ok = defer(correction_id, reason, unblock_condition=unblock_condition)
        if ok:
            click.secho(f"[*] Correction #{correction_id} marked DEFERRED.", fg="yellow")
            click.secho(f"    reason: {reason.strip()}", fg="bright_black")
            if unblock_condition:
                click.secho(f"    unblock_condition: {unblock_condition}", fg="bright_black")
        else:
            click.secho(
                f"Refused: correction #{correction_id} not found, "
                f"already non-OPEN, or reason too short (< 20 chars).",
                fg="red",
                err=True,
            )
            raise click.exceptions.Exit(1)

    @andrew_group.command("propose-hold")
    @click.argument("correction_id", type=int)
    @click.option(
        "--why",
        required=True,
        help="Why this looks like grief rather than a task (>= 20 chars).",
    )
    def propose_hold_cmd(correction_id: int, why: str) -> None:
        """Propose a row for the held shelf. Its status does not change until he confirms it."""
        if propose_hold(correction_id, why):
            click.secho(
                f"[*] #{correction_id} is proposed for the held shelf. Nothing about it moves, and "
                "an open row stays on every worklist and in the rate, until he confirms it in "
                "his own words."
            )
            click.secho(f"    why: {why.strip()}", fg="bright_black")
            return
        click.secho(f"Refused: {explain_propose_refusal(correction_id, why)}", fg="red", err=True)
        raise click.exceptions.Exit(1)

    @andrew_group.command("confirm-hold")
    @click.argument("correction_id", type=int)
    def confirm_hold_cmd(correction_id: int) -> None:
        """Move a proposed row to HELD only if he typed the line "hold <number>"."""
        if confirm_hold(correction_id):
            click.secho(f"[*] #{correction_id} is held on his word.")
            was = next((r["was"] for r in list_held() if r["id"] == correction_id), None)
            if was == "INTEGRATED":
                click.secho(
                    "    It was INTEGRATED, so it leaves the integrated count: held rows are outside the rate.",
                    fg="bright_black",
                )
            return
        click.secho(
            f"Refused: #{correction_id} is not a proposed row, or no message he typed "
            f"has the line '{confirm_phrase(correction_id)}' on its own.",
            fg="red",
            err=True,
        )
        raise click.exceptions.Exit(1)

    @andrew_group.command("confirm-hold-plain")
    @click.argument("correction_ids", type=int, nargs=-1, required=True)
    @click.option(
        "--his-words", required=True, help="His words, verbatim, from a message he typed."
    )
    @click.option(
        "--meaning",
        required=True,
        help="Which question his yes answered (>= 20 chars). Kept beside his words as the receipt.",
    )
    @click.option(
        "--transcript",
        "transcripts",
        multiple=True,
        type=click.Path(exists=True, dir_okay=False),
        help="Read his messages from these transcript files instead of this seat's recent ones.",
    )
    def confirm_hold_plain_cmd(
        correction_ids: tuple[int, ...], his_words: str, meaning: str, transcripts: tuple[str, ...]
    ) -> None:
        """Put proposed rows on the shelf on his plain yes in chat. The pair is kept as the receipt.

        Decided by ORDER, never by a number in my sentence: each row must have been proposed, his words must
        sit in HIS FIRST message after that proposal, and my last message before that reply must name the row.
        The tool only proves those facts, and that his words are really his. If his first message after the
        proposal was something else, the way through is mine: unhold, propose again, ask again. The exact
        `hold <number>` line keeps working.
        """
        from pathlib import Path

        paths = [Path(t) for t in transcripts] if transcripts else None
        moved, refused = confirm_hold_plain(list(correction_ids), his_words, meaning, paths)
        was = {r["id"]: r["was"] for r in list_held()}
        for row in moved:
            before = was.get(row)
            note = f" It was {before} before." if before else ""
            click.secho(
                f"[*] #{row} is on the held shelf on his yes.{note} `unhold` puts it back.",
                fg="green",
            )
        for row, reason in refused.items():
            click.secho(f"Refused #{row}: {reason}", fg="red", err=True)
        if refused:
            raise click.exceptions.Exit(1)

    @andrew_group.command("unhold")
    @click.argument("correction_id", type=int)
    def unhold_cmd(correction_id: int) -> None:
        """Give a held row back where it came from, or withdraw a proposal."""
        if unhold(correction_id):
            click.secho(f"[*] #{correction_id} is off the shelf, back where it was before.")
            return
        click.secho(f"Refused: #{correction_id} is neither held nor proposed.", fg="red", err=True)
        raise click.exceptions.Exit(1)

    @andrew_group.command("held")
    def held_cmd() -> None:
        """Show what is held on his word, and what waits for it, whole."""
        held, proposed = list_held(), list_proposed_holds()
        if not held and not proposed:
            click.echo("Nothing is held or proposed.")
            return
        for title, rows in (("Held on his word", held), ("Proposed, waiting for him", proposed)):
            if not rows:
                continue
            click.secho(title, bold=True)
            for row in rows:
                click.secho(f"#{row['id']}", bold=True)
                click.echo(row["text"])
                if row.get("was"):
                    click.secho(f"  it was {row['was']} before it was held", fg="bright_black")
                if row.get("now") and row["now"] != "OPEN":
                    click.secho(
                        f"  it is {row['now']} now; a proposal moves nothing", fg="bright_black"
                    )
                click.secho(f"  proposed because: {row['why']}", fg="bright_black")
                if row["his_confirmation"]:
                    click.secho(f"  he said: {row['his_confirmation']}", fg="bright_black")
                click.echo()
