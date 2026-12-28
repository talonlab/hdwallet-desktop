#!/usr/bin/env python3

# Copyright © 2020-2026, Meheret Tesfaye Batu <meherett.batu@gmail.com>
#             2024-2026, Abenezer Lulseged Wube <itsm3abena@gmail.com>
#             2024-2026, Eyoel Tadesse <eyoel_tadesse@proton.me>
# Distributed under the MIT software license, see the accompanying
# file COPYING or https://opensource.org/license/mit

import os
import re
import tempfile
from typing import Optional, Union

from PySide6.QtWidgets import (
    QAbstractButton, QApplication, QLabel
)
from PySide6.QtCore import Qt
from PySide6.QtGui import (
    QColor, QGuiApplication, QIcon, QPixmap
)

from src.utils import resolve_path, settings

# Design tokens of the themes of https://hdwallet.online. theme.css refers to them as @name.
# The other themes only hold what differs from "obsidian".
THEMES: dict = {
    "obsidian": {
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
        "code-key": "#83B9FF",
        "code-value": "#E6EDF5",
        "code-literal": "#F5B451",
        "code-punctuation": "#8A97A8",
        "radius-card": "12px",
        "radius-field": "8px",
        "radius-chip": "6px",
        "logo-body": "#83B9FF",
        "logo-card": "#0C7B93",
        "logo-inside": "#0B0F14",
        "font-sans": '"Inter", "Segoe UI", sans-serif',
        "font-mono": '"JetBrains Mono", "Cascadia Code", monospace',
        "font-button": '"HDWallet UI", "Inter", sans-serif',
        "font-heading": '"HDWallet Display", "Inter", sans-serif',
        "backdrop": ""
    },
    "paper": {
        "bg": "#FAF8F3",
        "surface": "#FFFFFF",
        "field": "#F4F2EC",
        "field-hover": "#ECE9E1",
        "pane": "#F3F0E8",
        "overlay": "rgba(40, 36, 28, 89)",
        "border": "rgba(27, 27, 27, 31)",
        "border-subtle": "rgba(27, 27, 27, 20)",
        "border-strong": "rgba(27, 27, 27, 76)",
        "text": "#1B1B1B",
        "muted": "#5F5B53",
        "faint": "#8C877C",
        "disabled": "#B9B4A8",
        "accent": "#2257D6",
        "accent-hover": "#1A46B0",
        "accent-soft": "rgba(34, 87, 214, 26)",
        "on-accent": "#FFFFFF",
        "success": "#1E8A55",
        "warning": "#A86A12",
        "warning-border": "rgba(168, 106, 18, 115)",
        "danger": "#C53030",
        "danger-border": "rgba(197, 48, 48, 115)",
        "code-key": "#2257D6",
        "code-value": "#1B1B1B",
        "code-literal": "#A86A12",
        "code-punctuation": "#8C877C",
        "radius-card": "8px",
        "radius-field": "6px",
        "radius-chip": "4px",
        "logo-body": "#2257D6",
        "logo-card": "#16378F",
        "logo-inside": "#FFFFFF"
    },
    "vault": {
        "bg": "#0A1424",
        "surface": "#0F1D33",
        "field": "#14263F",
        "field-hover": "#1A2F4D",
        "pane": "#071020",
        "border": "rgba(224, 179, 84, 46)",
        "border-subtle": "rgba(224, 179, 84, 28)",
        "border-strong": "rgba(224, 179, 84, 115)",
        "text": "#E8EDF5",
        "muted": "#93A1B8",
        "faint": "#63718A",
        "disabled": "#3D4A60",
        "accent": "#E0B354",
        "accent-hover": "#EBC877",
        "accent-soft": "rgba(224, 179, 84, 38)",
        "on-accent": "#0A1424",
        "code-key": "#E0B354",
        "code-value": "#E8EDF5",
        "code-literal": "#7FB2FF",
        "code-punctuation": "#93A1B8",
        "radius-card": "6px",
        "radius-field": "4px",
        "radius-chip": "3px",
        "logo-body": "#7FB2FF",
        "logo-card": "#E0B354",
        "logo-inside": "#0A1424"
    },
    "mainnet": {
        "bg": "#000000",
        "surface": "#050A06",
        "field": "#0A120C",
        "field-hover": "#0F1A12",
        "pane": "#000000",
        "border": "rgba(57, 255, 136, 64)",
        "border-subtle": "rgba(57, 255, 136, 36)",
        "border-strong": "rgba(57, 255, 136, 128)",
        "text": "#C8FFD9",
        "muted": "#5FA87A",
        "faint": "#3F7A55",
        "disabled": "#2E5C40",
        "accent": "#39FF88",
        "accent-hover": "#8DFFBF",
        "accent-soft": "rgba(57, 255, 136, 31)",
        "on-accent": "#000000",
        "success": "#39FF88",
        "warning": "#FFB000",
        "warning-border": "rgba(255, 176, 0, 115)",
        "danger": "#FF5F5F",
        "code-key": "#39FF88",
        "code-value": "#C8FFD9",
        "code-literal": "#FFB000",
        "code-punctuation": "#5FA87A",
        "radius-card": "0px",
        "radius-field": "0px",
        "radius-chip": "0px",
        "logo-body": "#39FF88",
        "logo-card": "#1F9E55",
        "logo-inside": "#000000",
        "font-sans": '"JetBrains Mono", "Cascadia Code", monospace',
        "font-button": '"JetBrains Mono", "Cascadia Code", monospace',
        "font-heading": '"JetBrains Mono", "Cascadia Code", monospace'
    },
    "blueprint": {
        "bg": "#0E2A47",
        "surface": "#12324F",
        "field": "#173A5C",
        "field-hover": "#1D4469",
        "pane": "#0A2038",
        "border": "rgba(255, 255, 255, 71)",
        "border-subtle": "rgba(255, 255, 255, 41)",
        "border-strong": "rgba(255, 255, 255, 128)",
        "text": "#F2F7FF",
        "muted": "#9CC0E6",
        "faint": "#6F8FB2",
        "disabled": "#4A6A8C",
        "accent": "#5CE1E6",
        "accent-hover": "#A6F2F4",
        "accent-soft": "rgba(92, 225, 230, 38)",
        "on-accent": "#0E2A47",
        "code-key": "#5CE1E6",
        "code-value": "#F2F7FF",
        "code-literal": "#FFD36E",
        "code-punctuation": "#9CC0E6",
        "radius-card": "0px",
        "radius-field": "0px",
        "radius-chip": "0px",
        "logo-body": "#5CE1E6",
        "logo-card": "#B4C3D6",
        "logo-inside": "#0E2A47",
        "backdrop": 'background-image: url("{images}/svg/grid.svg");'
    },
    "aurora": {
        "bg": "#0D0B1A",
        "surface": "#15122A",
        "field": "#1C1835",
        "field-hover": "#241F42",
        "pane": "#0A0815",
        "border": "rgba(255, 255, 255, 23)",
        "border-subtle": "rgba(255, 255, 255, 15)",
        "border-strong": "rgba(167, 139, 250, 115)",
        "text": "#ECEAF6",
        "muted": "#9A94B8",
        "faint": "#6B6589",
        "disabled": "#45405F",
        "accent": "#8B5CF6",
        "accent-hover": "#A78BFA",
        "accent-soft": "rgba(139, 92, 246, 51)",
        "on-accent": "#FFFFFF",
        "code-key": "#C4B5FD",
        "code-value": "#DCD8EE",
        "code-literal": "#5EEAD4",
        "code-punctuation": "#9A94B8",
        "radius-card": "14px",
        "radius-field": "10px",
        "radius-chip": "8px",
        "logo-body": "#8B5CF6",
        "logo-card": "#14B8A6",
        "logo-inside": "#0D0B1A",
        "backdrop": 'border-image: url("{images}/svg/aurora.svg") 0 0 0 0 stretch stretch;'
    }
}

