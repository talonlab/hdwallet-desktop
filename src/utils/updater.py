#!/usr/bin/env python3

# Copyright © 2020-2024, Meheret Tesfaye Batu <meherett.batu@gmail.com>
#             2024, Abenezer Lulseged Wube <itsm3abena@gmail.com>
#             2024, Eyoel Tadesse <eyoel_tadesse@proton.me>
# Distributed under the MIT software license, see the accompanying
# file COPYING or https://opensource.org/license/mit

import hashlib
import json
import os
import re
import shutil
import ssl
import threading
import urllib.request
from typing import (
    Optional, Tuple, Dict, List, Callable
)

import certifi
from PySide6.QtCore import (
    QObject, QCoreApplication, QTimer, QThreadPool, QStandardPaths, Signal
)

from src.info import __version__ as desktop_version
from src.utils.installer import InstallCancelled, install, installer_suffix, restart
from src.utils.worker import Worker

RELEASES_PAGE_URL: str = "https://github.com/talonlab/hdwallet-desktop/releases/latest"
LATEST_RELEASE_API_URL: str = "https://api.github.com/repos/talonlab/hdwallet-desktop/releases/latest"

# One check shortly after launch, then one every four hours while the app stays open.
FIRST_CHECK_DELAY_MS: int = 5 * 1000
RECHECK_INTERVAL_MS: int = 4 * 60 * 60 * 1000
REQUEST_TIMEOUT_SECONDS: int = 10

# Installers are only ever downloaded from the project's own GitHub releases.
DOWNLOAD_URL_PREFIX: str = "https://github.com/talonlab/hdwallet-desktop/releases/download/"
DOWNLOAD_TIMEOUT_SECONDS: int = 30
DOWNLOAD_CHUNK_SIZE: int = 256 * 1024
REQUEST_HEADERS: Dict[str, str] = {"User-Agent": "HDWallet-Desktop"}


class DownloadCancelled(Exception):
    """Raised inside the download when the user cancels it."""


def parse_version(version: str) -> Optional[Tuple[int, ...]]:
    """
    Turn a version like 'v0.3.3' into a comparable tuple like (0, 3, 3).

    :param version: The version or release tag.
    :return: The numeric parts, or None when the text isn't a plain release version.
    """
    match = re.fullmatch(r"v?(\d+(?:\.\d+)*)", version.strip())
    if match is None:
        return None
    return tuple(int(part) for part in match.group(1).split("."))


def is_newer(latest: str, current: str) -> bool:
    """
    Check whether the latest version is newer than the current one.

    :param latest: The latest released version.
    :param current: The running version.
    :return: True only when both are plain versions and latest is higher.
    """
    latest_parts, current_parts = parse_version(latest), parse_version(current)
    if latest_parts is None or current_parts is None:
        return False
    length = max(len(latest_parts), len(current_parts))
    pad = lambda parts: parts + (0,) * (length - len(parts))
    return pad(latest_parts) > pad(current_parts)


def create_ssl_context() -> ssl.SSLContext:
    """
    Trust the certificates shipped with the app as well as the system's own ones.

    The packaged app has its own OpenSSL, which looks for the system's certificates in
    a folder of the machine it was built on, so on Linux it can't find them by itself.

    :return: A context that verifies certificates and host names.
    """
    context = ssl.create_default_context()
    context.load_verify_locations(cafile=certifi.where())
    return context


def pick_asset(assets: List[dict], suffix: Optional[str]) -> Optional[Dict[str, object]]:
    """
    Pick the installer of a release that fits this machine.

    :param assets: The assets of a GitHub release.
    :param suffix: The installer file suffix wanted.
    :return: Its name, URL, size and SHA-256, or None. An installer that
        GitHub lists no SHA-256 for can't be verified, so it is left out.
    """
    if suffix is None:
        return None
    for asset in assets:
        name = os.path.basename(str(asset.get("name", "")))
        url = str(asset.get("browser_download_url", ""))
        digest = str(asset.get("digest") or "").lower()
        if (
            name.endswith(suffix) and url.startswith(DOWNLOAD_URL_PREFIX)
            and re.fullmatch(r"sha256:[0-9a-f]{64}", digest)
        ):
            return {
                "name": name,
                "url": url,
                "size": int(asset.get("size") or 0),
                "sha256": digest[len("sha256:"):]
            }
    return None


