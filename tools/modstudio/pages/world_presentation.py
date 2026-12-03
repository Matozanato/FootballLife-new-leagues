"""World presentation settings for the FL27 confederation groups."""
import os

from PySide6.QtCore import QSignalBlocker, Qt
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout,
                               QLabel, QListWidget, QPushButton, QStackedWidget, QTreeWidget,
                               QTreeWidgetItem, QVBoxLayout, QWidget)

import continental_emblems as E
import leaguebuilder as B
from ..i18n import _
from ..project import is_27
from ..ui import hint, row, suppress_cell_highlight
from .builder import Dialog, PictureField, PlaceBox, pixmap, world_dir


LOGOS = "confederation_logos"
NAVIGATION = "in_game_league_navigation"
MODES = (("grouped", "Grouped by confederation and country"), ("classic", "Classic league list"))


class ConfederationLogosDialog(Dialog):
    def __init__(self, parent, project):
        super().__init__(parent, "Confederation logos")
        self.setObjectName("adddialog")
        self.project = project
        recipe = self.recipe = project.recipe
        self.defaults = B.conf_logo_defaults()
        self.v.insertWidget(0, hint(_("These emblems appear on confederation rows in FL27 Select Team "
                                      "when grouped navigation is active.")))
        self.navigation = QListWidget()
        self.navigation.setAccessibleName(_("Confederation"))
        self.navigation.setFixedWidth(120)
        self.navigation.setMinimumHeight(180)
        self.pages = QStackedWidget()
        self.form.addRow(row(self.navigation, self.pages, stretch=False))
        self.fields = {}
        try:
            built = world_dir(getattr(getattr(project, "app", None), "game", None), recipe.get("world"))
        except (AttributeError, OSError):
            built = ""
        for group, name in enumerate(B.CONF_GROUP_NAMES):
            self.navigation.addItem(name)
            page = QWidget()
            form = QFormLayout(page)
            form.setRowWrapPolicy(QFormLayout.WrapAllRows)
            form.setContentsMargins(8, 4, 8, 4)
            self.pages.addWidget(page)
            cid = B.CONF_EMBLEM_CID + group
            saved = (recipe.get(E.ROOT) or {}).get(E.key("conf", name)) or {}
            default = (recipe.get(LOGOS) or {}).get(name)
            for mode, title in (("default", "Default emblem"), ("dark", "Dark variant"), ("light", "Light variant")):
                rels = B.logo_files(cid) if mode == "default" else E.files(cid, mode)
                # Look up the exact built variant. A portable recipe may no longer have its source
                # here, and a plan written on the exporting PC need not have marked it as missing.
                kept = next((os.path.join(built, rel) for rel in rels
                             if built and os.path.isfile(os.path.join(built, rel))), "")
                field = PictureField(default if mode == "default" else saved.get(mode), 58, kept=kept,
                                     asset_sources=True, buttons=("Change...", "Reset"))
                if mode != "default":
                    colour = "#171c26" if mode == "dark" else "#e5e9ef"
                    field.view.setStyleSheet("background: %s; border: 1px solid #687481;" % colour)
                field.changed = lambda n=name: self.update_previews(n)
                form.addRow(_(title), field)
                self.fields[name, mode] = field
            self.update_previews(name)
        self.initial = {key: field.path for key, field in self.fields.items()}
        self.navigation.currentRowChanged.connect(self.pages.setCurrentIndex)
        self.navigation.setCurrentRow(0)

    def update_previews(self, name):
        default = self.fields[name, "default"]
        bundled = self.defaults.get(name, {}) if not default.path else {}
        default.empty = "Bundled emblem" if bundled else "No custom emblem"
        default.default_preview = pixmap(bundled.get("default"), default.size)
        default.show_it()
        preview = default.view.pixmap()
        has_default = preview is not None and not preview.isNull()
        for mode in E.MODES:
            field = self.fields[name, mode]
            field.asset_active = has_default
            fallback = pixmap(bundled.get(mode), field.size)
            field.default_preview = fallback or (preview if has_default else None)
            field.empty = "Bundled variant" if fallback else "Uses the default emblem" if has_default else "Set a default emblem first"
            field.show_it()

    def apply(self):
        if self.result() != QDialog.Accepted or self.project.recipe is not self.recipe:
            return
        current = {key: field.path for key, field in self.fields.items()}
        changed = {key: path for key, path in current.items() if path != self.initial[key]}
        if not changed:
            return
        recipe = self.recipe
        updated = {}
        for (name, mode), path in changed.items():
            root = LOGOS if mode == "default" else E.ROOT
            if root not in updated:
                updated[root] = dict(recipe.get(root) or {})
            values = updated[root]
            if mode == "default":
                if path:
                    values[name] = path
                else:
                    values.pop(name, None)
                continue
            key = E.key("conf", name)
            pair = dict(values.get(key) or {})
            if path:
                pair[mode] = path
            else:
                pair.pop(mode, None)
            if pair:
                values[key] = pair
            else:
                values.pop(key, None)
        for root, values in updated.items():
            if values:
                recipe[root] = values
            else:
                recipe.pop(root, None)
        self.project.touch(separate_undo=True)