# Name and description of the themes, in the order the settings show them
THEME_NAMES: dict = {
    "system": ("Match System", "Paper Wallet in light mode, Obsidian in dark mode"),
    "obsidian": ("Obsidian", "Dark, with a soft blue accent"),
    "paper": ("Paper Wallet", "Light, ink on paper"),
    "vault": ("Vault", "Navy and gold"),
    "mainnet": ("Mainnet", "Green on black terminal"),
    "blueprint": ("Blueprint", "Technical drawing on a grid"),
    "aurora": ("Aurora", "Violet and teal glows")
}

# The images are drawn in the colors of "obsidian", these are the tokens they stand for
IMAGE_COLORS: dict = {
    "#83B9FF": "accent", "#E6EDF5": "text", "#8A97A8": "muted", "#3E4855": "disabled",
    "#18202A": "field", "#0B0F14": "on-accent", "#fff": "text"
}
LOGO_COLORS: dict = {
    "#83B9FF": "logo-body", "#0C7B93": "logo-card", "#0B0F14": "logo-inside"
}

FONT_FILES: list = [
    "Inter-Regular.ttf",
    "Inter-Medium.ttf",
    "Inter-Bold.ttf",
    "JetBrainsMono-Regular.ttf",
    "HDWalletUI-Regular.otf",
    "HDWalletDisplay-Regular.otf"
]


