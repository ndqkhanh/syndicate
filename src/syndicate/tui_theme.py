"""Syndicate brand — Indigo + saffron, hex-cluster logo."""
from __future__ import annotations

from harness_tui.theme import Theme
from harness_tui.themes import catppuccin_mocha

SYNDICATE_LOGO = r"""
       [bold #4338CA]⬡[/]──[bold #4338CA]⬡[/]
      [bold #4338CA]╱[/]    [bold #4338CA]╲[/]
   [bold #F59E0B]⬡[/]   [bold #4338CA]⬡[/]   [bold #F59E0B]⬡[/]   [dim]Syndicate[/]
      [bold #4338CA]╲[/]    [bold #4338CA]╱[/]
       [bold #4338CA]⬡[/]──[bold #4338CA]⬡[/]
""".strip("\n")


def syndicate_theme() -> Theme:
    return catppuccin_mocha().with_brand(
        name="syndicate",
        primary="#818CF8",
        primary_alt="#4338CA",
        accent="#F59E0B",
        ascii_logo=SYNDICATE_LOGO,
        spinner_frames=("⬡", "⬢", "⬡", "⬢"),
    )
