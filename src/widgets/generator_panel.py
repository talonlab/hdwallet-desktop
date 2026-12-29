#!/usr/bin/env python3

# Copyright © 2020-2026, Meheret Tesfaye Batu <meherett.batu@gmail.com>
#             2024-2026, Abenezer Lulseged Wube <itsm3abena@gmail.com>
#             2024-2026, Eyoel Tadesse <eyoel_tadesse@proton.me>
# Distributed under the MIT software license, see the accompanying
# file COPYING or https://opensource.org/license/mit

from typing import Callable, Optional

from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QVBoxLayout, QWidget
)
from PySide6.QtCore import (
    QEvent, QObject, QRegularExpression, QSize, Qt
)
from PySide6.QtGui import (
    QCursor, QRegularExpressionValidator
)

from hdwallet.entropies import ENTROPIES
from hdwallet.mnemonics import MNEMONICS

from src.generate import (
    entropy_client, generate_entropy, generate_mnemonic, generate_passphrase, generate_seed
)
from src.ui.theme import set_image
from src.utils import (
    normalized_mnemonic_types, update_border_class
)
from src.widgets.form_layout import (
    PLACEHOLDERS, field_of, flexible, label_of, make_field
)

SHARES_PLACEHOLDER: str = "SLIP39 shares, separated by commas"
LEGACY_TOOLTIP: str = "Only for Electrum-V2 mnemonics made with hdwallet v3.7.1 or earlier"


class InputAction(QPushButton):
    """
    A text button inside the right end of a line edit.
    """
    MARGIN: int = 4

    def __init__(self, text: str, line_edit: QLineEdit) -> None:
        """
        Initialize the InputAction.

        :param text: The text of the button.
        :param line_edit: The line edit to put the button in.
        """
        super().__init__(text, line_edit)
        self.line_edit = line_edit
        self.setObjectName("inputActionQPushButton")
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        line_edit.installEventFilter(self)

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        """
        Follow the size of the line edit.

        :param obj: The object being filtered.
        :param event: The event being filtered.
        :return: True if the event should be filtered out, False otherwise.
        """
        if event.type() in (QEvent.Type.Resize, QEvent.Type.Show):
            self.__place()
        return super().eventFilter(obj, event)

    def changeEvent(self, event: QEvent) -> None:
        """
        Follow the font of the theme.

        :param event: The change event.
        """
        super().changeEvent(event)
        if event.type() in (QEvent.Type.StyleChange, QEvent.Type.FontChange):
            self.__place()

    def __place(self) -> None:
        width = self.sizeHint().width()
        self.setGeometry(
            self.line_edit.width() - width - self.MARGIN, self.MARGIN,
            width, self.line_edit.height() - 2 * self.MARGIN
        )
        self.line_edit.setTextMargins(0, 0, width, 0)


