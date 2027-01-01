"""CLI: divineos his -- what Dad said, kept at the front door, and our sort of it.

    divineos his pending
    divineos his sort <uuid> --kind build|standing|not_an_ask --to aether|aria|both --reason "..."

The sort-first refusal (core/sort_first.py) names these as its way out, so
they are the only commands that pass while a message of his waits unsorted.
"""

from __future__ import annotations

import click

from divineos.core import his_asks, sort_first
from divineos.core.sibling_audit_rounds import acting_seat


def _seat() -> str:
    # Same fallback the front door files under, so the refusal and the sort
    # always agree about which seat a message belongs to.
    return acting_seat()


def register(cli: click.Group) -> None:
    @cli.group("his", invoke_without_command=True)
    @click.pass_context
    def his_group(ctx: click.Context) -> None:
        """What Dad said, kept at the front door, and how we sorted it."""
        if ctx.invoked_subcommand is None:
            click.echo(ctx.get_help())

    @his_group.command("pending")
    @click.option(
        "--every-seat",
        is_flag=True,
        help="Also show what he said in the other window. Those are not yours to sort.",
    )
    def pending_cmd(every_seat: bool) -> None:
        """His messages that are kept and not yet sorted, in his words, whole."""
        seat = _seat()
        kept = his_asks.pending() if every_seat else sort_first.waiting_here(seat)
        if kept is None:
            raise click.ClickException(
                f"his record could not be read at {his_asks.his_asks_path()}. "
                "Unreadable is not empty: nothing here says he has been heard."
            )
        if not kept:
            click.echo("Nothing of his is waiting to be sorted in this seat.")
            return
        for message in kept:
            where = "" if message.seat == seat else f"  [kept in {message.seat}'s window]"
            found = "" if message.record_found else "  record never found"
            click.echo(f"uuid {message.sort_id}  ({message.said_at}){where}{found}")
            for line in message.his_text.strip().splitlines():
                click.echo(f"  > {line}" if line else "  >")
            if message.sent_before:
                # For auditing our sort; never evidence he approved anything.
                before = " ".join(message.sent_before.split())
                shown = before if len(before) <= 300 else before[:300] + " ..."
                click.echo(f"  right before, we had sent: {shown}")
            click.echo("")
        click.echo(f"Sort each one: {sort_first.SORT_USAGE}")

    @his_group.command("sort")
    @click.argument("uuid")
    @click.option("--kind", required=True, type=click.Choice(his_asks.KINDS))
    @click.option(
        "--to",
        "addressed_to",
        required=True,
        type=click.Choice(his_asks.ADDRESSEES),
        help="Who he said it to.",
    )
    @click.option("--reason", default="", help="Required for not_an_ask and for a supersede.")
    @click.option("--supersedes", type=int, default=None, help="The sort number this one corrects.")
    @click.option(
        "--preceded-by",
        default=None,
        help="What we sent him right before, quoted, when the door did not capture it. "
        "Required for not_an_ask then. A record of our sort, never his consent to it.",
    )
    @click.option(
        "--integrated-at",
        default=None,
        help="Required for a standing sort: a file that exists where the instruction was built in "
        "(a gate, a memory, a doc). If nowhere holds it yet, the honest sort is build.",
    )
    @click.option(
        "--holds-line",
        default=None,
        help="Required for a standing sort, beside --integrated-at: the exact whole line in that file "
        "that carries the instruction. Refused unless that line is there; a presence check, never a "
        "judgement that it answers his words.",
    )
    def sort_cmd(
        uuid: str,
        kind: str,
        addressed_to: str,
        reason: str,
        supersedes: int | None,
        preceded_by: str | None,
        integrated_at: str | None,
        holds_line: str | None,
    ) -> None:
        """Say what a message of his is and who he said it to. Kept, attributed, open."""
        seat = _seat()
        try:
            sort_id = his_asks.sort(
                uuid,
                kind,
                reason,
                seat,
                addressed_to=addressed_to,
                supersedes=supersedes,
                preceded_by=preceded_by,
                integrated_at=integrated_at,
                holds_line=holds_line,
            )
        except his_asks.HisAsksRefused as exc:
            raise click.ClickException(str(exc)) from exc
        click.secho(f"[+] sort #{sort_id}: {kind}, said to {addressed_to}.", fg="green")
        home = his_asks.standing_home(uuid)
        if home is not None:
            click.echo(f"  built in: {home[0]} ({'exists' if home[1] else 'MISSING now'})")
        holds = his_asks.standing_holds(uuid)
        if holds is not None:
            says = {
                True: "yes",
                False: "NO, the file no longer has that line",
                None: "could not read the file",
            }
            click.echo(f"  the line: {holds[0]}")
            click.echo(f"  still holds: {says[holds[1]]}")
        left = sort_first.waiting_here(seat)
        if left:
            click.echo(f"{len(left)} more of his still waiting here: divineos his pending")
        click.echo("The sort is the reading, not the reply. He is still owed an answer.")

    @his_group.command("owed")
    def owed_cmd() -> None:
        """What of his is still open, oldest first, with how long each has waited.

        The one place a seat can read his open asks on demand. The prompt surface
        collapses a repeat by design, and the night notes tell a seat to take his
        open asks first, so there has to be a command that prints them. Short asks
        come out whole; one screen is the limit, shared across the asks, so a huge
        row cannot flood it (the test pins that), and a row that is cut says how
        many characters were left out and the command that returns the whole
        (`divineos his-words find`). The count and the age are read from the store
        each time and never typed into a note (walk-cced8dbc830e,
        walk-f5e595249763). Read-only.
        """
        from divineos.core import andrew_request_repeats as repeats

        owed = repeats.owed()
        if owed is None:
            click.echo(
                "His open asks could not be read just now. That is not the same as there being none."
            )
            return
        if not owed:
            click.echo("Nothing of his is open in the record.")
            return
        click.echo(repeats.surface(budget=2400))

    @his_group.command("door")
    @click.option(
        "--transcript",
        "transcript_path",
        required=True,
        type=click.Path(exists=True, dir_okay=False),
        help="The session transcript to count his arrivals from.",
    )
    @click.option("--hours", default=24, show_default=True, help="How far back to count.")
    def door_cmd(transcript_path: str, hours: int) -> None:
        """How many of his messages the door caught, counted from what arrived."""
        from divineos.core import door_report

        click.echo(door_report.render(door_report.report(transcript_path, _seat(), hours)))