class LeagueNavigation(QWidget):
    def __init__(self, project):
        super().__init__()
        self.project = project
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 4)
        title = QLabel(_("In-game league navigation"))
        title.setObjectName("section")
        layout.addWidget(title)
        self.choice = PlaceBox()
        self.choice.setSizeAdjustPolicy(PlaceBox.AdjustToContents)
        self.choice.setAccessibleName(title.text())
        title.setBuddy(self.choice)
        for mode, label in MODES:
            self.choice.addItem(_(label), mode)
        preview = QPushButton(_("Preview modes..."))
        preview.clicked.connect(self.show_previews)
        layout.addWidget(row(self.choice, preview))
        self.description = hint("")
        layout.addWidget(self.description)
        self.choice.currentIndexChanged.connect(self.changed)
        self.refresh()

    def refresh(self):
        mode = B.league_navigation(self.project.recipe)
        fl27 = is_27(getattr(getattr(self.project, "app", None), "game", None))
        with QSignalBlocker(self.choice):
            self.choice.setCurrentIndex(self.choice.findData(mode))
        self.choice.setEnabled(fl27)
        self.choice.setToolTip(self.choice.currentText())
        self.description.setText(_("FL26 uses the classic game lists. This setting applies in FL27.") if not fl27 else
                                 _("Open a confederation, then a country in Select Team.") if mode == "grouped" else
                                 _("Browse the game's league list without confederation or country groups."))

    def changed(self):
        mode = self.choice.currentData()
        if not self.choice.isEnabled() or mode == B.league_navigation(self.project.recipe):
            return
        if mode == "classic":
            self.project.recipe[NAVIGATION] = mode
        else:
            self.project.recipe.pop(NAVIGATION, None)
        self.refresh()
        self.project.touch(separate_undo=True)

    def show_previews(self):
        dialog = LeagueNavigationPreview(self)
        dialog.exec()
        dialog.deleteLater()


class LeagueNavigationPreview(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setObjectName("adddialog")
        self.setWindowTitle(_("In-game league navigation"))
        layout = QVBoxLayout(self)
        layout.addWidget(hint(_("In FL27 this changes Select Team in Kick Off, Edit and new Master League, "
                                "as well as the categories in Competition Info. Grouping requires at least two confederations.")))
        examples = QHBoxLayout()
        layout.addLayout(examples, 1)
        for mode, label in MODES:
            column = QVBoxLayout()
            title = QLabel(_(label))
            title.setObjectName("section")
            title.setWordWrap(True)
            column.addWidget(title)
            tree = QTreeWidget()
            suppress_cell_highlight(tree)
            tree.header().hide()
            tree.setAccessibleName(title.text())
            tree.setMinimumHeight(125)
            if mode == "grouped":
                uefa = QTreeWidgetItem(tree, ["UEFA"])
                country = QTreeWidgetItem(uefa, [_("England")])
                for name in ("Premier League", "Championship"):
                    QTreeWidgetItem(country, [name])
                conmebol = QTreeWidgetItem(tree, ["CONMEBOL"])
                chile = QTreeWidgetItem(conmebol, [_("Chile")])
                QTreeWidgetItem(chile, ["Primera División"])
                tree.expandAll()
            else:
                tree.setRootIsDecorated(False)
                for name in ("Premier League", "Championship", "Primera Divisi\u00f3n"):
                    QTreeWidgetItem(tree, [name])
            column.addWidget(tree, 1)
            examples.addLayout(column, 1)
        close = QDialogButtonBox(QDialogButtonBox.Close)
        close.button(QDialogButtonBox.Close).setText(_("Close"))
        close.rejected.connect(self.reject)
        layout.addWidget(close)
        room = self.screen().availableGeometry()
        self.resize(min(665, int(room.width() * .92)), min(365, int(room.height() * .85)))