# Stylesheets and icons can only load images from files. Removed when the app exits.
_images = tempfile.TemporaryDirectory(prefix="hdwallet-")


def active_theme() -> str:
    """
    Get the theme to show, with "system" resolved to a theme of its own.

    :return: A key of THEMES.
    """
    theme = settings.get("theme")
    if theme == "system":
        is_light = QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Light
        return "paper" if is_light else "obsidian"
    return theme if theme in THEMES else "obsidian"


def tokens(theme: Optional[str] = None) -> dict:
    """
    Get the design tokens of a theme.

    :param theme: A key of THEMES, the active theme by default.
    :return: The values of the tokens by name.
    """
    return {**THEMES["obsidian"], **THEMES[theme or active_theme()]}


def color(name: str) -> QColor:
    """
    Get a color of the active theme.

    :param name: The name of the design token.
    :return: The color.
    """
    value = tokens()[name]
    if value.startswith("rgba("):
        return QColor(*map(int, value[5:-1].split(",")))
    return QColor(value)


def images_path() -> str:
    """
    Get the folder with the images in the colors of the active theme, and draw them the first time.

    :return: The path of the folder, with an svg folder in it.
    """
    # A folder for each theme, Qt caches images by their path
    path = os.path.join(_images.name, active_theme())
    svg_path = os.path.join(path, "svg")
    if not os.path.isdir(svg_path):
        os.makedirs(svg_path)
        values, source = tokens(), resolve_path("src/ui/images/svg")
        for name in os.listdir(source):
            colors = LOGO_COLORS if name == "hdwalletLogoFullSize.svg" else IMAGE_COLORS
            with open(os.path.join(source, name), encoding="utf-8") as file:
                svg = re.sub(
                    "|".join(colors), lambda match: values[colors[match.group()]], file.read()
                )
            with open(os.path.join(svg_path, name), "w", encoding="utf-8") as file:
                file.write(svg)
    return path.replace("\\", "/")


def set_image(widget: Union[QAbstractButton, QLabel], name: str) -> None:
    """
    Show an image on a button or a label that follows the theme.

    :param widget: The button or label.
    :param name: The name of a file in src/ui/images/svg, without its extension.
    """
    widget.setProperty("themeImage", name)
    path = f"{images_path()}/svg/{name}.svg"
    if isinstance(widget, QLabel):
        widget.setPixmap(QPixmap(path))
    else:
        widget.setIcon(QIcon(path))


def refresh_images() -> None:
    """
    Redraw the images of set_image in the colors of the active theme.
    """
    for widget in QApplication.allWidgets():
        if widget.property("themeImage"):
            set_image(widget, widget.property("themeImage"))


def render_stylesheet(stylesheet: str) -> str:
    """
    Replace the @name design tokens of a stylesheet with their values in the active theme.

    :param stylesheet: The stylesheet to render.
    :return: The stylesheet that Qt can parse.
    """
    values = {**tokens(), "images": images_path()}
    values["backdrop"] = values["backdrop"].replace("{images}", values["images"])
    return re.sub(r"@([a-z]+(?:-[a-z]+)*)", lambda match: values[match.group(1)], stylesheet)
