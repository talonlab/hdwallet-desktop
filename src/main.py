#!/usr/bin/env python3

# Copyright © 2020-2024, Meheret Tesfaye Batu <meherett.batu@gmail.com>
#             2024, Abenezer Lulseged Wube <itsm3abena@gmail.com>
#             2024, Eyoel Tadesse <eyoel_tadesse@proton.me>
# Distributed under the MIT software license, see the accompanying
# file COPYING or https://opensource.org/license/mit

from PySide6.QtCore import (
    QThreadPool, QRegularExpression, Slot, Qt, QSize, QUrl
)
from PySide6.QtWidgets import (
    QPushButton, QLineEdit, QProgressBar,
    QFrame, QHBoxLayout, QLabel
)
from PySide6.QtGui import (
    QRegularExpressionValidator, QCursor, QDesktopServices
)
from click.testing import CliRunner
from hdwallet.cli.__main__ import cli_main

import os
import re
import shlex

from src.utils import resolve_path
from src.widgets.core import *
from src.widgets.donation import Donation
from src.utils.worker import Worker
from src.form import Form
from src.dumps import Dumps
from src.utils import clear_borders_class
from src.utils.clipboard import copy_to_clipboard
from src.utils.updater import UpdateChecker

class MainApplication:
    """
    Main application class for managing the UI and core functionalities.
    """
    def __init__(self) -> None:
        """
        Initialize the MainApplication class.
        """
        super().__init__()

        self.app = Application.instance()
        self.ui = self.app.ui
        self.cli_runner = CliRunner()

        self.__init_ui()

    def __init_ui(self) -> None:
        """
        Initialize the UI components and their connections.
        """
        self.errboxes = [
            self.ui.dumpsStackQGroupBox,
            self.ui.derivationQGroupBox,
            self.ui.dumpsFormatKeysContainerQGroupBox
        ]

        self._setup_header()
        self.form = Form(self.app)
        self._setup_output_header()

        self.terminal_expand_icon = QIcon(resolve_path("src/ui/images/svg/expand-white-thin.svg"))
        self.terminal_collapse_icon = QIcon(resolve_path("src/ui/images/svg/collapse-white-thin.svg"))

        self.ui.toggle_expand_terminal = QPushButton(None)
        self.ui.toggle_expand_terminal.setCheckable(True)
        self.ui.toggle_expand_terminal.setChecked(False)
        self.ui.toggle_expand_terminal.setIcon(self.terminal_expand_icon)
        self.ui.toggle_expand_terminal.setIconSize(QSize(16, 16))

        self.ui.toggle_expand_terminal.setCursor(QCursor(Qt.PointingHandCursor))
        self.ui.toggle_expand_terminal.toggled.connect(self._toggle_terminal)

        self.ui.expandAndCollapseTerminalQFrame.layout().addWidget(self.ui.toggle_expand_terminal)

        self.ui.outputTerminalQLineEdit.textChanged.connect(
            lambda s: self.ui.outputTerminalQPushButton.setEnabled(s != "")
        )
        self.ui.outputTerminalQPushButton.setEnabled(False)

        self.ui.outputTerminalQLineEdit.returnPressed.connect(self.process_command)
        self.ui.outputTerminalQPushButton.clicked.connect(self.process_command)

        self.ui.clearTerminalQPushButton.clicked.connect(self._clear_terminal_and_borders)

        self.ui.donationHDWalletQPushButton.clicked.connect(
            lambda: Donation.show_donation_modal(
                main_window=self.app.window(), parent_frame=self.ui.hdWalletContainerQFrame
            )
        )

        self.ui.helpHDWalletQPushButton.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl("https://talonlab.gitbook.io/hdwallet/manual/generate"))
        )
        self.ui.websiteQLabel.mousePressEvent = lambda event: QDesktopServices.openUrl(QUrl("https://hdwallet.io"))

        # Update controls in the footer: a button that checks, downloads and installs,
        # and a progress bar that is only shown while an update is downloading
        self.ui.updateHDWalletQProgressBar = QProgressBar(self.ui.linksHelpContainerQFrame)
        self.ui.updateHDWalletQProgressBar.setObjectName("updateHDWalletQProgressBar")
        self.ui.updateHDWalletQProgressBar.setFixedWidth(220)
        self.ui.updateHDWalletQProgressBar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.ui.updateHDWalletQProgressBar.setVisible(False)
        self.ui.linksHelpContainerQFrameHLayout.insertWidget(0, self.ui.updateHDWalletQProgressBar)

        self.ui.updateHDWalletQPushButton = QPushButton(self.ui.linksHelpContainerQFrame)
        self.ui.updateHDWalletQPushButton.setObjectName("updateHDWalletQPushButton")
        self.ui.updateHDWalletQPushButton.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.ui.linksHelpContainerQFrameHLayout.insertWidget(1, self.ui.updateHDWalletQPushButton)
        self.ui.updateHDWalletQPushButton.clicked.connect(self.update_button_clicked)

        self.update_checker = UpdateChecker(self.app)
        self.update_checker.status_changed.connect(self.update_status_changed)
        self.update_status_changed(self.update_checker.status)
        self.update_checker.start()

        inputs = [
            self.ui.bip44AccountQLineEdit,
            self.ui.bip44AddressQLineEdit,
            self.ui.bip49AccountQLineEdit,
            self.ui.bip49AddressQLineEdit,
            self.ui.bip84AccountQLineEdit,
            self.ui.bip84AddressQLineEdit,
            self.ui.bip86AccountQLineEdit,
            self.ui.bip86AddressQLineEdit,
            self.ui.cip1852AccountQLineEdit,
            self.ui.cip1852AddressQLineEdit,
            self.ui.electrumChangeQLineEdit,
            self.ui.electrumAddressQLineEdit,
            self.ui.moneroMinorQLineEdit,
            self.ui.moneroMajorQLineEdit,
            self.ui.hdwAccountQLineEdit,
            self.ui.hdwAddressQLineEdit
        ]
        self.__validate_inputs(inputs)

        self.dumps = Dumps(self.app)
        self.form.connect_signals()

        available = self.app.screen().availableGeometry()
        self.app.setMinimumHeight(560)
        self.app.resize(self.app.width(), min(960, available.height() - 60))

    def _setup_header(self) -> None:
        """
        Add a full screen button to the header.
        """
        button = QPushButton()
        button.setObjectName("fullScreenQPushButton")
        button.setIcon(QIcon(resolve_path("src/ui/images/svg/full-screen.svg")))
        button.setIconSize(QSize(16, 16))
        button.setFixedSize(36, 36)
        button.setToolTip("Full screen")
        button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        button.clicked.connect(
            lambda: self.app.showNormal() if self.app.isFullScreen() else self.app.showFullScreen()
        )
        layout = self.ui.hdWalletHeaderContainerQFrameHLayout
        layout.setContentsMargins(15, 12, 15, 12)
        layout.setSpacing(8)
        layout.addWidget(button)

    def _setup_output_header(self) -> None:
        """
        Put the title and the actions of the output in a bar above it.
        """
        header = QFrame(self.ui.outputQFrame)
        header.setObjectName("outputHeaderQFrame")
        layout = QHBoxLayout(header)
        layout.setContentsMargins(15, 12, 15, 12)
        layout.setSpacing(8)

        title = QLabel("Output", header)
        title.setObjectName("outputHeaderQLabel")
        layout.addWidget(title)
        layout.addStretch()
        layout.addWidget(self.ui.stopTerminalQPushButton)
        copy_button = QPushButton("Copy", header)
        copy_button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        copy_button.setEnabled(False)
        output = self.ui.outputTerminalQPlainTextEdit
        output.textChanged.connect(lambda: copy_button.setEnabled(not output.document().isEmpty()))
        copy_button.clicked.connect(lambda: copy_to_clipboard(output.toPlainText()))
        layout.addWidget(copy_button)
        layout.addWidget(self.ui.clearTerminalQPushButton)
        self.ui.expandAndCollapseTerminalQFrame.setFixedSize(36, 36)
        layout.addWidget(self.ui.expandAndCollapseTerminalQFrame)

        self.ui.outputWidgetTopContainerQWidget.hide()
        self.ui.outputQFrameVLayout.insertWidget(0, header)

    def _clear_terminal_and_borders(self):
        """
        Clears the terminal and resets borders for error boxes.

        :param self: Instance of the class, providing access to UI elements.
        """
        self.ui.outputTerminalQPlainTextEdit.clear()
        clear_borders_class(self.errboxes)

    def __validate_inputs(self, line_edits: list) -> None:
        """
        Validate and filter input fields for line edits.

        :param line_edits: A list of QLineEdit widgets to validate.
        """
        def validate_and_filter(input_string: str) -> Optional[str]:
            pattern = r'^\d-\d(?!-)$'
            return input_string if re.match(pattern, input_string) else None

        def apply_validator(line_edit: QLineEdit) -> None:
            input_text = line_edit.text()
            filtered_text = validate_and_filter(input_text)
            if filtered_text is None:
                line_edit.setValidator(QRegularExpressionValidator(QRegularExpression("[0-9]+-[0-9]+(?!-)")))
            else:
                line_edit.setValidator(None)

        for line_edit in line_edits:
            apply_validator(line_edit)

    def update_status_changed(self, status: dict) -> None:
        """
        Show the state of the update check and download in the footer.

        :param status: The update checker status.
        """
        button = self.ui.updateHDWalletQPushButton
        progress = self.ui.updateHDWalletQProgressBar
        state = status["state"]
        button.setEnabled(state != "checking")
        button.setProperty("class", "updateAvailable" if state in ("available", "ready") else "")
        button.style().unpolish(button)
        button.style().polish(button)
        progress.setVisible(state == "downloading")

        if state == "checking":
            button.setText("Checking for Updates…")
            button.setToolTip("")
        elif state == "up-to-date":
            button.setText("Up to Date")
            button.setToolTip("You have the latest version. Click to check again.")
        elif state == "available":
            button.setText(f"Update {status['version']} Available")
            button.setToolTip(
                "Click to download the update." if status.get("asset")
                else "Click to open the download page."
            )
        elif state == "downloading":
            received, total = status["received"], status["total"]
            megabytes = lambda size: f"{size / (1024 * 1024):.1f} MB"
            if total:
                progress.setRange(0, 100)
                progress.setValue(min(100, received * 100 // total))
                progress.setFormat(f"%p%  ·  {megabytes(received)} / {megabytes(total)}")
            else:  # Size unknown: show a busy bar
                progress.setRange(0, 0)
            button.setText("Cancel Download")
            button.setToolTip(f"Downloading {status['asset']['name']}")
        elif state == "ready":
            button.setText(f"Install Update {status['version']}")
            button.setToolTip(
                f"Downloaded and verified: {status['path']}\n"
                "Click to open it, then close HDWallet before installing."
            )
        elif state == "error":
            button.setText(status["title"])
            button.setToolTip(f"{status['message']}\nClick to try again.")
        else:
            button.setText("Check for Updates")
            button.setToolTip("")

    def update_button_clicked(self) -> None:
        """
        Act on the update button: check, download, cancel the download or open the installer.
        """
        status = self.update_checker.status
        state = status["state"]
        if state == "available" and status.get("asset"):
            self.update_checker.download()
        elif state == "available":
            QDesktopServices.openUrl(QUrl(status["url"]))
        elif state == "downloading":
            self.update_checker.cancel_download()
        elif state == "ready":
            path = status["path"]
            # An AppImage isn't installed: show it in its folder instead of running it
            target = os.path.dirname(path) if path.endswith(".AppImage") else path
            QDesktopServices.openUrl(QUrl.fromLocalFile(target))
        else:
            self.update_checker.check_now()

    def process_command(self) -> None:
        """
        Process the command entered in the terminal input.
        """
        cmd = self.ui.outputTerminalQLineEdit.text().removeprefix('hdwallet ')
        self.ui.outputTerminalQLineEdit.setText(None)

        def process() -> str:
            commands = shlex.split(cmd)

            if any(word in commands for word in ("ds", "dumps")):
                return "WARNING: The 'dumps' command is not supported in the Desktop CLI. Please use the standalone CLI to perform this operation."

            cli = self.cli_runner.invoke(
                cli_main, commands, prog_name="hdwallet"
            )
            return cli.output

        if cmd.lower() == 'clear':
            self.ui.outputTerminalQPlainTextEdit.clear()
            self.ui.outputTerminalQLineEdit.setText(None)
        else:
            job = Worker(process)
            job.signals.interval_finished.connect(self.app.println)
            QThreadPool.globalInstance().start(job)

    def _toggle_terminal(self) -> None:
        """
        Toggles terminal expand/collapse (detach/attach)
        """
        state = self.ui.toggle_expand_terminal.isChecked()
        icon = self.terminal_collapse_icon if state else self.terminal_expand_icon
        self.ui.toggle_expand_terminal.setIcon(icon)
        self.app.toggle_expand(state)