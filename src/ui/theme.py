#!/usr/bin/env python3

# Copyright © 2020-2026, Meheret Tesfaye Batu <meherett.batu@gmail.com>
#             2024-2026, Abenezer Lulseged Wube <itsm3abena@gmail.com>
#             2024-2026, Eyoel Tadesse <eyoel_tadesse@proton.me>
# Distributed under the MIT software license, see the accompanying
# file COPYING or https://opensource.org/license/mit

import re

from src.utils import resolve_path

# Design tokens of the default "Obsidian" theme of https://hdwallet.online.
# theme.css refers to them as @name.
TOKENS: dict = {
    "bg": "#0B0F14",
    "surface": "#11171F",
    "field": "#18202A",
    "field-hover": "#1E2834",
    "pane": "#06080B",
    "overlay": "rgba(3, 5, 8, 184)",
    "border": "rgba(131, 185, 255, 36)",
    "border-subtle": "rgba(131, 185, 255, 26)",
    "border-strong": "rgba(131, 185, 255, 102)",
    "text": "#E6EDF5",
    "muted": "#8A97A8",
    "faint": "#5D6878",
    "disabled": "#3E4855",
    "accent": "#83B9FF",
    "accent-hover": "#B5D4FF",
    "accent-soft": "rgba(131, 185, 255, 38)",
    "on-accent": "#0B0F14",
    "success": "#2FA36B",
    "warning": "#F5B451",
    "warning-border": "rgba(245, 180, 81, 115)",
    "danger": "#FF6B6B",
    "danger-border": "rgba(255, 107, 107, 128)",
    "radius-card": "12px",
    "radius-field": "8px",
    "radius-chip": "6px",
    "font-sans": '"Inter", "Segoe UI", sans-serif',
    "font-mono": '"JetBrains Mono", "Cascadia Code", monospace',
    "font-button": '"HDWallet UI", "Inter", sans-serif',
    "font-heading": '"HDWallet Display", "Inter", sans-serif'
}

FONT_FILES: list = [
    "Inter-Regular.ttf",
    "Inter-Medium.ttf",
    "Inter-Bold.ttf",
    "JetBrainsMono-Regular.ttf",
    "HDWalletUI-Regular.otf",
    "HDWalletDisplay-Regular.otf"
]


def render_stylesheet(stylesheet: str) -> str:
    """
    Replace the @name design tokens of a stylesheet with their values.

    :param stylesheet: The stylesheet to render.
    :return: The stylesheet that Qt can parse.
    """
    tokens = {
        **TOKENS, "images": resolve_path("src/ui/images").replace("\\", "/")
    }
    return re.sub(r"@([a-z]+(?:-[a-z]+)*)", lambda match: tokens[match.group(1)], stylesheet)
