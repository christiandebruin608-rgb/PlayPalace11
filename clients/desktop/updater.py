"""Play Palace updater.

Ships next to the Play Palace folder. Checks the Family Hub site for a newer
client, swaps the folder in place, and restarts the game.
"""

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

import tkinter as tk
from tkinter import messagebox

SITE = "https://family-hub-7pfi.onrender.com"
LOCAL_VERSION = "11.0.1"
CLIENT_DIR = "PlayPalace"
CLIENT_EXE = "PlayPalace.exe"


def show(title, text):
    root = tk.Tk()
    root.withdraw()
    messagebox.showinfo(title, text)
    root.destroy()


def main():
    if getattr(sys, "frozen", False):
        here = Path(sys.executable).resolve().parent
    else:
        here = Path(__file__).resolve().parent

    client_dir = here / CLIENT_DIR
    client_exe = client_dir / CLIENT_EXE
    if not client_exe.exists():
        show("Play Palace updater",
             "I could not find the Play Palace folder next to this updater. "
             "Keep PlayPalaceUpdater.exe and the Play Palace folder together.")
        return

    try:
        with urllib.request.urlopen(SITE + "/downloads/client-version.json", timeout=30) as r:
            info = json.load(r)
    except Exception as exc:
        show("Play Palace updater",
             "Could not reach the update server. Check your internet connection "
             "and try again.\n\n" + str(exc))
        return

    remote = str(info.get("version", "")).strip()
    if not remote or remote == LOCAL_VERSION:
        show("Play Palace updater",
             "Play Palace is up to date. Version " + LOCAL_VERSION)
        return

    url = SITE + "/downloads/" + str(info.get("file", "playpalace-client.zip"))
    show("Play Palace updater",
         "Updating Play Palace from version " + LOCAL_VERSION + " to " + remote +
         ". This closes and restarts the game. Starting now.")

    ok = False
    with tempfile.TemporaryDirectory() as td:
        try:
            zip_path = Path(td) / "update.zip"
            urllib.request.urlretrieve(url, zip_path)
            sha = str(info.get("sha256", "") or "").lower()
            if sha:
                digest = hashlib.sha256(zip_path.read_bytes()).hexdigest()
                if digest != sha:
                    show("Play Palace updater",
                         "The downloaded update did not match its security check. "
                         "Nothing was changed. Try again later.")
                    return
            extract = Path(td) / "new"
            with zipfile.ZipFile(zip_path) as zf:
                zf.extractall(extract)
            new_client = None
            if (extract / CLIENT_DIR / CLIENT_EXE).exists():
                new_client = extract / CLIENT_DIR
            else:
                for p in extract.rglob(CLIENT_DIR):
                    if (p / CLIENT_EXE).exists():
                        new_client = p
                        break
            if new_client is None:
                show("Play Palace updater",
                     "The update file was not shaped the way I expected. "
                     "Nothing was changed. Try again later.")
                return

            subprocess.run(["taskkill", "/IM", CLIENT_EXE, "/F"], capture_output=True)
            time.sleep(1.0)

            backup = here / (CLIENT_DIR + ".old")
            if backup.exists():
                shutil.rmtree(backup, ignore_errors=True)
            if client_dir.exists():
                shutil.move(str(client_dir), str(backup))
            try:
                shutil.copytree(new_client, client_dir)
            except Exception:
                if backup.exists() and not client_dir.exists():
                    shutil.move(str(backup), str(client_dir))
                raise
            if backup.exists():
                shutil.rmtree(backup, ignore_errors=True)
            ok = True
        except Exception as exc:
            show("Play Palace updater",
                 "The update did not finish. Nothing should have changed. "
                 "Try again later.\n\n" + str(exc))
            return

    if ok:
        subprocess.Popen([str(client_exe)], cwd=str(client_dir))
        show("Play Palace updater",
             "Updated to version " + remote + ". Play Palace is starting.")


if __name__ == "__main__":
    main()
