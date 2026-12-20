#!/usr/bin/env python3

# Copyright © 2020-2026, Meheret Tesfaye Batu <meherett.batu@gmail.com>
#             2024-2026, Abenezer Lulseged Wube <itsm3abena@gmail.com>
#             2024-2026, Eyoel Tadesse <eyoel_tadesse@proton.me>
# Distributed under the MIT software license, see the accompanying
# file COPYING or https://opensource.org/license/mit

from typing import List, Optional

from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
    QScrollArea, QSizePolicy, QStackedWidget, QVBoxLayout, QWidget
)
from PySide6.QtCore import Qt

COLUMNS: int = 3
SPACING: int = 10
LABEL_HEIGHT: int = 16
LABEL_GAP: int = 5
MAX_SIZE: int = 16777215

PLACEHOLDERS: dict = {
    "Entropy": "e.g. 7f7f7f7f7f7f7f7f…",
    "Mnemonic": "e.g. abandon ability able about …",
    "Passphrase": "e.g. K7#pQ2v!Lm9$xZ",
    "Seed": "e.g. 5eb00bbddcf06908…",
    "XPrivate Key": "e.g. xprv9s21ZrQH143K…",
    "XPublic Key": "e.g. xpub661MyMwAqRbc…",
    "Wallet Import Format": "e.g. KwDiBf89QgGbjEhK…",
    "Private Key": "e.g. e8f32e723decf405…",
    "Public Key": "e.g. 0339a36013301597…",
    "Staking Public Key": "e.g. ca2c2d4e8f9a1b3c…",
    "Payment ID": "e.g. ad17dc6e…",
    "Spend Private Key": "e.g. 0e7e1d1c2b0bd37a…",
    "View Private key": "e.g. 7a6a1f0d8c1e2b43…",
    "Spend Public Key": "e.g. 3fb2c6d4a9e15b70…"
}


def make_field(label: str, widget: QWidget, optional: bool = False) -> QFrame:
    """
    Put a label above an input.

    :param label: The text of the label.
    :param widget: The input.
    :param optional: Whether to mark the input as optional.
    :return: The frame that holds both.
    """
    field = QFrame()
    layout = QVBoxLayout(field)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(LABEL_GAP)
    label_row = QHBoxLayout()
    label_row.setSpacing(6)
    label_row.addWidget(QLabel(label))
    if optional:
        label_row.addWidget(_optional_label())
    label_row.addStretch()
    layout.addLayout(label_row)
    layout.addWidget(widget)
    return field


def _optional_label() -> QLabel:
    label = QLabel("Optional")
    label.setProperty("class", "optional")
    return label


def field_of(widget: QWidget) -> QWidget:
    """
    Find the container that holds an input together with its label.

    :param widget: The input.
    :return: The container.
    """
    field = widget.parentWidget()
    while not isinstance(widget, QCheckBox) and not field.findChildren(QLabel):
        field = field.parentWidget()
    return field


def label_of(widget: QWidget) -> str:
    """
    Get the label text of an input.

    :param widget: The input.
    :return: The text of its label.
    """
    return field_of(widget).findChildren(QLabel)[0].text()


def take_contents(container: QWidget, fields: List[QWidget]) -> QVBoxLayout:
    """
    Take the given fields out of a container and replace what is left with an empty column.

    :param container: The container to empty.
    :param fields: The fields to keep, they need to be added to the new column.
    :return: The layout of the new column.
    """
    for field in fields:
        field.setParent(None)
    old = container.layout()
    while old.count():
        item = old.takeAt(0)
        if item.widget():
            item.widget().hide()
    column = QWidget(container)
    column.setProperty("class", "column")
    layout = QVBoxLayout(column)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(SPACING)
    old.setContentsMargins(0, 0, 0, 0)
    old.addWidget(column)
    return layout


def flexible(field: QWidget) -> QWidget:
    """
    Let the width of a field follow the layout instead of its contents.

    :param field: The field.
    :return: The same field.
    """
    for widget in [field, *field.findChildren(QFrame)]:
        if isinstance(widget, QLabel):  # Same height everywhere, so that the inputs of a row line up
            widget.setFixedHeight(LABEL_HEIGHT)
            if widget.parentWidget() is not field:
                widget.parentWidget().setFixedHeight(LABEL_HEIGHT)
            continue
        widget.setMinimumWidth(0)
        widget.setMaximumWidth(MAX_SIZE)
        if widget.layout():
            widget.layout().setContentsMargins(0, 0, 0, 0)
            if isinstance(widget.layout(), QVBoxLayout):
                widget.layout().setSpacing(LABEL_GAP)
    field.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
    return field


