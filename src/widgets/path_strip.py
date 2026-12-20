#!/usr/bin/env python3

# Copyright © 2020-2026, Meheret Tesfaye Batu <meherett.batu@gmail.com>
#             2024-2026, Abenezer Lulseged Wube <itsm3abena@gmail.com>
#             2024-2026, Eyoel Tadesse <eyoel_tadesse@proton.me>
# Distributed under the MIT software license, see the accompanying
# file COPYING or https://opensource.org/license/mit

from typing import Callable, List, NamedTuple, Optional

from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget
)
from PySide6.QtCore import (
    QEvent, QObject, Qt
)
from PySide6.QtGui import QCursor, QPixmap

from src.utils import resolve_path


class PathLevel(NamedTuple):
    """
    One level of a derivation path.
    """
    text: str
    label: str
    editor: Optional[QWidget] = None  # The input that changes this level, None when it is fixed


class PathNode(QWidget):
    """
    A chip with a level of a path, its label, and a lock on its corner when it is hardened.
    """
    CHIP_HEIGHT: int = 32
    BADGE: int = 14

    def __init__(self, level: PathLevel, edit: Callable[[QWidget], None], parent: QWidget) -> None:
        """
        Initialize the PathNode.

        :param level: The level to show.
        :param edit: Called with the input of the level when the chip is clicked.
        :param parent: The parent widget.
        """
        super().__init__(parent)
        self.setProperty("class", "column")
        self.badge: Optional[QLabel] = None
        is_hardened = level.text.endswith("'")
        side = self.BADGE // 2 if is_hardened else 0
        layout = QVBoxLayout(self)
        layout.setContentsMargins(side, self.BADGE // 2, side, 0)
        layout.setSpacing(4)

        self.chip = QPushButton(level.text, self)
        self.chip.setObjectName("pathChipQPushButton")
        self.chip.setFixedHeight(self.CHIP_HEIGHT)
        self.chip.setProperty("range", "true" if "-" in level.text else "false")
        self.chip.setEnabled(level.editor is not None)
        if level.editor is not None:
            self.chip.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
            self.chip.setToolTip(f"Edit {level.label}")
            self.chip.clicked.connect(lambda: edit(level.editor))
        layout.addWidget(self.chip, 0, Qt.AlignmentFlag.AlignHCenter)

        label = QLabel(level.label, self)
        label.setObjectName("pathLabelQLabel")
        layout.addWidget(label, 0, Qt.AlignmentFlag.AlignHCenter)

        if is_hardened:
            self.badge = QLabel(self)
            self.badge.setObjectName("pathBadgeQLabel")
            self.badge.setFixedSize(self.BADGE, self.BADGE)
            self.badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.badge.setPixmap(QPixmap(resolve_path("src/ui/images/svg/lock.svg")))
            self.badge.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            self.chip.installEventFilter(self)

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        """
        Keep the lock on the corner of the chip.

        :param obj: The object being filtered.
        :param event: The event being filtered.
        :return: True if the event should be filtered out, False otherwise.
        """
        if event.type() in (QEvent.Type.Move, QEvent.Type.Resize):
            self.badge.move(self.chip.geometry().right() - self.BADGE // 2, 0)
        return super().eventFilter(obj, event)


class PathStrip(QFrame):
    """
    Shows a derivation path as a row of linked chips. A chip that can be edited leads to its input.
    """
    LINK: int = 14

    def __init__(self, edit: Callable[[QWidget], None], parent: Optional[QWidget] = None) -> None:
        """
        Initialize the PathStrip.

        :param edit: Called with the input of a chip that is clicked.
        :param parent: The parent widget.
        """
        super().__init__(parent)
        self.setObjectName("pathStripQFrame")
        self.edit = edit
        self.levels: List[PathLevel] = []
        self.rows = QVBoxLayout(self)
        self.rows.setContentsMargins(0, 2, 0, 4)
        self.rows.setSpacing(4)

    def set_levels(self, levels: List[PathLevel], width: int) -> None:
        """
        Show a path.

        :param levels: The levels of the path, without the root.
        :param width: The available width, longer paths continue on the next row.
        """
        if levels == self.levels:
            return
        self.levels = levels
        while self.rows.count():
            row = self.rows.takeAt(0).widget()
            row.hide()
            row.deleteLater()

        row, used = self.__add_row(), 0
        for index, level in enumerate([PathLevel("m", "Root"), *levels]):
            node = PathNode(level, self.edit, self)
            needed = node.sizeHint().width() + (self.LINK if index else 0)
            if used and used + needed > width:
                row.addStretch()
                row, used = self.__add_row(), 0
            if index:
                link = QFrame()
                link.setObjectName("pathLinkQFrame")
                link.setFixedSize(self.LINK, 1)
                link_column = QVBoxLayout()
                link_column.addSpacing(PathNode.BADGE // 2 + PathNode.CHIP_HEIGHT // 2)
                link_column.addWidget(link)
                link_column.addStretch()
                row.addLayout(link_column)
            row.addWidget(node, 0, Qt.AlignmentFlag.AlignTop)
            used += needed
        row.addStretch()

    def __add_row(self) -> QHBoxLayout:
        row = QWidget(self)
        row.setProperty("class", "column")
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addStretch()
        self.rows.addWidget(row)
        return layout