class GeneratorPanel(QFrame):
    """
    Options to generate the value of a source input, opened below that input.
    """
    def __init__(
        self, kind: str, target: QLineEdit, page: QWidget, report_error: Callable[[str], None]
    ) -> None:
        """
        Initialize the GeneratorPanel.

        :param kind: What to generate: "Entropy", "Mnemonic", "Seed" or "Passphrase".
        :param target: The line edit that gets the generated value.
        :param page: The source page of the line edit, its selects provide the client.
        :param report_error: Called with the message when generating fails.
        """
        super().__init__()
        self.kind = kind
        self.target = target
        self.page = page
        self.report_error = report_error
        self.client_select = self.__page_select("ClientQComboBox")
        self.setObjectName("generatorQFrame")

        column = QVBoxLayout(self)
        column.setContentsMargins(12, 10, 12, 12)
        column.setSpacing(10)

        head = QHBoxLayout()
        head.setSpacing(8)
        title = QLabel(kind)
        title.setObjectName("generatorTitleQLabel")
        self.client_label = QLabel("Random")
        self.client_label.setObjectName("cardHeaderSubtitleQLabel")
        close_button = QPushButton()
        close_button.setObjectName("generatorCloseQPushButton")
        set_image(close_button, "close-muted")
        close_button.setIconSize(QSize(14, 14))
        close_button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        close_button.setToolTip("Close")
        close_button.clicked.connect(self.hide)
        head.addWidget(title)
        head.addWidget(self.client_label)
        head.addStretch()
        head.addWidget(close_button)
        column.addLayout(head)

        self.row = QHBoxLayout()
        self.row.setSpacing(10)
        column.addLayout(self.row)
        getattr(self, f"_setup_{kind.lower()}")()

        generate_button = QPushButton("Generate")
        generate_button.setProperty("class", "primary")
        generate_button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        generate_button.clicked.connect(self.generate)
        self.row.addWidget(generate_button, 0, Qt.AlignmentFlag.AlignBottom)

        if self.client_select is not None and kind != "Passphrase":
            self.client_select.currentTextChanged.connect(self.__client_changed)
            self.__client_changed()
        self.hide()

    @property
    def client(self) -> str:
        """
        The client that is selected on the source page.
        """
        return self.client_select.currentText()

    def __page_select(self, suffix: str) -> Optional[QComboBox]:
        for select in self.page.findChildren(QComboBox):
            if select.objectName().endswith(suffix):
                return select
        return None

    def __add(self, label: str, widget: QWidget, stretch: int = 1, optional: bool = False) -> QFrame:
        field = flexible(make_field(label, widget, optional))
        self.row.addWidget(field, stretch, Qt.AlignmentFlag.AlignBottom)
        return field

    def _setup_entropy(self) -> None:
        self.strength = QComboBox()
        self.__add("Strength", self.strength)

    def _setup_mnemonic(self) -> None:
        self.source = QComboBox()
        self.source.addItems(["Words", "Entropy"])
        self.words = QComboBox()
        self.entropy = QLineEdit()
        self.entropy.setPlaceholderText(PLACEHOLDERS["Entropy"])
        self.language = QComboBox()
        self.mnemonic_type = QComboBox()
        self.mnemonic_type.addItems(normalized_mnemonic_types())

        self.__add("From", self.source)
        words_field = self.__add("Words", self.words)
        entropy_field = self.__add("Entropy", self.entropy, 2)
        self.type_field = self.__add("Type", self.mnemonic_type)
        self.language_field = self.__add("Language", self.language)
        self.groups = QLineEdit("1/1")
        self.groups.setToolTip("Needed/total shares, e.g. 2/3. Separate several groups with commas, e.g. 2/3,3/5")
        self.group_threshold = QLineEdit("1")
        self.group_threshold.setToolTip("How many of the groups are needed to recover the wallet")
        self.group_threshold.setValidator(QRegularExpressionValidator(QRegularExpression(r"^[1-9]\d?$")))
        self.slip39_fields = [
            self.__add("Shares", self.groups), self.__add("Groups needed", self.group_threshold)
        ]

        def source_changed(source: str) -> None:
            words_field.setVisible(source == "Words")
            entropy_field.setVisible(source == "Entropy")

        self.source.currentTextChanged.connect(source_changed)
        source_changed(self.source.currentText())

    def _setup_seed(self) -> None:
        self.mnemonic = QLineEdit()
        self.mnemonic.setPlaceholderText(PLACEHOLDERS["Mnemonic"])
        self.passphrase = QLineEdit()
        self.passphrase.setPlaceholderText(PLACEHOLDERS["Passphrase"])
        self.mnemonic_type = QComboBox()
        self.mnemonic_type.addItems(normalized_mnemonic_types())

        self.__add("Mnemonic", self.mnemonic, 3)
        self.type_field = self.__add("Type", self.mnemonic_type, 2)
        self.passphrase_field = self.__add("Passphrase", self.passphrase, 3, optional=True)
        self.legacy = QCheckBox("Legacy")
        self.legacy.setObjectName("generatorLegacyQCheckBox")
        self.legacy.setToolTip(LEGACY_TOOLTIP)
        self.row.addWidget(self.legacy, 0, Qt.AlignmentFlag.AlignBottom)

    def _setup_passphrase(self) -> None:
        self.checks = {}
        grid = QGridLayout()
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(8)
        for index, name in enumerate(("Upper case", "Numbers", "Lower case", "Symbols")):
            check = QCheckBox(name)
            check.setChecked(name != "Symbols")
            grid.addWidget(check, index // 2, index % 2)
            self.checks[name] = check
        self.row.addLayout(grid)

        self.length = QLineEdit("12")
        self.length.setValidator(QRegularExpressionValidator(QRegularExpression(r"^[1-9]\d{0,2}$")))
        self.__add("Length", self.length)

    def __client_changed(self, _: str = "") -> None:
        client = self.client
        if not client:
            return
        self.client_label.setText(client if self.kind == "Seed" else entropy_client(client))
        if self.kind == "Entropy":
            self.strength.clear()
            self.strength.addItems([str(strength) for strength in ENTROPIES.entropy(entropy_client(client)).strengths])
        elif self.kind == "Mnemonic":
            mnemonic = MNEMONICS.mnemonic(entropy_client(client))
            self.words.clear()
            self.words.addItems([str(words) for words in mnemonic.words_list])
            self.language.clear()
            self.language.addItems([language.title() for language in mnemonic.languages])
            self.language.setCurrentText("English")
            self.type_field.setVisible(client == "Electrum-V2")
            self.language_field.setVisible(client != "SLIP39")
            for field in self.slip39_fields:
                field.setVisible(client == "SLIP39")
            self.target.setPlaceholderText(SHARES_PLACEHOLDER if client == "SLIP39" else PLACEHOLDERS["Mnemonic"])
        elif self.kind == "Seed":
            self.mnemonic.setPlaceholderText(SHARES_PLACEHOLDER if client == "SLIP39" else PLACEHOLDERS["Mnemonic"])
            self.type_field.setVisible(client == "Electrum-V2")
            self.legacy.setVisible(client == "Electrum-V2")
            self.passphrase_field.setVisible(client in ("BIP39", "Cardano", "Electrum-V2", "SLIP39"))

    def generate(self) -> None:
        """
        Generate the value, put it in the line edit and close the panel.
        """
        try:
            value = self.__generate()
        except Exception as error:
            update_border_class(self, "hdwError")
            self.report_error(str(error))
            return
        update_border_class(self, "")
        self.target.setText(value.replace("\n", ", "))  # SLIP39 shares are one per line
        self.target.setCursorPosition(0)
        self.hide()

    def __generate(self) -> str:
        if self.kind == "Entropy":
            return generate_entropy(self.client, int(self.strength.currentText()))

        if self.kind == "Mnemonic":
            is_electrum_v2 = self.client == "Electrum-V2"
            is_slip39 = self.client == "SLIP39"
            from_words = self.source.currentText() == "Words"
            mnemonic = generate_mnemonic(
                client=self.client,
                language=self.language.currentText().lower(),
                words=int(self.words.currentText()) if from_words else None,
                entropy=None if from_words else self.entropy.text().strip(),
                mnemonic_type=self.mnemonic_type.currentText().lower() if is_electrum_v2 else None,
                groups=self.groups.text() if is_slip39 else None,
                group_threshold=int(self.group_threshold.text() or 0)
            )
            if is_electrum_v2:  # The wallet only accepts the mnemonic as the type it was generated for
                self.__page_select("MnemonicTypeQComboBox").setCurrentText(self.mnemonic_type.currentText())
                for check in self.page.findChildren(QCheckBox):
                    if check.objectName().endswith("LegacyQCheckBox"):  # New mnemonics are never legacy ones
                        check.setChecked(False)
            return mnemonic

        if self.kind == "Seed":
            cardano_type = self.__page_select("CardanoTypeQComboBox")
            return generate_seed(
                client=self.client,
                mnemonic=self.mnemonic.text().strip(),
                passphrase=self.passphrase.text(),
                cardano_type=cardano_type.currentText().lower() if cardano_type else None,
                mnemonic_type=self.mnemonic_type.currentText().lower(),
                legacy=self.legacy.isChecked()
            )

        if not self.length.text():
            raise ValueError("Length is required")
        return generate_passphrase(
            length=int(self.length.text()),
            upper=self.checks["Upper case"].isChecked(),
            lower=self.checks["Lower case"].isChecked(),
            numbers=self.checks["Numbers"].isChecked(),
            symbols=self.checks["Symbols"].isChecked()
        )


def add_generators(page: QWidget, report_error: Callable[[str], None]) -> None:
    """
    Add a generate button, with its options, to the inputs of a source page that can be generated.

    :param page: The source page, after it is laid out.
    :param report_error: Called with the message when generating fails.
    """
    panels = []

    def toggle(panel: GeneratorPanel) -> None:
        is_open = panel.isVisible()
        for other in panels:
            other.hide()
        panel.setVisible(not is_open)

    for line_edit in page.findChildren(QLineEdit):
        kind = label_of(line_edit)
        if kind not in ("Entropy", "Mnemonic", "Seed", "Passphrase") or "BIP38" in line_edit.objectName():
            continue
        panel = GeneratorPanel(kind, line_edit, page, report_error)
        field = field_of(line_edit)
        column = field.parentWidget().layout()
        column.insertWidget(column.indexOf(field) + 1, panel)
        panels.append(panel)
        action = InputAction("Generate", line_edit)
        action.clicked.connect(lambda _=False, panel=panel: toggle(panel))
