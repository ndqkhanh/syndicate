"""Syndicate project widgets — handoff inspector with denial reasons."""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Literal

from rich.markup import escape
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widgets import ListItem, ListView, Static


HandoffState = Literal["allowed", "denied", "pending"]
_STATE_STYLE = {
    "allowed": ("OK", "green"),
    "denied":  ("X",  "red"),
    "pending": ("?",  "yellow"),
}


@dataclass
class Handoff:
    id: str
    source_agent: str
    target_agent: str
    state: HandoffState
    rule: str = ""
    payload_summary: str = ""
    reason: str = ""
    ts: str = ""


_DEMO_HANDOFFS = [
    Handoff(id="h-9012", source_agent="researcher", target_agent="critic",
            state="allowed", rule="permit researcher->critic on intent=review",
            payload_summary="draft v3 (4218 chars)",
            ts="14:02:11"),
    Handoff(id="h-9013", source_agent="critic", target_agent="executor",
            state="denied",
            rule="deny: critic->executor unless intent=accept and Pass^k>=0.8",
            payload_summary="proposed-edit-set (12 hunks)",
            reason="Pass^k=0.62 below threshold",
            ts="14:03:55"),
    Handoff(id="h-9014", source_agent="researcher", target_agent="archivist",
            state="pending", rule="awaiting archivist availability",
            payload_summary="bibliography (89 entries)",
            ts="14:04:10"),
    Handoff(id="h-9015", source_agent="planner", target_agent="researcher",
            state="allowed", rule="permit planner->researcher with budget<=$1.50",
            payload_summary="research-plan-v2",
            ts="14:04:50"),
]


class HandoffInspector(Vertical):
    DEFAULT_CSS = """
    HandoffInspector {
        height: 1fr;
    }
    HandoffInspector ListView {
        height: 50%;
        background: $bg;
    }
    HandoffInspector #detail {
        height: 1fr;
        padding: 1;
        background: $bg_alt;
    }
    """

    def __init__(self, handoffs: List[Handoff] | None = None) -> None:
        super().__init__()
        self.handoffs = list(handoffs) if handoffs is not None else list(_DEMO_HANDOFFS)

    def compose(self) -> ComposeResult:
        items = []
        for i, h in enumerate(self.handoffs):
            label, color = _STATE_STYLE[h.state]
            line = Text()
            line.append(f"{label}  ", style=f"bold {color}")
            line.append(h.id, style="bold")
            line.append("  ")
            line.append(f"{h.source_agent}", style="cyan")
            line.append(" -> ", style="dim")
            line.append(f"{h.target_agent}", style="magenta")
            items.append(ListItem(Static(line), id=f"ho-{i}"))
        yield ListView(*items, id="handoffs")
        yield Static(self._detail(0), id="detail")

    def on_list_view_highlighted(self, event: ListView.Highlighted) -> None:
        if event.item is None:
            return
        idx = int((event.item.id or "ho-0")[3:])
        self.query_one("#detail", Static).update(self._detail(idx))

    def _detail(self, idx: int) -> Panel:
        if not self.handoffs:
            return Panel(Text("(no handoffs)", style="dim"), border_style="dim")
        h = self.handoffs[idx]
        label, color = _STATE_STYLE[h.state]
        body = Text()
        body.append(f"{label}  ", style=f"bold {color}")
        body.append(h.id, style="bold")
        body.append(f"  ·  {h.ts}", style="dim")
        body.append("\n\n")
        body.append("from: ", style="dim")
        body.append(h.source_agent, style="bold cyan")
        body.append("    to: ", style="dim")
        body.append(h.target_agent, style="bold magenta")
        body.append("\n\nrule: ", style="dim")
        body.append(escape(h.rule or "(unspecified)"), style="default")
        body.append("\n\npayload: ", style="dim")
        body.append(escape(h.payload_summary or "(empty)"), style="default")
        if h.reason:
            body.append("\n\nreason: ", style="dim")
            body.append(escape(h.reason), style=color)
        return Panel(body, title="[bold]handoff[/]", title_align="left",
                     border_style=color)
