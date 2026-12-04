"""Selected-player portrait resolution for the Players editor header."""
import os
from collections import OrderedDict

from PySide6.QtCore import QObject, QTimer
from PySide6.QtGui import QPixmap
from shiboken6 import isValid

from . import gamecrest
from .ui import run_job


def portrait_image(game, world, portrait, folder, pid):
    """Resolve and decode off the GUI thread, keeping the editor's source precedence."""
    preview = gamecrest.portrait_preview
    image = preview(portrait)
    if not image and folder:
        import lbfaces
        try:
            face = lbfaces.find(folder)
            image = preview(lbfaces.portrait(face)) if face else None
        except (OSError, ValueError):
            pass
    if image or pid is None or not getattr(game, "folder", ""):
        return image
    parts = (gamecrest.PLAYER_PORTRAIT + f"{pid}.dds").split("/")
    installed = getattr(game, "livecpk_dir", "") if world else ""
    if installed and world == os.path.basename(world):
        image = preview(os.path.join(installed, world, *parts))
    if not image:
        image = preview(os.path.join(game.folder, *parts))
    return image or gamecrest.player_portrait(game, pid, read=preview)


class PlayerHeaderPortrait(QObject):
    """Coalesce quick selection changes and share a bounded cache of hits and misses."""
    CACHE_SIZE = 1024

    def __init__(self, page):
        super().__init__(page)
        self.page = page
        self.cached = OrderedDict()
        self.source = None
        self.shown = None
        self.running = False
        self.revision = 0
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(90)
        self.timer.timeout.connect(self.load)

    def select(self, portrait=None, folder=None, pid=None):
        source = (portrait, folder, pid) if portrait or folder or pid is not None else None
        if source != self.source:
            self.source = source
            self.timer.stop()
        self.refresh()

    def reset_cache(self):
        self.revision += 1
        self.cached.clear()

    def key(self):
        if self.source is not None:
            game = self.page.app.game
            world = self.page.project.recipe.get("world") or ""
            return (self.revision, id(game), getattr(game, "folder", ""), world, self.source)

    def refresh(self):
        key = self.key()
        if key is None or key not in self.cached:
            if self.shown is not None:
                self.page.player_portrait.clear()
                self.shown = None
            if (key is not None and self.page.isVisible() and self.page.workspace.currentIndex() == 0
                    and not self.timer.isActive() and not self.running):
                self.timer.start()
        elif key != self.shown:
            self.cached.move_to_end(key)
            image = self.cached[key]
            if image is None:
                self.page.player_portrait.clear()
            else:
                self.page.player_portrait.setPixmap(image)
            self.shown = key

    def load(self):
        key = self.key()
        if (self.running or key is None or key in self.cached or not self.page.isVisible()
                or self.page.workspace.currentIndex() != 0):
            return
        game = self.page.app.game
        world, source = key[-2:]
        self.running = True

        def done(data):
            if not isValid(self):
                return
            self.running = False
            if key[0] == self.revision:
                image = QPixmap()
                if data and image.loadFromData(data, "PNG"):
                    self.cached[key] = image
                else:
                    self.cached[key] = None
                if len(self.cached) > self.CACHE_SIZE:
                    self.cached.popitem(last=False)
            self.refresh()

        run_job(lambda _progress: portrait_image(game, world, *source), done, lambda _trace: done(None))
