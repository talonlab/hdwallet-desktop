#!/usr/bin/env python3

# Copyright © 2020-2024, Meheret Tesfaye Batu <meherett.batu@gmail.com>
#             2024, Abenezer Lulseged Wube <itsm3abena@gmail.com>
#             2024, Eyoel Tadesse <eyoel_tadesse@proton.me>
# Distributed under the MIT software license, see the accompanying
# file COPYING or https://opensource.org/license/mit
import os

from PySide6.QtWidgets import (
    QWidget, QFrame, QHBoxLayout, QVBoxLayout, QLabel, QPushButton
)
from PySide6.QtCore import (
    Qt, QSize, QTimer
)
from PySide6.QtGui import (
    QIcon, QCursor, QPixmap
)

from src.widgets.modal import Modal
from src.ui.ui_donations import Ui_Form
from src.addresses import crypto_addresses
from src.utils import resolve_path
from src.utils.clipboard import copy_to_clipboard


class Donation(Modal):
    """
    Donation modal implementation
    """
    def __init__(self, parent, parent_frame) -> None:
        """
        Initialize the Donation frame.
        """
        super(Donation, self).__init__(parent, parent_frame)
        self.ui: Optional[Ui_Form] = None
        self.width: int = 560
        self.height: int = 470

    def create_card(self, crypto: dict) -> QFrame:
        """
        Create a card with the QR code, name, address and coins of a donation address.

        :param crypto: An item of crypto_addresses.
        :return: The card.
        """
        card = QFrame()
        card.setObjectName("donationCardQFrame")
        card_layout = QHBoxLayout(card)
        card_layout.setContentsMargins(12, 12, 12, 12)
        card_layout.setSpacing(16)

        qr_label = QLabel()
        qr_label.setObjectName("donationCardQRCodeQLabel")
        qr_label.setFixedSize(132, 132)
        qr_label.setAlignment(Qt.AlignCenter)
        ratio = self.devicePixelRatioF()
        pixmap = QPixmap(resolve_path(crypto["qr_code"])).scaled(
            round(122 * ratio), round(122 * ratio), Qt.KeepAspectRatio, Qt.SmoothTransformation
        )
        pixmap.setDevicePixelRatio(ratio)
        qr_label.setPixmap(pixmap)
        card_layout.addWidget(qr_label)

        details_layout = QVBoxLayout()
        details_layout.setSpacing(8)
        details_layout.addStretch()
        for name, text in (
            ("donationCardNameQLabel", crypto["cryptocurrency"]),
            ("donationCardAddressQLabel", crypto["address"]),
            ("donationCardSymbolQLabel", crypto["symbol"])
        ):
            label = QLabel()
            label.setObjectName(name)
            label.setTextFormat(Qt.PlainText)
            label.setText(text)
            details_layout.addWidget(label)

        copy_button = QPushButton("Copy")
        copy_button.setObjectName("donationCardCopyQPushButton")
        copy_button.setFixedWidth(75)
        copy_button.setCursor(QCursor(Qt.PointingHandCursor))
        copy_button.clicked.connect(lambda: self.copy_address(copy_button, crypto["address"]))
        details_layout.addWidget(copy_button, 0, Qt.AlignLeft)
        details_layout.addStretch()
        card_layout.addLayout(details_layout, 1)
        return card

    def copy_address(self, button: QPushButton, address: str) -> None:
        """
        Copy the address to clipboard, change button text to 'Copied' for 1 second, and then revert.

        :param button: The copy button that was clicked.
        :param address: The address to copy.
        """
        copy_to_clipboard(text=address, frame=self)

        button.setText("Copied")
        button.setEnabled(False)

        def reset() -> None:
            button.setText("Copy")
            button.setEnabled(True)

        # The button as context cancels the reset if the modal is closed first
        QTimer.singleShot(1000, button, reset)

    @staticmethod
    def show_donation_modal(main_window: QWidget, parent_frame: QWidget) -> None:
        """
        Display the donation frame within the given main window.

        :param main_window: The main application window.
        :param parent_frame: Modal parent frame
        """
        frame: Donation = Donation(parent=main_window, parent_frame=parent_frame)

        main_widget = QWidget()
        main_widget.setContentsMargins(0, 0, 0, 0)
        donation_ui = Ui_Form()
        donation_ui.setupUi(main_widget)
        frame.ui = donation_ui

        close_icon = QIcon(resolve_path("src/ui/images/svg/close.svg"))

        frame.close_button = QPushButton(None)
        frame.close_button.setIcon(close_icon)
        frame.close_button.setIconSize(QSize(12, 12))
        frame.close_button.clicked.connect(frame.close)
        frame.close_button.setCursor(QCursor(Qt.PointingHandCursor))
        donation_ui.closeModalButtonQFrame.layout().addWidget(frame.close_button)

        for crypto in crypto_addresses:
            donation_ui.donationsCardsQFrame.layout().addWidget(frame.create_card(crypto))

        donation_ui.donationsCaptionQLabel.setTextFormat(Qt.RichText)
        donation_ui.donationsCaptionQLabel.setText(
            """Your donation empowers our core team to continue our work and grow. Every contribution counts—thank you for your support!"""
        )

        donation_ui.donationsCaptionQLabel.setWordWrap(True)

        frame.layout().addWidget(main_widget)
        frame.re_adjust()
        frame.show()
