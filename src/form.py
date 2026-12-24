#!/usr/bin/env python3

# Copyright © 2020-2026, Meheret Tesfaye Batu <meherett.batu@gmail.com>
#             2024-2026, Abenezer Lulseged Wube <itsm3abena@gmail.com>
#             2024-2026, Eyoel Tadesse <eyoel_tadesse@proton.me>
# Distributed under the MIT software license, see the accompanying
# file COPYING or https://opensource.org/license/mit

from typing import List

from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFrame, QHBoxLayout, QLineEdit, QPushButton, QSizePolicy, QStackedWidget, QVBoxLayout, QWidget
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QCursor

from hdwallet.cryptocurrencies import CRYPTOCURRENCIES
from hdwallet.derivations import HDWDerivation
from hdwallet.eccs import ECCS

from src.dumps import Dumps
from src.widgets.card_header import CardHeader
from src.widgets.form_layout import (
    FormScrollArea, add_grid, arrange_derivation_page, arrange_source_page,
    field_of, fit_current_page, flexible, make_field, take_contents
)
from src.widgets.generator_panel import LEGACY_TOOLTIP, add_generators
from src.widgets.path_strip import PathLevel, PathStrip


class Form:
    """
    The form of the main window, laid out like https://hdwallet.online: the scope, source,
    derivation and output cards as consecutive steps, with the derivation path between them.
    """
    DEFAULT_ECC: str = "SLIP10-Secp256k1"
    PATH_WIDTH: int = 660
    CHANGE_INDEXES: dict = {
        "External": "0", "Internal": "1", "Staking": "2"
    }

    def __init__(self, app) -> None:
        """
        Lay out the form.

        :param app: The main window.
        """
        self.app = app
        self.ui = app.ui
        self.__add_legacy_checks()
        self.__add_lnurl_auth()
        self.source_stacks: List[QStackedWidget] = [
            self.ui.bipQStackedWidget,
            self.ui.cardanoQStackedWidget,
            self.ui.electrumV1QStackedWidget,
            self.ui.electrumV2QStackedWidget,
            self.ui.moneroQStackedWidget
        ]
        self.derivation_tabs = [
            self.ui.customTabQPushButton, self.ui.bip44TabQPushButton, self.ui.bip49TabQPushButton,
            self.ui.bip84TabQPushButton, self.ui.bip86TabQPushButton, self.ui.cip1852TabQPushButton,
            self.ui.electrumTabQPushButton, self.ui.moneroTabQPushButton, self.ui.hdwTabQPushButton,
            self.ui.lnurlAuthTabQPushButton
        ]
        # These only apply to some selections, they are left out when they are disabled
        self.conditional_fields = [
            self.ui.bipFromWIFBIP38PassphraseContainerQFrame,
            self.ui.electrumV1FromWIFBIP38PassphraseContainerQFrame,
            self.ui.bipFromPrivateKeySemanticsQFrame,
            self.ui.bipFromPublicKeySemanticsQFrame,
            self.ui.bipFromWIFSemanticsQFrame
        ]
        self.refresh_timer = QTimer(app)
        self.refresh_timer.setSingleShot(True)
        self.refresh_timer.timeout.connect(self.refresh)

        self.__setup_scope()
        self.__setup_source()
        self.__setup_derivation()
        self.__setup_output()
        self.__setup_page()

    def __add_legacy_checks(self) -> None:
        """
        Add the option to open Electrum-V2 wallets that were made with hdwallet v3.7.1 and earlier.
        """
        for source in ("Entropy", "Mnemonic"):
            page = getattr(self.ui, f"electrumV2From{source}QStackedWidget")
            container = QFrame(page)
            layout = QVBoxLayout(container)
            layout.setContentsMargins(0, 0, 0, 0)
            check = QCheckBox("Legacy", container)
            check.setObjectName(f"electrumV2From{source}LegacyQCheckBox")
            check.setToolTip(LEGACY_TOOLTIP)
            layout.addWidget(check)
            page.layout().addWidget(container)
            setattr(self.ui, check.objectName(), check)

    def __add_lnurl_auth(self) -> None:
        """
        Add the LNURL-Auth derivation, its tab and its page.
        """
        tab = QPushButton("LNURL-Auth", self.ui.derivationTabButtonsContainerQFrame)
        tab.setObjectName("lnurlAuthTabQPushButton")
        tab.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        tabs = self.ui.derivationTabButtonsContainerQFrameHLayout
        tabs.insertWidget(tabs.indexOf(self.ui.hdwTabQPushButton) + 1, tab)

        domain = QLineEdit()
        domain.setObjectName("lnurlAuthDomainQLineEdit")
        domain.setPlaceholderText("e.g. site.com")
        page = QWidget()
        page.setObjectName("lnurlAuthQStackedWidgetPage")
        QVBoxLayout(page).addWidget(make_field("Domain", domain))
        self.ui.derivationsQStackedWidget.addWidget(page)

        self.ui.lnurlAuthTabQPushButton = tab
        self.ui.lnurlAuthDomainQLineEdit = domain

    def __setup_scope(self) -> None:
        card = self.ui.dumpsHDFromCryptocurrencyAndNetworkContainerQGroupBox
        self.ecc = QComboBox()
        self.ecc.addItems(ECCS.names())
        fields = [
            field_of(select) for select in (
                self.ui.dumpsCryptocurrencyQComboBox, self.ui.dumpsNetworkQComboBox,
                self.ui.dumpsHdQComboBox, self.ui.dumpsFromQComboBox
            )
        ]
        add_grid(take_contents(card, fields), [make_field("ECC", self.ecc), *fields])
        CardHeader(card, "Scope", 1, "Cryptocurrency")

    def __setup_source(self) -> None:
        for stack in self.source_stacks:
            for index in range(stack.count()):
                page = stack.widget(index)
                arrange_source_page(page)
                add_generators(page, lambda message: self.app.println(f"ERROR: {message}"))
            fit_current_page(stack)
        fit_current_page(self.ui.hdQStackedWidget)
        self.source_header = CardHeader(self.ui.dumpsStackQGroupBox, "Source", 2)

    def __setup_derivation(self) -> None:
        stack = self.ui.derivationsQStackedWidget
        self.ui.customClientQLabel.setText("Preset")
        self.ui.customPathQLineEdit.setText(Dumps.DEFAULT_CUSTOM_PATH)
        self.ui.derivationQGroupBox.layout().setSpacing(12)
        for index in range(stack.count()):
            arrange_derivation_page(stack.widget(index))
        fit_current_page(stack)
        self.ui.derivationTabButtonsContainerQFrameHLayout.setSpacing(2)
        self.derivation_header = CardHeader(self.ui.derivationQGroupBox, "Derivation", 3)
        self.path = PathStrip(self.__edit_level)

    def __setup_output(self) -> None:
        card = self.ui.dumpsFormatKeysContainerQGroupBox
        format_field = flexible(self.ui.dumpsformatQFrame)
        keys_field = flexible(field_of(self.ui.dumpsExcludeOrIncludeQLineEdit))
        buttons = [self.ui.dumpsGenerateQPushButton, self.ui.dumpsSaveAndGenerateQPushButton]
        column = take_contents(card, [format_field, keys_field, *buttons])

        row = QHBoxLayout()
        row.setSpacing(10)
        format_field.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        format_field.setFixedWidth(120)
        row.addWidget(format_field)
        row.addWidget(keys_field, 1)
        column.addLayout(row)

        actions = QHBoxLayout()
        actions.setSpacing(10)
        actions.addStretch()
        for button in buttons:
            actions.addWidget(button)
        column.addLayout(actions)
        self.output_header = CardHeader(card, "Output", 4, "Format")

    def __setup_page(self) -> None:
        page = self.ui.dumpsPageQStackedWidgetVLayout
        page.setSpacing(12)
        page.insertWidget(page.indexOf(self.ui.derivationQGroupBox), self.path)

        main = self.ui.hdwalletMainQFrameVLayout
        stack = self.ui.hdwalletQStackedWidget
        stack.removeWidget(self.ui.dumpsPageQStackedWidget)
        self.scroll_area = FormScrollArea(self.ui.dumpsPageQStackedWidget, self.ui.hdwalletMainQFrame)
        main.replaceWidget(stack, self.scroll_area)
        stack.hide()
        main.removeItem(self.ui.hdwalletMainQFrameVSpacer)
        main.setStretchFactor(self.scroll_area, 1)
        main.setContentsMargins(0, 0, 0, 0)
        self.ui.footerContainerQFrameHLayout.setContentsMargins(15, 12, 15, 15)

    def connect_signals(self) -> None:
        """
        Follow the selections. To be called when the selects are filled.
        """
        self.ecc.setCurrentText(self.DEFAULT_ECC)
        self.ecc.currentTextChanged.connect(self.__ecc_changed)
        self.__ecc_changed(self.ecc.currentText())

        for select in (self.ui.dumpsHdQComboBox, self.ui.dumpsFromQComboBox):
            select.currentTextChanged.connect(self.schedule_refresh)
        for check in (
            self.ui.bipFromWIFBIP38PassphraseQCheckBox, self.ui.electrumV1FromWIFBIP38PassphraseQCheckBox
        ):
            check.toggled.connect(self.schedule_refresh)
        stack = self.ui.derivationsQStackedWidget
        stack.currentChanged.connect(self.schedule_refresh)
        for line_edit in stack.findChildren(QLineEdit):
            line_edit.textChanged.connect(self.schedule_refresh)
        for select in stack.findChildren(QComboBox):
            select.currentTextChanged.connect(self.schedule_refresh)
        self.refresh()

    def __ecc_changed(self, ecc: str) -> None:
        """
        Only offer the cryptocurrencies of the selected elliptic curve.
        """
        select = self.ui.dumpsCryptocurrencyQComboBox
        current = select.currentText()
        names = [name for name in CRYPTOCURRENCIES.names() if CRYPTOCURRENCIES.cryptocurrency(name).ECC.NAME == ecc]
        select.blockSignals(True)
        select.clear()
        select.addItems(names)
        select.setCurrentIndex(-1)
        select.blockSignals(False)
        select.setCurrentText(current if current in names else names[0])

    def schedule_refresh(self, *_) -> None:
        """
        Refresh once all the handlers of the current change are done.
        """
        self.refresh_timer.start(0)

    def refresh(self) -> None:
        """
        Show what applies to the current selection, and the derivation path.
        """
        card = self.ui.derivationQGroupBox
        is_derivable = card.isEnabled()
        card.setVisible(is_derivable)
        self.path.setVisible(is_derivable)
        self.output_header.set_step(4 if is_derivable else 3)
        self.source_header.set_subtitle(self.ui.dumpsFromQComboBox.currentText())

        for field in self.conditional_fields:
            field.setVisible(field.isEnabled())

        allowed = 0
        for tab in self.derivation_tabs:
            is_allowed = tab.isEnabledTo(card)
            tab.setVisible(is_allowed)
            allowed += is_allowed
            if tab.property("Active") == "true":
                self.derivation_header.set_subtitle(tab.text())
        self.ui.derivationTabButtonsContainerQFrame.setVisible(allowed > 1)

        if is_derivable:
            self.path.set_levels(self.__path_levels(), self.PATH_WIDTH)

    def __path_levels(self) -> List[PathLevel]:
        """
        Describe the derivation path of the current derivation page.
        """
        ui = self.ui
        page = ui.derivationsQStackedWidget.currentWidget().objectName()
        name = page.removesuffix("QStackedWidgetPage")

        def level(line_edit: QLineEdit, label: str, hardened: bool = False) -> PathLevel:
            return PathLevel(line_edit.text() + ("'" if hardened else ""), label, line_edit)

        if name == "custom":
            editor = ui.customPathQLineEdit
            parts = [part for part in editor.text().strip().split("/") if part not in ("", "m")]
            return [
                PathLevel(part, f"Level {index}", editor if editor.isEnabled() else None)
                for index, part in enumerate(parts, 1)
            ]
        if name == "electrum":
            return [level(ui.electrumChangeQLineEdit, "Change"), level(ui.electrumAddressQLineEdit, "Address")]
        if name == "monero":
            return [level(ui.moneroMinorQLineEdit, "Minor"), level(ui.moneroMajorQLineEdit, "Major")]
        if name == "hdw":
            ecc_index = HDWDerivation(account=0, ecc=ui.hdwEccQLineEdit.text(), address=0).path().split("/")[2]
            return [
                level(ui.hdwAccountQLineEdit, "Account", hardened=True),
                PathLevel(ecc_index, "ECC"),
                level(ui.hdwAddressQLineEdit, "Address")
            ]

        if name == "lnurlAuth":  # The other levels are derived from the private key and the domain
            return [
                PathLevel("138'", "Purpose"),
                level(ui.lnurlAuthDomainQLineEdit, "Domain") if ui.lnurlAuthDomainQLineEdit.text()
                else PathLevel("…", "Domain", ui.lnurlAuthDomainQLineEdit)
            ]

        change = getattr(ui, f"{name}ChangeQComboBox")
        return [
            PathLevel(getattr(ui, f"{name}PurposeQLineEdit").text() + "'", "Purpose"),
            PathLevel(getattr(ui, f"{name}CoinTypeQLineEdit").text() + "'", "Coin"),
            level(getattr(ui, f"{name}AccountQLineEdit"), "Account", hardened=True),
            PathLevel(
                self.CHANGE_INDEXES[change.currentText()], "Role" if name == "cip1852" else "Change", change
            ),
            level(getattr(ui, f"{name}AddressQLineEdit"), "Address")
        ]

    def __edit_level(self, editor: QWidget) -> None:
        """
        Go to the input of a path level.
        """
        self.scroll_area.ensureWidgetVisible(editor)
        editor.setFocus()
        if isinstance(editor, QLineEdit):
            editor.selectAll()
        elif isinstance(editor, QComboBox):
            editor.showPopup()
