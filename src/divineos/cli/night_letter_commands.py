"""`divineos night-letter add`: the one door to the shared night letter to Dad.

The seat and the file are not arguments, so neither can be got wrong: the seat is read from this
checkout's data home and the file is today's letter in the shared letters folder. The work is in
``core/night_letter.py``.
"""

from __future__ import annotations

import sys
from datetime import date, datetime
from pathlib import Path

import click


def _shared_letters() -> Path:
    return Path.home() / ".divineos-shared" / "letters"


def register(cli: click.Group) -> None:
    """Register `divineos night-letter`."""

    @cli.group("night-letter")
    def night_letter_group() -> None:
        """The shared night letter to Dad: added to, never written whole."""

    @night_letter_group.command("add")
    @click.option(
        "--from-file",
        "from_file",
        type=click.Path(exists=True, dir_okay=False, path_type=Path),
        default=None,
        help="A file holding your section's text. Without it the text is read from standard input.",
    )
    @click.option(
        "--day",
        default=None,
        help="YYYY-MM-DD of an EXISTING letter to add to. Only today's letter can be created.",
    )
    @click.option(
        "--folder",
        type=click.Path(file_okay=False, path_type=Path),
        default=None,
        help="Another letters folder, for a rehearsal. Default: the shared letters folder.",
    )
    def add_cmd(from_file: Path | None, day: str | None, folder: Path | None) -> None:
        """Add this seat's section to the end of the night letter. Nothing already there changes."""
        from divineos.core import night_letter
        from divineos.core.sibling_audit_rounds import this_seat

        seat = this_seat()
        if seat is None:
            click.secho(
                "COULD NOT TELL WHOSE SEAT THIS IS, so nothing was added. The seat is read from "
                "this checkout's data home; run `divineos doctor` to see which home it resolves to.",
                fg="red",
                err=True,
            )
            sys.exit(2)
        text = (
            from_file.read_text(encoding="utf-8")
            if from_file is not None
            else sys.stdin.buffer.read().decode("utf-8")
        )
        now = datetime.now()
        try:
            which = date.fromisoformat(day) if day else now.date()
        except ValueError:
            click.secho(
                f"--day must be YYYY-MM-DD, got {day!r}. Nothing was added.", fg="red", err=True
            )
            sys.exit(2)
        target = folder or _shared_letters()
        try:
            result = night_letter.add_section(
                target, seat, text, day=which, now=now, create=(which == now.date())
            )
        except night_letter.NothingToAdd:
            click.secho(
                "The section was empty, so nothing was added. Put your words in a file and pass "
                "it with --from-file.",
                fg="red",
                err=True,
            )
            sys.exit(2)
        except night_letter.CannotHardLink as exc:
            click.secho(f"{exc}\nNothing was added.", fg="red", err=True)
            sys.exit(2)
        except night_letter.NoSuchLetter as exc:
            click.secho(f"{exc}. Nothing was added.", fg="red", err=True)
            sys.exit(2)

        click.echo(f"Added to {result.path}")
        click.echo(f"  wrote the heading: {result.heading}")
        click.echo(f"  {result.bytes_before} bytes before, {result.bytes_after} after")
        click.echo("  sections now in the letter:")
        for heading in result.headings:
            click.echo(f"    {heading}")
        if result.created:
            click.echo("  (this add created the letter)")

        house = Path.cwd() / "family" / "letters"
        alarms = [result.alarm] if result.alarm else []
        if folder is None and house.is_dir():
            try:
                copied = night_letter.copy_to_house(result.path, house)
                click.echo(f"  house copy refreshed from the shared letter: {copied}")
            except night_letter.HouseCopyHoldsMore as exc:
                alarms.append(str(exc))

        if alarms:
            click.secho("\n" + "\n".join(alarms), fg="red", err=True)
            sys.exit(3)
