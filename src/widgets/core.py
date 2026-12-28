#!/usr/bin/env python3

# Copyright © 2020-2024, Meheret Tesfaye Batu <meherett.batu@gmail.com>
#             2024, Abenezer Lulseged Wube <itsm3abena@gmail.com>
#             2024, Eyoel Tadesse <eyoel_tadesse@proton.me>
# Distributed under the MIT software license, see the accompanying
# file COPYING or https://opensource.org/license/mit

import os
import re
import json
from collections import deque
from typing import (
    List, Optional, Tuple, Union
)

from PySide6.QtWidgets import (
    QApplication, QFrame, QMainWindow, QPlainTextEdit, QWidget, QStackedWidget, QVBoxLayout, QLayout
)
from PySide6.QtCore import (
    Qt, QEvent, QThreadPool, QSize,
    QRect, QFileSystemWatcher, QObject
)
from PySide6.QtGui import (
    QFontDatabase, QIcon,
    QTextBlockFormat, QTextCharFormat, QTextCursor, QTextFrameFormat, QTextLength, QTextTableFormat, QColor
)

from src.info import __version__ as desktop_version
from hdwallet.info import __version__ as library_version

from src.utils import (
    put_svg, update_style, resolve_path, settings
)
from src.ui.theme import (
    FONT_FILES, color, images_path, refresh_images, render_stylesheet, tokens
)
from src.ui.ui_hdwallet import Ui_MainWindow
from src.widgets.cards_view import CardsView
from src.widgets.detached_window import DetachedTerminalWindow

def card_rows(data: Union[str, list]) -> List[Tuple[str, str]]:
    """
    Get the labels and values of a result, with nested keys joined like "at:path".

    :param data: The JSON text, or the (key, value) pairs of a CSV row.
    :return: The rows, empty when the data is not a result.
    """
    if isinstance(data, list):
        return [(key, str(value)) for key, value in data]
    try:
        result = json.loads(data)
    except ValueError:
        return []
    if not isinstance(result, dict):
        return []

    rows: List[Tuple[str, str]] = []

    def add(value: object, keys: tuple) -> None:
        if isinstance(value, dict):
            for key, item in value.items():
                add(item, (*keys, key))
        else:
            text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
            rows.append((":".join(keys), text))

    add(result, ())
    return rows


