#!/usr/bin/env python3

# Copyright © 2020-2026, Meheret Tesfaye Batu <meherett.batu@gmail.com>
#             2024-2026, Abenezer Lulseged Wube <itsm3abena@gmail.com>
#             2024-2026, Eyoel Tadesse <eyoel_tadesse@proton.me>
# Distributed under the MIT software license, see the accompanying
# file COPYING or https://opensource.org/license/mit

from typing import Optional

from PySide6.QtWidgets import (
    QFrame, QGroupBox, QHBoxLayout, QLabel
)
from PySide6.QtCore import (
    QEvent, Qt
)


class CardHeader(QFrame):
    """
    A header with an optional step number and subtitle, drawn at the top of a group box card.
    """
    MARGIN: int = 16
    TOP: int = 14
    HEIGHT: int = 22
    GAP: int = 10

    def __init__(
        self, card: QGroupBox, title: str, step: Optional[int] = None, subtitle: str = ""
    ) -> None:
        """
        Initialize the CardHeader and make room for it in the card.

        :param card: The group box to put the header in.
        :param title: The title of the card.
        :param step: The step number of the card.
        :param subtitle: The text next to the title.
        """
        super().__init__(card)
        self.card = card
        card.setTitle("")
        card.layout().setContentsMargins(
            self.MARGIN, self.TOP + self.HEIGHT + self.GAP, self.MARGIN, self.MARGIN
        )

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        if step is not None:
            self.step_label = QLabel(str(step), self)
            self.step_label.setObjectName("cardHeaderStepQLabel")
            self.step_label.setFixedSize(self.HEIGHT, self.HEIGHT)
            self.step_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(self.step_label)

        title_label = QLabel(title, self)
        title_label.setObjectName("cardHeaderTitleQLabel")
        layout.addWidget(title_label)

        self.subtitle_label = QLabel(subtitle, self)
        self.subtitle_label.setObjectName("cardHeaderSubtitleQLabel")
        layout.addWidget(self.subtitle_label)
        layout.addStretch()

        card.installEventFilter(self)
        self.__re_adjust()

    def set_step(self, step: int) -> None:
        """
        Change the step number, for a card that has one.

        :param step: The new step number.
        """
        self.step_label.setText(str(step))

    def set_subtitle(self, subtitle: str) -> None:
        """
        Change the text next to the title.

        :param subtitle: The new subtitle.
        """
        self.subtitle_label.setText(subtitle)

    def __re_adjust(self) -> None:
        """
        Fit the header to the width of the card.
        """
        contents = self.card.contentsRect()  # Inside the border of the card
        self.setGeometry(
            contents.x() + self.MARGIN, contents.y() + self.TOP,
            contents.width() - 2 * self.MARGIN, self.HEIGHT
        )

    def eventFilter(self, obj: QGroupBox, event: QEvent) -> bool:
        """
        Follow the size of the card.

        :param obj: The object being filtered.
        :param event: The event being filtered.
        :return: True if the event should be filtered out, False otherwise.
        """
        if event.type() == QEvent.Type.Resize:
            self.__re_adjust()
        return super().eventFilter(obj, event)
