"""Syndicate TUI — multi-agent product platform."""
from __future__ import annotations

import os
from typing import Optional

import click
from harness_tui import HarnessApp, ProjectConfig
from harness_tui.commands.registry import register_command
from harness_tui.transport import HTTPTransport, MockTransport

from .tui_theme import syndicate_theme
from .widgets import HandoffInspector


@register_command(name="agent", description="List or kill subagents",
                  category="Syndicate")
async def cmd_agent(app, args: str) -> None:  # type: ignore[no-untyped-def]
    if args.startswith("list"):
        app.shell.chat_log.write_system("(see sidebar Agents tab for the live tree)")
    elif args.startswith("kill "):
        aid = args[5:].strip()
        app.shell.chat_log.write_system(f"agent {aid}: kill signaled")
    else:
        app.shell.chat_log.write_system("usage: /agent list | /agent kill <id>")


@register_command(name="handoff", description="Replay a handoff by id",
                  category="Syndicate")
async def cmd_handoff(app, args: str) -> None:  # type: ignore[no-untyped-def]
    hid = args.strip() or "(no id)"
    app.shell.chat_log.write_system(f"handoff replay: {hid}")


@register_command(name="workflow", description="Run a registered workflow",
                  category="Syndicate")
async def cmd_workflow(app, args: str) -> None:  # type: ignore[no-untyped-def]
    if args.startswith("run "):
        name = args[4:].strip()
        app.shell.chat_log.write_system(f"workflow {name!r}: dispatched")
    else:
        app.shell.chat_log.write_system("usage: /workflow run <name>")


@click.command()
@click.option("--url", default=None)
@click.option("--mock", is_flag=True)
@click.option("--serve", is_flag=True,
              help="Run the TUI in a browser via textual-serve.")
@click.option("--port", type=int, default=8005,
              help="Web mode port (with --serve).")
@click.option("--host", default="127.0.0.1",
              help="Web mode host (with --serve).")
def main(url: Optional[str], mock: bool, serve: bool, port: int, host: str) -> None:
    """Open the Syndicate TUI."""
    if serve:
        from harness_tui.serve import serve_app, make_module_command

        flags = []
        if mock:
            flags.append("--mock")
        if url:
            flags.append(f"--url {url}")
        serve_app(
            command=make_module_command("syndicate.tui", " ".join(flags)),
            host=host, port=port,
            title="syndicate",
        )
        return
    if mock:
        transport = MockTransport()
    else:
        backend = url or os.environ.get("SYNDICATE_BACKEND") or "http://localhost:8005"
        transport = HTTPTransport(
            backend,
            endpoints={"run": "/v1/workflows"},
            payload_builder=lambda t, m: {"name": "default", "params": {"goal": t}},
            text_field="result",
        )
    cfg = ProjectConfig(
        name="syndicate",
        description="Multi-agent product platform",
        theme=syndicate_theme(),
        transport=transport,
        model=os.environ.get("SYNDICATE_MODEL", "auto"),
        sidebar_tabs=[("Handoffs", HandoffInspector())],
    )
    app = HarnessApp(cfg)
    app.run()
    summary = getattr(app, "last_exit_summary", None)
    if summary:
        click.echo(summary.render())


if __name__ == "__main__":  # pragma: no cover
    main()
