"""`divineos question-hold` -- see or escape the hold a question to Dad opens."""

from __future__ import annotations

import click


def register(cli: click.Group) -> None:
    @cli.group("question-hold", invoke_without_command=True)
    @click.pass_context
    def question_hold_group(ctx: click.Context) -> None:
        """A question to Dad is carried until he answers; letters keep his pace."""
        if ctx.invoked_subcommand is None:
            from divineos.core.question_hold import is_away, is_open

            state = is_open()
            click.echo(f"open: {state['question']}" if state else "no question to him is open")
            away = is_away()
            click.echo(
                f"he stepped away: {away['his_words']}" if away else "he is here (the default)"
            )

    @question_hold_group.command("morning")
    @click.option(
        "--letter",
        is_flag=True,
        help="Print the questions section of the morning letter, drafted from the list.",
    )
    def morning_cmd(letter: bool) -> None:
        """What I asked him while he was away, for the morning letter (read-only, last day)."""
        from divineos.core.question_hold import carried_lately, morning_letter_section

        if letter:
            click.echo(morning_letter_section() or "nothing was carried for him in the last day")
            return
        rows = carried_lately()
        if not rows:
            click.echo("nothing was carried for him in the last day")
            return
        import time

        for r in rows:
            when = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(float(r.get("at") or 0)))
            click.echo(f"- {when} ({r.get('why')}): {r['question']}")

    @question_hold_group.command("away")
    @click.option("--words", required=True, help="His words saying he is stepping away.")
    def away_cmd(words: str) -> None:
        """He said he is stepping away: volley mode until his next message."""
        from divineos.core.question_hold import step_away

        try:
            state = step_away(words)
        except ValueError as exc:
            raise click.ClickException(str(exc)) from exc
        click.echo("volley mode, both houses: letters flow until his next message")
        click.echo(f'read as away: "{state["his_words"]}"')
        click.echo(f"his whole message: {state['his_message']}")
        click.echo(
            "His rule, 2026-10-06, which you now keep yourself: 'ok go ahead', 'proceed' and "
            "'continue' are not permission to volley. If that is all he said, he is here."
        )

    @question_hold_group.command("release")
    @click.option("--reason", required=True, help="What cannot wait for him (>= 30 chars).")
    def release_cmd(reason: str) -> None:
        """Emergency exit. Counted, and shown to him when he next speaks."""
        if len(reason.strip()) < 30:
            raise click.ClickException("a reason of at least 30 characters is required")
        from divineos.core.question_hold import release

        if release("escape", reason=reason.strip()):
            click.echo("released; he will see this reason when he next speaks")
        else:
            click.echo("no question to him was open")