class Application(QMainWindow):
    _instance: Optional['Application'] = None
    ui: Ui_MainWindow = None
    detached_window: DetachedTerminalWindow = None
    fs_watcher: QFileSystemWatcher = None

    MAX_OUTPUTS: int = 2500
    MAX_CARDS: int = 200

    # Patterns with the design token of their color
    HIGHLIGHT_PATTERN = [
        (re.compile(r'^ERROR'), "danger"),                                          # ERROR
        (re.compile(r'^WARNING'), "warning"),                                       # WARNING
        (re.compile(r'\bm/.*?(?=\s)'), "accent"),                                   # "m/" path
        (re.compile(r'\".*?\"(?=\s*:)'), "code-key"),                               # keys
        (re.compile(r'\".*?\"'), "code-value"),                                     # string
        (re.compile(r'(?<=[\[\s])\d+(?=,|\]|$)'), "code-literal"),                  # numbers
        (re.compile(r'(?<=[\[\s])(true|false|null)(?=,|\]|$)'), "code-literal"),    # boolean/null
        (re.compile(r'[{}[\],:]'), "code-punctuation")                              # punctuation
    ]
    SECRET_PATTERN = re.compile(r'mnemonic$|passphrase|seed$|entropy$|private_key|wif$')

    def __new__(cls, *args, **kwargs) -> 'Application':
        """
        Create a new instance if not already created, implementing the Singleton pattern.
        """
        if not cls._instance:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self) -> None:
        """
        Initialize the Application instance if not already initialized.
        """
        if not hasattr(self, 'initialized'):
            super().__init__()
            self.initialize()
            self.initialized = True

    @classmethod
    def instance(cls) -> 'Application':
        """
        Get the singleton instance of the Application.

        :return: The singleton instance of Application.
        """
        if not cls._instance:
            cls._instance = cls()
        return cls._instance

    def initialize(self) -> None:
        """
        Perform initialization tasks for the application, such as setting up the UI and loading resources.
        """
        QThreadPool.globalInstance().setMaxThreadCount(64)
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.detached_window = None

        self.setWindowTitle("Hierarchical Deterministic Wallet")
        self.hdwallet_icon = QIcon(resolve_path("src/ui/images/icon/icon.ico"))
        self.setWindowIcon(self.hdwallet_icon)
        for font_file in FONT_FILES:
            if QFontDatabase.addApplicationFont(resolve_path(f"src/ui/font/{font_file}")) == -1:
                print(f"Failed to load font: {font_file}")
        css_path = resolve_path("src/ui/css/theme.css")
        self.fs_watcher = QFileSystemWatcher([css_path])
        self.fs_watcher.fileChanged.connect(self.load_theme)
        QApplication.styleHints().colorSchemeChanged.connect(self.system_theme_changed)

        # Everything in the output, to draw it again when the theme or the view changes
        self.outputs: deque = deque(settings.load_output(), maxlen=self.MAX_OUTPUTS)
        self.cards_shown: int = 0
        self.cards = CardsView(self.ui.outputTerminalQWidget)
        self.cards.setObjectName("outputCardsQTextEdit")
        self.cards.setFrameShape(QFrame.Shape.NoFrame)
        self.cards.setReadOnly(True)
        self.cards.setUndoRedoEnabled(False)
        self.ui.outputTerminalQFrameVLayout.addWidget(self.cards)
        self.ui.outputTerminalQPlainTextEdit.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )
        self.apply_settings()
        QApplication.instance().aboutToQuit.connect(self.save_output)

        self.resize_evt = ResizeEventFilter()
        self.resize_evt.resize_event_callback = self.update_terminal_ui
        self.ui.outputQFrame.installEventFilter(self.resize_evt)

        versions = {
            "library": library_version,
            "desktop": desktop_version
        }
        self.ui.outputTerminalQPlainTextEdit.setPlaceholderText(json.dumps(versions, indent=4))

    def load_theme(self) -> None:
        """
        Load and apply the stylesheet and the images in the colors of the active theme.
        """
        try:
            with open(resolve_path("src/ui/css/theme.css"), 'r', encoding='utf-8') as style_file:
                stylesheet = render_stylesheet(style_file.read())
        except Exception as e:
            print(f"Failed to load stylesheet: {e}")
            return
        self.setStyleSheet(stylesheet)
        if self.detached_window:
            self.detached_window.setStyleSheet(stylesheet)
        refresh_images()
        put_svg(
            self.ui.hdwalletLogoHLayout,
            f"{images_path()}/svg/hdwalletLogoFullSize.svg",
            100,
            32
        )

    def apply_settings(self) -> None:
        """
        Show the app the way the settings ask for.
        """
        self.load_theme()
        self.render_output()

    def system_theme_changed(self) -> None:
        """
        Follow the light or dark mode of the system.
        """
        if settings.get("theme") == "system":
            self.apply_settings()

    def tab_changed(self, stacked_name: str, page_name: str, button: QWidget, qWidget: QWidget) -> None:
        """
        Handle custom tab changes, updating the active button and changing the displayed page.

        :param stacked_name: The name of the QStackedWidget.
        :param page_name: The name of the page to display.
        :param button: The button widget that was clicked.
        :param qWidget: The parent widget containing the buttons.
        """
        for btn in qWidget.findChildren(QWidget):
            btn.setProperty("Active", "")
            update_style(btn)

        button.setProperty("Active", "true")
        update_style(button)
        self.change_page(stacked_name, page_name)

    def change_page(self, stacked_name: str, widget_name: str) -> None:
        """
        Change the currently displayed page in a QStackedWidget.

        :param stacked_name: The name of the QStackedWidget.
        :param widget_name: The name of the widget to display.
        """
        qStackedWidget: Optional[QStackedWidget] = self.findChild(QStackedWidget, stacked_name)

        if qStackedWidget is None:
            print(f"QStackWidget not found: {stacked_name}")
            return

        qWidget: Optional[QWidget] = qStackedWidget.findChild(QWidget, widget_name)

        if qStackedWidget and qWidget:
            qStackedWidget.setCurrentWidget(qWidget)
        else:
            print(f"ERROR changing page: '{stacked_name}' '{widget_name}'")

    def println(self, data: Optional[Union[str, dict, list]]) -> None:
        """
        Add a result or a message to the output.

        :param data: The message, a dictionary, or the (key, value) pairs of a CSV row.
        """
        if isinstance(data, dict):
            data = json.dumps(data, indent=4, ensure_ascii=False)
        if not data:
            return

        self.outputs.append(data)
        self.cards_shown += 1
        if settings.get("view") == "cards" and (
            self.cards.isHidden() or self.cards_shown > 2 * self.MAX_CARDS
        ):
            self.render_output()  # Shows the cards, or drops the oldest ones
            return
        self.__write(data)
        self.__scroll_to_end()

    def output_text(self) -> str:
        """
        Get the output as text, also when it is shown as cards.

        :return: The JSON, CSV and messages of the output.
        """
        return "\n".join(self.__to_text(data).rstrip("\n") for data in self.outputs)

    def clear_output(self) -> None:
        """
        Clear the output, and the copy of it that is kept on this device.
        """
        self.outputs.clear()
        settings.delete_output()
        self.render_output()

    def render_output(self) -> None:
        """
        Draw the whole output again, with the current theme and settings.
        """
        text_edit = self.ui.outputTerminalQPlainTextEdit
        # Without output the text shows the versions, a QTextEdit only draws the first line of them
        is_cards = settings.get("view") == "cards" and bool(self.outputs)
        text_edit.setLineWrapMode(
            QPlainTextEdit.LineWrapMode.NoWrap if settings.get("horizontal_scroll")
            else QPlainTextEdit.LineWrapMode.WidgetWidth
        )
        text_edit.clear()
        self.cards.clear()
        text_edit.setVisible(not is_cards)
        self.cards.setVisible(is_cards)

        outputs = list(self.outputs)[-self.MAX_CARDS:] if is_cards else self.outputs
        self.cards_shown = len(outputs)
        for data in outputs:
            self.__write(data)
        self.__scroll_to_end()

    def save_output(self) -> None:
        """
        Keep the output on this device, when the settings ask for it.
        """
        if settings.get("remember"):
            settings.save_output(list(self.outputs))

    @staticmethod
    def __to_text(data: Union[str, list]) -> str:
        return data if isinstance(data, str) else ", ".join(str(value) for _, value in data)

    def __scroll_to_end(self) -> None:
        editor = self.cards if settings.get("view") == "cards" else self.ui.outputTerminalQPlainTextEdit
        editor.moveCursor(QTextCursor.MoveOperation.End)
        editor.ensureCursorVisible()

    def __write(self, data: Union[str, list]) -> None:
        """
        Draw one item of the output.

        :param data: The text, or the (key, value) pairs of a CSV row.
        """
        if settings.get("view") == "cards":
            rows = card_rows(data)
            if rows:
                self.__write_card(rows, self.__to_text(data))
                return
            editor = self.cards
        else:
            editor = self.ui.outputTerminalQPlainTextEdit

        data = self.__to_text(data)
        cursor = editor.textCursor()
        cursor.movePosition(QTextCursor.End)

        colors = tokens()
        default_format = QTextCharFormat()
        default_format.setForeground(QColor(colors["text"]))

        # Group all edits into a single operation
        cursor.beginEditBlock()

        for line in data.splitlines():
            pos = 0
            matches = []
            matched_ranges = []

            # Collect all matches for the line, avoiding overlaps
            for pattern, token in Application.HIGHLIGHT_PATTERN:
                for match in pattern.finditer(line):
                    start, end_pos = match.start(), match.end()
                    # Check if this match overlaps with any existing matched ranges
                    overlaps = False
                    for m_start, m_end in matched_ranges:
                        if start < m_end and end_pos > m_start:
                            overlaps = True
                            break
                    if not overlaps:
                        matches.append((start, end_pos, QColor(colors[token]), match.group()))
                        matched_ranges.append((start, end_pos))

            # Sort matches by start position
            matches.sort(key=lambda x: x[0])

            # Insert text with formatting
            while pos < len(line):
                # Check if there's a match starting at the current position
                if matches and matches[0][0] == pos:
                    start, end_pos, color, text = matches.pop(0)
                    cformat = QTextCharFormat()
                    cformat.setForeground(color)
                    cursor.insertText(text, cformat)
                    pos = end_pos
                else:
                    # Insert unformatted text up to the next match or end of line
                    next_match_start = matches[0][0] if matches else len(line)
                    cursor.insertText(line[pos:next_match_start], default_format)
                    pos = next_match_start
            cursor.insertText("\n", default_format)

        cursor.endEditBlock()

    def __write_card(self, rows: List[Tuple[str, str]], copy_text: str) -> None:
        """
        Draw a result as a card of labelled rows.

        :param rows: The labels and values.
        :param copy_text: What the copy button of the card copies.
        """
        cursor = self.cards.textCursor()
        cursor.movePosition(QTextCursor.End)
        cursor.beginEditBlock()

        card_format = QTextFrameFormat()
        card_format.setBorder(1)
        card_format.setBorderStyle(QTextFrameFormat.BorderStyle.BorderStyle_Solid)
        card_format.setBorderBrush(color("border"))
        card_format.setBackground(color("surface"))
        card_format.setPadding(8)
        card_format.setProperty(CardsView.COPY_TEXT, copy_text)
        cursor.insertFrame(card_format)

        table_format = QTextTableFormat()
        table_format.setBorder(0)
        table_format.setCellSpacing(0)
        table_format.setCellPadding(3)
        table_format.setRightMargin(CardsView.COPY_WIDTH)  # Keep the values clear of the copy button
        table_format.setColumnWidthConstraints([
            QTextLength(QTextLength.Type.VariableLength, 0),
            QTextLength(QTextLength.Type.PercentageLength, 100)
        ])
        table = cursor.insertTable(len(rows), 2, table_format)
        label_block = QTextBlockFormat()
        label_block.setNonBreakableLines(True)
        for index, (label, value) in enumerate(rows):
            key = label.split(":")
            token = "code-value"
            if self.SECRET_PATTERN.search(key[-1]):
                token = "warning"
            elif (key[-1] == "address" and "at" not in key) or "addresses" in key:
                token = "accent"
            for column, (text, name) in enumerate(((label, "muted"), (value, token))):
                cell = table.cellAt(index, column).firstCursorPosition()
                if column == 0:
                    cell.setBlockFormat(label_block)
                char_format = QTextCharFormat()
                char_format.setForeground(color(name))
                cell.insertText(text, char_format)
        cursor.endEditBlock()

    def toggle_expand(self, detach: bool) -> None:
        """
        Toggle the expansion of the terminal window, either detaching it or reattaching it to the main window.

        :param detach: Whether to detach the terminal window.
        """
        if detach:
            self.setMaximumSize(
                self.ui.hdWalletContainerQFrame.width(), self.height()
            )
            self.setWindowFlag(Qt.WindowMaximizeButtonHint, False)
            self.showNormal()

            self.layout().removeWidget(self.ui.outputQFrame)
            self.detached_window = DetachedTerminalWindow(self)
            self.detached_window.setWindowTitle("Terminal")
            self.detached_window.setWindowIcon(self.hdwallet_icon)
            self.detached_window.resize(self.ui.outputQFrame.width(), self.ui.outputQFrame.height())
            self.detached_window.setMinimumHeight(self.minimumHeight())

            layout = QVBoxLayout()
            layout.setContentsMargins(0, 0, 0, 0)
            layout.addWidget(self.ui.outputQFrame)

            self.detached_window.setLayout(layout)
            self.detached_window.show()
            self.detached_window.setStyleSheet(self.styleSheet())
            self.setMinimumWidth(0)
            self.detached_window.center_window()

            if not self.isMaximized():
                self.resize(self.width() - self.ui.outputQFrame.width(), self.height())

        else:
            if self.detached_window:
                self.detached_window.close()
                self.detached_window = None

            self.ui.centralwidget.layout().addWidget(self.ui.outputQFrame)


            self.setMaximumSize(16777215, 16777215)
            self.ui.outputQFrame.setGeometry(QRect(
                0, 0, 600, self.ui.outputQFrame.height()
            ))
            self.setWindowFlag(Qt.WindowMaximizeButtonHint, True)
            self.show()

    def closeEvent(self, event: QEvent) -> None:
        """
        Handle the close event, ensuring any detached windows are closed.

        :param event: The close event.
        """
        if self.detached_window:
            self.detached_window.close()
        super().closeEvent(event)

    def update_terminal_ui(self) -> None:
        """
        Update the layout of the terminal UI elements.
        """
        self.ui.outputTerminalQWidget.setGeometry(QRect(
            0, 0, self.ui.noLayoutQWidget.width(), self.ui.noLayoutQWidget.height()
        ))

    def show(self) -> None:
        """
        Override the show method to update the terminal UI when the window is shown.
        """
        super(Application, self).show()
        self.update_terminal_ui()


class ResizeEventFilter(QObject):
    resize_event_callback = None
    def eventFilter(self, obj, event):
        if event.type() == QEvent.Resize:
            if self.resize_event_callback != None:
                self.resize_event_callback()
        return super().eventFilter(obj, event)
