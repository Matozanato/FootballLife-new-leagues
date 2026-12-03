"""Shared asynchronous cache for original league artwork."""
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QPixmap
from shiboken6 import isValid

from . import gamecrest
from .ui import run_job


class LeagueArtwork:
    def __init__(self):
        self.images = {}
        self.previews = {}
        self.waiting = {}
        self.loading = False

    def preview(self, cid, size):
        image = self.images.get(cid)
        if image is None or image.isNull():
            return None
        key = cid, size
        if key not in self.previews:
            self.previews[key] = image.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        return self.previews[key]

    def request(self, game, cids, owner, ready):
        missing = set(cids).difference(self.images)
        if missing:
            self.waiting[owner] = missing, ready
            if not self.loading:
                self.loading = True
                QTimer.singleShot(0, lambda: self.load(game))

    def load(self, game):
        cids = set().union(*(ids for ids, _ready in self.waiting.values())).difference(self.images)

        def finished(images):
            for cid in cids:
                image = QPixmap()
                if cid in images:
                    image.loadFromData(images[cid])
                self.images[cid] = image
            for owner, (ids, ready) in list(self.waiting.items()):
                if ids.issubset(self.images) or not isValid(owner):
                    del self.waiting[owner]
                    if isValid(owner):
                        ready()
            if self.waiting:
                QTimer.singleShot(0, lambda: self.load(game))
            else:
                self.loading = False

        run_job(lambda _progress: gamecrest.league_logos(game, cids), finished, lambda _trace: finished({}))


_artwork = {}


def for_game(game):
    folder = getattr(game, "folder", "")
    if not folder:
        return None
    key = folder, getattr(game, "sider_dir", "")
    if key not in _artwork:
        _artwork[key] = LeagueArtwork()
    return _artwork[key]