def fetch_latest_release() -> Dict[str, object]:
    """
    Ask GitHub for the latest published release of HDWallet Desktop.

    Only this one request is made: nothing about the wallet data or
    the machine is sent.

    :return: The release version (tag), the URL of its page and,
        when there is one for this machine, its installer ('asset').
    """
    request = urllib.request.Request(
        LATEST_RELEASE_API_URL,
        headers={"Accept": "application/vnd.github+json", **REQUEST_HEADERS}
    )
    with urllib.request.urlopen(
        request, timeout=REQUEST_TIMEOUT_SECONDS, context=create_ssl_context()
    ) as response:
        release = json.loads(response.read().decode("utf-8"))
    return {
        "version": str(release["tag_name"]),
        "url": str(release.get("html_url") or RELEASES_PAGE_URL),
        "asset": pick_asset(release.get("assets") or [], installer_suffix())
    }


def sha256_of(path: str) -> str:
    """
    :param path: A file path.
    :return: The SHA-256 of the file, in hex.
    """
    digest = hashlib.sha256()
    with open(path, "rb") as file:
        for chunk in iter(lambda: file.read(DOWNLOAD_CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_asset(
    asset: Dict[str, object], directory: str,
    on_progress: Callable[[int, int], None], cancelled: Callable[[], bool]
) -> str:
    """
    Download a release installer and check it against the SHA-256 GitHub lists for it.

    :param asset: The installer, as returned by pick_asset.
    :param directory: The folder to save it in.
    :param on_progress: Called with (bytes received, total bytes) as the download advances.
    :param cancelled: Returns True once the download should stop.
    :return: The path of the downloaded installer.
    """
    url = str(asset["url"])
    if not url.startswith(DOWNLOAD_URL_PREFIX):
        raise ValueError("Refusing to download from an unexpected address.")
    os.makedirs(directory, exist_ok=True)
    path = os.path.join(directory, os.path.basename(str(asset["name"])))
    expected = str(asset["sha256"])

    # Already downloaded earlier and still intact
    if os.path.isfile(path) and sha256_of(path) == expected:
        size = os.path.getsize(path)
        on_progress(size, size)
        return path

    partial = path + ".part"
    digest = hashlib.sha256()
    try:
        request = urllib.request.Request(url, headers=REQUEST_HEADERS)
        with urllib.request.urlopen(
            request, timeout=DOWNLOAD_TIMEOUT_SECONDS, context=create_ssl_context()
        ) as response:
            total = int(response.headers.get("Content-Length") or asset.get("size") or 0)
            received = 0
            on_progress(received, total)
            with open(partial, "wb") as file:
                while True:
                    if cancelled():
                        raise DownloadCancelled()
                    chunk = response.read(DOWNLOAD_CHUNK_SIZE)
                    if not chunk:
                        break
                    file.write(chunk)
                    digest.update(chunk)
                    received += len(chunk)
                    on_progress(received, total)
        if total and received != total:
            raise OSError("The download was cut short.")
        if digest.hexdigest() != expected:
            raise ValueError("The downloaded file does not match its published SHA-256.")
        os.replace(partial, path)
    finally:
        if os.path.exists(partial):
            os.remove(partial)
    return path


def updates_directory() -> str:
    """
    :return: The folder downloaded updates are kept in until they are installed.
    """
    cache = QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.GenericCacheLocation
    ) or os.path.join(os.path.expanduser("~"), ".cache")
    return os.path.join(cache, "HDWallet-Desktop", "updates")


class UpdateChecker(QObject):
    """
    Keeps the app up to date: checks a few times whether a newer HDWallet Desktop
    release exists, downloads it in the background, and installs it and
    restarts the app when asked to.

    The status is a dict with a 'state' of: 'idle', 'checking', 'up-to-date',
    'available' (with 'version', 'url' and 'asset'), 'downloading' (also with
    'received' and 'total' bytes), 'ready' and 'installing' (also with 'path') or
    'error' (with 'title' and 'message').
    """

    status_changed = Signal(dict)
    _download_progress = Signal(int, int)
    _download_finished = Signal(str)
    _download_failed = Signal(str)
    _download_cancelled = Signal()
    _install_finished = Signal()
    _install_failed = Signal(str)
    _install_cancelled = Signal()

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self.status: Dict[str, object] = {"state": "idle"}
        self._in_flight: bool = False
        self._release: Dict[str, object] = {}
        self._cancel = threading.Event()
        self._declined_version: Optional[str] = None

        self._download_progress.connect(self._on_download_progress)
        self._download_finished.connect(self._on_download_finished)
        self._download_failed.connect(self._on_download_failed)
        self._download_cancelled.connect(self._on_download_cancelled)
        self._install_finished.connect(self._on_install_finished)
        self._install_failed.connect(self._on_install_failed)
        self._install_cancelled.connect(self._on_install_cancelled)
        # Stop a running download when the app closes, so no partial file is left behind
        QCoreApplication.instance().aboutToQuit.connect(self.cancel_download)

        self._timer = QTimer(self)
        self._timer.setInterval(RECHECK_INTERVAL_MS)
        self._timer.timeout.connect(self.check_now)

    def start(self) -> None:
        """
        Schedule the first check and the periodic rechecks.
        """
        QTimer.singleShot(FIRST_CHECK_DELAY_MS, self.check_now)
        self._timer.start()

    def check_now(self) -> None:
        """
        Check for a new release in the background, unless a check is already
        running or an update is being downloaded or installed, or is waiting for that.
        """
        if self._in_flight or self.status["state"] in ("downloading", "ready", "installing"):
            return
        self._in_flight = True
        self._set_status({"state": "checking"})

        job = Worker(fetch_latest_release)
        job.signals.interval_finished.connect(self._on_release)
        job.signals.interval_error.connect(self._on_error)
        QThreadPool.globalInstance().start(job)

    def download(self) -> None:
        """
        Download the installer of the available update in the background.
        """
        if self.status["state"] != "available" or not self.status.get("asset"):
            return
        directory = updates_directory()
        asset: Dict[str, object] = self.status["asset"]
        self._release = {key: self.status[key] for key in ("version", "url", "asset")}
        self._cancel = cancel = threading.Event()
        self._set_status({
            "state": "downloading", **self._release, "received": 0, "total": int(asset["size"])
        })

        last_percent = [-1]

        def on_progress(received: int, total: int) -> None:
            percent = received * 100 // total if total else 0
            if percent != last_percent[0]:
                last_percent[0] = percent
                self._download_progress.emit(received, total)

        def run() -> None:
            try:
                path = download_asset(asset, directory, on_progress, cancel.is_set)
            except DownloadCancelled:
                self._download_cancelled.emit()
            except Exception as error:
                self._download_failed.emit(str(error) or type(error).__name__)
            else:
                self._download_finished.emit(path)

        threading.Thread(target=run, name="update-download", daemon=True).start()

    def cancel_download(self) -> None:
        """
        Stop the running download; the update stays available, but
        this version isn't downloaded by itself again.
        """
        if self.status["state"] == "downloading":
            self._declined_version = str(self.status["version"])
        self._cancel.set()

    def install_and_restart(self) -> None:
        """
        Install the downloaded update in the background, then restart the app.
        """
        if self.status["state"] != "ready":
            return
        path, sha256 = str(self.status["path"]), str(self.status["asset"]["sha256"])
        self._set_status({**self.status, "state": "installing"})

        def run() -> None:
            try:
                # The file may have been waiting for a while, so check it once more
                if sha256_of(path) != sha256:
                    raise ValueError("The downloaded file has been changed.")
                install(path)
            except InstallCancelled:
                self._install_cancelled.emit()
            except Exception as error:
                self._install_failed.emit(str(error) or type(error).__name__)
            else:
                self._install_finished.emit()

        threading.Thread(target=run, name="update-install", daemon=True).start()

    def _on_release(self, release: Dict[str, object]) -> None:
        self._in_flight = False
        if is_newer(release["version"], desktop_version):
            self._set_status({"state": "available", **release})
            if release["version"] != self._declined_version:
                self.download()
        else:
            # Whatever was downloaded has been installed by now
            shutil.rmtree(updates_directory(), ignore_errors=True)
            self._set_status({"state": "up-to-date"})

    def _on_error(self, error: Exception) -> None:
        self._in_flight = False
        self._set_status({
            "state": "error", "title": "Update Check Failed", "message": str(error)
        })

    def _on_download_progress(self, received: int, total: int) -> None:
        if self.status["state"] == "downloading":
            self._set_status({**self.status, "received": received, "total": total})

    def _on_download_finished(self, path: str) -> None:
        self._set_status({"state": "ready", **self._release, "path": path})

    def _on_download_failed(self, message: str) -> None:
        self._set_status({
            "state": "error", "title": "Update Download Failed", "message": message
        })

    def _on_download_cancelled(self) -> None:
        self._set_status({"state": "available", **self._release})

    def _on_install_finished(self) -> None:
        try:
            restart(str(self.status["path"]))
        except Exception as error:
            self._on_install_failed(str(error) or type(error).__name__)
            return
        QCoreApplication.quit()

    def _on_install_failed(self, message: str) -> None:
        self._set_status({
            "state": "error", "title": "Update Install Failed", "message": message
        })

    def _on_install_cancelled(self) -> None:
        self._set_status({**self.status, "state": "ready"})

    def _set_status(self, status: Dict[str, object]) -> None:
        self.status = status
        self.status_changed.emit(status)
