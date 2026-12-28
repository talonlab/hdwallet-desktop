#!/usr/bin/env python3

# Copyright © 2020-2026, Meheret Tesfaye Batu <meherett.batu@gmail.com>
#             2024-2026, Abenezer Lulseged Wube <itsm3abena@gmail.com>
#             2024-2026, Eyoel Tadesse <eyoel_tadesse@proton.me>
# Distributed under the MIT software license, see the accompanying
# file COPYING or https://opensource.org/license/mit

from PySide6.QtWidgets import (
    QButtonGroup, QCheckBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea,
    QVBoxLayout, QWidget
)
from PySide6.QtCore import (
    QRectF, QSize, Qt, QTimer
)
from PySide6.QtGui import (
    QColor, QCursor, QPainter, QPainterPath, QPixmap
)

from hdwallet.info import __version__ as library_version

from src.info import __version__ as desktop_version
from src.ui.theme import THEME_NAMES, set_image, tokens
from src.utils import settings
from src.widgets.modal import Modal

SWITCHES: tuple = (
    (
        "remember", "Remember",
        "Keep generated results after a restart, in a file on this device. Leave it off on shared "
        "computers: results can include mnemonics and private keys, and the file is not encrypted."
    ),
    (
        "single_path", "Single path",
        "Show a path without ranges as one JSON result, the wallet and the path together. "
        "Off: the wallet and the path as two results."
    ),
    (
        "horizontal_scroll", "Horizontal scroll",
        "Keep long lines, like CSV rows, on one line and scroll the output sideways. "
        "Off: long lines wrap to the width of the output."
    )
)

LINKS: tuple = (
    ("Version", f"hdwallet-desktop {desktop_version}", "https://github.com/talonlab/hdwallet-desktop/releases"),
    ("Library", f"hdwallet {library_version}", "https://github.com/hdwallet-io/python-hdwallet"),
    ("Source", "github.com/talonlab/hdwallet-desktop", "https://github.com/talonlab/hdwallet-desktop"),
    ("Issues", "Report a problem", "https://github.com/talonlab/hdwallet-desktop/issues")
)


