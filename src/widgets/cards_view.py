#!/usr/bin/env python3

# Copyright © 2020-2026, Meheret Tesfaye Batu <meherett.batu@gmail.com>
#             2024-2026, Abenezer Lulseged Wube <itsm3abena@gmail.com>
#             2024-2026, Eyoel Tadesse <eyoel_tadesse@proton.me>
# Distributed under the MIT software license, see the accompanying
# file COPYING or https://opensource.org/license/mit


from typing import Optional

from PySide6.QtWidgets import (
    QPushButton, QTextEdit, QWidget
)
from PySide6.QtCore import (
    QEvent, QPoint, QTimer, Qt
)
from PySide6.QtGui import (
    QCursor, QTextFormat
)

from src.utils.clipboard import copy_to_clipboard


class CardsView(QTextEdit):
    """
    Shows results as cards, with a copy button on the card under the mouse.
    """
    COPY_TEXT: int = QTextFormat.Property.UserProperty  # On the frame format of a card, what it copies
    COPY_WIDTH: int = 72

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        """
        Initialize the CardsView.

        :param parent: The parent widget.
        """
        super().__init__(parent)
        self.copy_text: Optional[str] = None
        self.mouse: Optional[QPoint] = None

        self.copy_button = QPushButton("Copy", self.viewport())
        self.copy_button.setObjectName("cardCopyQPushButton")
        self.copy_button.setFixedSize(self.COPY_WIDTH, 24)
        self.copy_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.copy_button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.copy_button.clicked.connect(self.__copy)
        self.copy_button.hide()

        self.reset_timer = QTimer(self)
        self.reset_timer.setSingleShot(True)
        self.reset_timer.setInterval(1000)
        self.reset_timer.timeout.connect(lambda: self.copy_button.setText("Copy"))

        self.viewport().setMouseTracking(True)
        self.verticalScrollBar().valueChanged.connect(self.__place_button)
        self.textChanged.connect(self.copy_button.hide)

    def viewportEvent(self, event: QEvent) -> bool:
        """
        Follow the mouse with the copy button.

        :param event: The event of the viewport.
        :return: True if the event was handled, False otherwise.
        """
        if event.type() == QEvent.Type.MouseMove:
            self.mouse = event.position().toPoint()
            self.__place_button()
        elif event.type() in (QEvent.Type.Leave, QEvent.Type.Resize):
            self.mouse = None
            self.copy_button.hide()
        return super().viewportEvent(event)

    def __place_button(self) -> None:
        """
        Put the copy button on the corner of the card under the mouse.
        """
        if self.mouse is None:
            return
        frame, root = self.cursorForPosition(self.mouse).currentFrame(), self.document().rootFrame()
        while frame not in (None, root) and not frame.frameFormat().hasProperty(self.COPY_TEXT):
            frame = frame.parentFrame()
        if frame in (None, root):
            self.copy_button.hide()
            return

        rect = self.document().documentLayout().frameBoundingRect(frame).toRect()
        rect.translate(-self.horizontalScrollBar().value(), -self.verticalScrollBar().value())
        if not rect.contains(self.mouse):
            self.copy_button.hide()
            return
        copy_text = frame.frameFormat().property(self.COPY_TEXT)
        if copy_text != self.copy_text:
            self.copy_text = copy_text
            self.copy_button.setText("Copy")
        self.copy_button.move(rect.right() - self.COPY_WIDTH - 8, rect.top() + 8)
        self.copy_button.show()

    def __copy(self) -> None:
        copy_to_clipboard(self.copy_text)
        self.copy_button.setText("Copied")
        self.reset_timer.start()
