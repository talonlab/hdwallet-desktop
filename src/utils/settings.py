#!/usr/bin/env python3

# Copyright © 2020-2026, Meheret Tesfaye Batu <meherett.batu@gmail.com>
#             2024-2026, Abenezer Lulseged Wube <itsm3abena@gmail.com>
#             2024-2026, Eyoel Tadesse <eyoel_tadesse@proton.me>
# Distributed under the MIT software license, see the accompanying
# file COPYING or https://opensource.org/license/mit

import json
import os
from typing import Union

from PySide6.QtCore import QSettings, QStandardPaths

# What the settings can hold, with the defaults of https://hdwallet.online
DEFAULTS: dict = {
    "theme": "obsidian",
    "remember": False,
    "single_path": True,
    "horizontal_scroll": True,
    "view": "text"
}


def _store() -> QSettings:
    # A new one for each call, workers read the settings from their own thread
    return QSettings("Talon Lab", "HDWallet")


def get(key: str) -> Union[str, bool]:
    """
    Get a setting.

    :param key: A key of DEFAULTS.
    :return: The saved value or the default.
    """
    return _store().value(key, DEFAULTS[key], type=type(DEFAULTS[key]))


def set(key: str, value: Union[str, bool]) -> None:
    """
    Save a setting.

    :param key: A key of DEFAULTS.
    :param value: The new value.
    """
    _store().setValue(key, value)


def reset() -> None:
    """
    Remove the settings and the saved output from this device.
    """
    _store().clear()
    delete_output()


def output_path() -> str:
    """
    Get the file of the saved output.

    :return: The path, the file may not exist.
    """
    data_path = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation)
    return os.path.join(data_path, "hdwallet-desktop", "output.json")


def save_output(outputs: list) -> None:
    """
    Save the output. It can hold private keys, so only the user can read the file.

    :param outputs: The items of the output.
    """
    path = output_path()
    try:
        os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
        with open(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as file:
            json.dump(outputs, file, ensure_ascii=False)
    except OSError as e:
        print(f"Failed to save the output: {e}")


def load_output() -> list:
    """
    Load the saved output.

    :return: The items of the output, empty when nothing usable is saved.
    """
    if not get("remember"):
        return []
    try:
        with open(output_path(), encoding="utf-8") as file:
            outputs = json.load(file)
    except (OSError, ValueError):
        return []
    return outputs if isinstance(outputs, list) else []


def delete_output() -> None:
    """
    Delete the saved output.
    """
    if os.path.exists(output_path()):
        os.remove(output_path())
