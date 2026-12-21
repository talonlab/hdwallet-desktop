#!/usr/bin/env python3

# Copyright © 2020-2024, Meheret Tesfaye Batu <meherett.batu@gmail.com>
#             2024, Abenezer Lulseged Wube <itsm3abena@gmail.com>
#             2024, Eyoel Tadesse <eyoel_tadesse@proton.me>
# Distributed under the MIT software license, see the accompanying
# file COPYING or https://opensource.org/license/mit

import os
import platform
import shutil
import subprocess
import sys
from typing import (
    Optional, Dict, List
)

# Where the .deb and .rpm packages put the app, see build_deb.py and build_rpm.py
DEB_APPIMAGE_PATH: str = "/opt/HDWallet/HDWallet.AppImage"
RPM_INSTALL_PREFIX: str = "/usr/lib/HDWallet-"
RPM_LAUNCHER_PATH: str = "/usr/bin/HDWallet"

# Set by the AppImage runtime for the running copy only
APPIMAGE_VARIABLES: tuple = ("APPIMAGE", "APPDIR", "ARGV0", "OWD")

PKEXEC_DISMISSED: int = 126


class InstallCancelled(Exception):
    """Raised when the user closes the password prompt."""


def running_appimage() -> Optional[str]:
    """
    :return: The path of the AppImage this app runs from, or None.
    """
    appimage, appdir = os.environ.get("APPIMAGE"), os.environ.get("APPDIR")
    if not appimage or not appdir:
        return None
    # The variables are inherited, so they may belong to another AppImage that started this app
    executable, appdir = os.path.realpath(sys.executable), os.path.realpath(appdir)
    if not executable.startswith(appdir + os.sep):
        return None
    return os.path.realpath(appimage)


def installer_suffix() -> Optional[str]:
    """
    Work out how this copy of the app was installed.

    :return: '.msi', '.AppImage', '.deb' or '.rpm', or None when it can't update itself
        (for example when it runs from source).
    """
    if not getattr(sys, "frozen", False):
        return None
    if platform.machine().lower() not in ("x86_64", "amd64"):
        return None
    system = platform.system()
    if system == "Windows":
        return ".msi"
    if system != "Linux":
        return None
    appimage = running_appimage()
    if appimage:
        return ".deb" if appimage == DEB_APPIMAGE_PATH else ".AppImage"
    if os.path.realpath(sys.executable).startswith(RPM_INSTALL_PREFIX):
        return ".rpm"
    return None


def clean_environment() -> Dict[str, str]:
    """
    :return: The environment without what belongs to the running AppImage.
    """
    return {key: value for key, value in os.environ.items() if key not in APPIMAGE_VARIABLES}


def install(path: str) -> None:
    """
    Install a downloaded and verified update over the running app. This blocks until it is done.

    On Windows nothing happens yet: the app's files can't be replaced
    while it runs, so restart() installs the update after the app has closed.

    :param path: The path of the installer.
    """
    if path.endswith(".AppImage"):
        replace_appimage(path, running_appimage())
    elif path.endswith(".deb"):
        run_as_root(["dpkg", "--install", path])
    elif path.endswith(".rpm"):
        # The packages aren't signed, which newer RPM versions refuse by default.
        # The file has been checked against its published SHA-256 instead.
        run_as_root(["rpm", "--upgrade", "--nosignature", path])
    elif not path.endswith(".msi"):
        raise ValueError("Unknown kind of installer.")


def replace_appimage(path: str, target: Optional[str]) -> None:
    """
    Put the new AppImage in the place of the running one, keeping its name
    so that existing shortcuts still work.

    :param path: The path of the new AppImage.
    :param target: The path of the running AppImage.
    """
    if target is None:
        raise RuntimeError("The running AppImage could not be found.")
    partial = target + ".new"
    try:
        shutil.copyfile(path, partial)
        os.chmod(partial, 0o755)
        os.replace(partial, target)
    finally:
        if os.path.exists(partial):
            os.remove(partial)


def run_as_root(command: List[str]) -> None:
    """
    Run a command as root, after the system has asked the user for the password.

    :param command: The command and its arguments.
    """
    pkexec, program = shutil.which("pkexec"), shutil.which(command[0])
    if pkexec is None or program is None:
        raise RuntimeError(f"'{'pkexec' if pkexec is None else command[0]}' is not available.")
    result = subprocess.run(
        [pkexec, program, *command[1:]], env=clean_environment(),
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, errors="replace"
    )
    if result.returncode == PKEXEC_DISMISSED:
        raise InstallCancelled()
    if result.returncode != 0:
        raise RuntimeError(result.stdout.strip() or f"'{command[0]}' failed.")


def restart(path: str) -> None:
    """
    Start the updated app. The caller has to quit the running one right after.

    :param path: The path of the installer that was installed.
    """
    if path.endswith(".msi"):
        subprocess.Popen(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command",
             windows_update_script(path, sys.executable, os.getpid())],
            creationflags=subprocess.CREATE_NO_WINDOW, close_fds=True,
            cwd=os.path.dirname(path)
        )
        return
    program = RPM_LAUNCHER_PATH if path.endswith(".rpm") else running_appimage()
    subprocess.Popen(
        [program], env=clean_environment(), start_new_session=True, cwd=os.path.expanduser("~"),
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )


def windows_update_script(path: str, executable: str, pid: int) -> str:
    """
    Build the PowerShell script that waits for the app to close, installs the
    update into the same folder and starts the app again.

    :param path: The path of the .msi file.
    :param executable: The path of the running HDWallet.exe.
    :param pid: The process id of the running app.
    :return: The script.
    """
    quote = lambda text: "'" + text.replace("'", "''") + "'"
    arguments = f'/i "{path}" /passive /norestart TARGETDIR="{os.path.dirname(executable)}"'
    return (
        f"Wait-Process -Id {pid} -ErrorAction SilentlyContinue; "
        f"Start-Process msiexec.exe -ArgumentList {quote(arguments)} -Wait; "
        f"Start-Process -FilePath {quote(executable)}"
    )