def add_grid(column: QVBoxLayout, fields: List[QWidget], spans: Optional[List[int]] = None) -> None:
    """
    Add fields to a column, in rows of three equal cells.

    :param column: The layout to add the grid to.
    :param fields: The fields.
    :param spans: How many cells each field takes, one by default.
    """
    grid = QGridLayout()
    grid.setSpacing(SPACING)
    for index in range(COLUMNS):
        grid.setColumnStretch(index, 1)
    cell = 0
    for field, span in zip(fields, spans or [1] * len(fields)):
        grid.addWidget(flexible(field), cell // COLUMNS, cell % COLUMNS, 1, span)
        cell += span
    column.addLayout(grid)


def arrange_source_page(page: QWidget) -> None:
    """
    Lay out a page of the source card: text inputs take a full row, the selects share rows below them.

    :param page: The page.
    """
    edits = page.findChildren(QLineEdit)
    selects = [field_of(widget) for widget in page.findChildren(QComboBox)]
    checks = [field_of(widget) for widget in page.findChildren(QCheckBox)]
    texts = [field_of(widget) for widget in edits]

    for edit, field in zip(edits, texts):
        label = field.findChildren(QLabel)[0]
        if "optional" in edit.placeholderText().lower():
            label.parentWidget().layout().insertWidget(1, _optional_label())
            label.parentWidget().layout().setSpacing(6)
        edit.setPlaceholderText(PLACEHOLDERS.get(label.text(), ""))

    column = take_contents(page, texts + selects + checks)
    for index, field in enumerate(texts):
        flexible(field)
        if index == 0 and checks:
            row = QHBoxLayout()
            row.setSpacing(SPACING)
            row.addWidget(field, 1)
            for check in checks:
                row.addWidget(check, 0, Qt.AlignmentFlag.AlignBottom)
            column.addLayout(row)
        else:
            column.addWidget(field)
    if selects:
        add_grid(column, selects)
    column.addStretch()


def arrange_derivation_page(page: QWidget) -> None:
    """
    Lay out a page of the derivation card. Read-only levels are left out, the path shows them.

    :param page: The page.
    """
    fields = []
    for widget in page.findChildren(QWidget):
        if isinstance(widget, (QLineEdit, QComboBox)):
            if not any(name in widget.objectName() for name in ("Purpose", "CoinType", "Ecc")):
                fields.append(field_of(widget))
    column = take_contents(page, fields)
    add_grid(column, fields, [2, 1] if page.objectName().startswith("custom") else None)
    column.addStretch()


def fit_current_page(stack: QStackedWidget) -> None:
    """
    Make a stack as high as its current page, instead of as high as its highest page.

    :param stack: The stack.
    """
    def fit(current: int) -> None:
        for index in range(stack.count()):
            stack.widget(index).setSizePolicy(
                QSizePolicy.Policy.Preferred,
                QSizePolicy.Policy.Preferred if index == current else QSizePolicy.Policy.Ignored
            )
        stack.updateGeometry()

    stack.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
    stack.currentChanged.connect(fit)
    fit(stack.currentIndex())


class FormScrollArea(QScrollArea):
    """
    A vertical scroll area whose contents keep their width when the scroll bar appears.
    """
    GUTTER: int = 15

    def __init__(self, contents: QWidget, parent: QWidget) -> None:
        """
        Initialize the FormScrollArea.

        :param contents: The widget to scroll.
        :param parent: The parent widget.
        """
        super().__init__(parent)
        self.setObjectName("formQScrollArea")
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setWidget(contents)
        self.verticalScrollBar().rangeChanged.connect(self.__keep_width)
        self.__keep_width(0, 0)

    def __keep_width(self, _: int, maximum: int) -> None:
        scroll_bar = self.verticalScrollBar().sizeHint().width() if maximum > 0 else 0
        self.widget().layout().setContentsMargins(self.GUTTER, 4, self.GUTTER - scroll_bar, 4)