class Settings(Modal):
    """
    Settings modal implementation. Changes apply right away.
    """
    MAX_HEIGHT: int = 860

    def __init__(self, parent: QWidget, parent_frame: QWidget) -> None:
        """
        Initialize the Settings frame.

        :param parent: The main application window.
        :param parent_frame: Modal parent frame
        """
        super().__init__(parent, parent_frame)
        self.app = parent
        self.width: int = 560
        self.link_labels: list = []

        content = QWidget()
        self.column = QVBoxLayout(content)
        self.column.setContentsMargins(12, 8, 16, 12)
        self.column.setSpacing(12)

        close_button = QPushButton()
        close_button.setObjectName("settingsCloseQPushButton")
        close_button.setAccessibleName("Close")
        close_button.setFixedSize(32, 32)
        close_button.setIconSize(QSize(12, 12))
        set_image(close_button, "close")
        close_button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        close_button.clicked.connect(self.close)
        head = QHBoxLayout()
        head.addWidget(self.__label("settingsTitleQLabel", "Settings"))
        head.addWidget(close_button)
        self.column.addLayout(head)
        self.column.addWidget(self.__label("settingsTextQLabel", "Saved on this device only."))

        self.__add_section("Theme")
        self.__add_themes()

        self.__add_section("Output")
        for key, name, description in SWITCHES:
            switch = QCheckBox()
            switch.setObjectName("settingsSwitchQCheckBox")
            switch.setAccessibleName(name)
            switch.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
            switch.setChecked(settings.get(key))
            switch.toggled.connect(lambda checked, key=key: self.__change(key, checked))
            self.__add_row(name, description, switch)
        self.__add_view()

        self.__add_section("Data on this device")
        self.reset_button = QPushButton("Reset")
        self.reset_button.setObjectName("settingsResetQPushButton")
        self.reset_button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.reset_button.clicked.connect(self.__reset)
        self.__add_row(
            "Reset this device", "Remove the output, the saved output and the settings from this device.",
            self.reset_button
        )

        self.__add_section("About")
        about = QGridLayout()
        about.setHorizontalSpacing(24)
        about.setColumnStretch(1, 1)
        for row, (name, text, url) in enumerate(LINKS):
            link = self.__label("settingsTextQLabel", "")
            link.setOpenExternalLinks(True)
            self.link_labels.append((link, text, url))
            about.addWidget(self.__label("settingsTextQLabel", name), row, 0)
            about.addWidget(link, row, 1)
        self.__color_links()
        self.column.addLayout(about)
        self.column.addStretch()

        scroll_area = QScrollArea()
        scroll_area.setObjectName("settingsQScrollArea")
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_area.setWidget(content)
        self.layout().addWidget(scroll_area)
        self.re_adjust()

    def re_adjust(self) -> None:
        """
        Fit the height to the window, the settings scroll when they are higher.
        """
        self.height = min(self.MAX_HEIGHT, int(self.parent_frame.geometry().height() * 0.9))
        super().re_adjust()

    @staticmethod
    def __label(object_name: str, text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName(object_name)
        label.setWordWrap(True)
        return label

    def __add_section(self, title: str) -> None:
        line = QFrame()
        line.setObjectName("settingsLineQFrame")
        line.setFixedHeight(1)
        self.column.addWidget(line)
        self.column.addWidget(QLabel(title))

    def __add_row(self, name: str, description: str, control: QWidget) -> None:
        text = QVBoxLayout()
        text.setSpacing(4)
        text.addWidget(self.__label("settingsNameQLabel", name))
        text.addWidget(self.__label("settingsTextQLabel", description))
        row = QHBoxLayout()
        row.setSpacing(16)
        row.addLayout(text, 1)
        row.addWidget(control, 0, Qt.AlignmentFlag.AlignVCenter)
        self.column.addLayout(row)

    def __add_themes(self) -> None:
        grid = QGridLayout()
        grid.setSpacing(8)
        group = QButtonGroup(self)
        for index, (key, (name, description)) in enumerate(THEME_NAMES.items()):
            button = QPushButton()
            button.setObjectName("settingsThemeQPushButton")
            button.setAccessibleName(name)
            button.setAccessibleDescription(description)
            button.setCheckable(True)
            button.setChecked(settings.get("theme") == key)
            button.setFixedHeight(80)
            button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
            button.clicked.connect(lambda _, key=key: self.__change("theme", key))

            swatch = QLabel()
            swatch.setPixmap(self.__swatch(key))
            text = QVBoxLayout()
            text.setSpacing(2)
            text.addStretch()
            text.addWidget(self.__label("settingsThemeNameQLabel", name))
            text.addWidget(self.__label("settingsTextQLabel", description))
            text.addStretch()
            row = QHBoxLayout(button)
            row.setContentsMargins(10, 4, 10, 4)
            row.setSpacing(12)
            row.addWidget(swatch)
            row.addLayout(text, 1)
            for label in button.findChildren(QLabel):
                label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

            group.addButton(button)
            grid.addWidget(button, index // 2, index % 2)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        self.column.addLayout(grid)

    def __swatch(self, theme: str) -> QPixmap:
        """
        Draw a small preview of a theme.

        :param theme: A key of THEME_NAMES.
        :return: The preview.
        """
        ratio = self.devicePixelRatioF()
        pixmap = QPixmap(round(44 * ratio), round(32 * ratio))
        pixmap.setDevicePixelRatio(ratio)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        outline = QPainterPath()
        outline.addRoundedRect(QRectF(0.5, 0.5, 43, 31), 6, 6)
        painter.setClipPath(outline)
        if theme == "system":
            painter.fillRect(QRectF(0, 0, 22, 32), QColor(tokens("paper")["bg"]))
            painter.fillRect(QRectF(22, 0, 22, 32), QColor(tokens("obsidian")["bg"]))
        else:
            colors = tokens(theme)
            painter.fillPath(outline, QColor(colors["bg"]))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(colors["field"]))
            painter.drawRoundedRect(QRectF(6, 15, 32, 12), 3, 3)
            painter.setBrush(QColor(colors["accent"]))
            painter.drawRoundedRect(QRectF(6, 5, 14, 6), 3, 3)
        painter.setClipping(False)
        painter.strokePath(outline, QColor(128, 128, 128, 89))
        painter.end()
        return pixmap

    def __add_view(self) -> None:
        views = QWidget()
        views.setProperty("class", "column")
        row = QHBoxLayout(views)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(4)
        group = QButtonGroup(self)
        for key in ("text", "cards"):
            button = QPushButton(key)
            button.setObjectName("settingsViewQPushButton")
            button.setCheckable(True)
            button.setChecked(settings.get("view") == key)
            button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
            button.clicked.connect(lambda _, key=key: self.__change("view", key))
            group.addButton(button)
            row.addWidget(button)
        self.__add_row(
            "View", "Show each result as JSON or CSV text, or as a card of labelled rows.", views
        )

    def __color_links(self) -> None:
        # Stylesheets can't color the links of a label
        for label, text, url in self.link_labels:
            label.setText(f'<a href="{url}" style="color: {tokens()["accent"]}; text-decoration: none">{text}</a>')

    def __change(self, key: str, value: object) -> None:
        """
        Save a setting and apply it.

        :param key: The key of the setting.
        :param value: The new value.
        """
        settings.set(key, value)
        if key == "remember":
            self.app.save_output() if value else settings.delete_output()
        elif key == "theme":
            self.app.apply_settings()
            self.__color_links()
        elif key != "single_path":
            self.app.render_output()

    def __reset(self) -> None:
        """
        Reset on the second click, the first one asks to confirm.
        """
        if self.reset_button.property("confirm") == "true":
            settings.reset()
            self.app.clear_output()
            self.app.apply_settings()
            self.close()
            return
        self.__set_confirm(True)
        # The button as context cancels the timer if the modal is closed first
        QTimer.singleShot(4000, self.reset_button, lambda: self.__set_confirm(False))

    def __set_confirm(self, confirm: bool) -> None:
        self.reset_button.setText("Click again to reset" if confirm else "Reset")
        self.reset_button.setProperty("confirm", "true" if confirm else "false")
        self.reset_button.style().unpolish(self.reset_button)
        self.reset_button.style().polish(self.reset_button)
