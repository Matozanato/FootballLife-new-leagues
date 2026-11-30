"""Draft squad membership changes before updating the open world."""
from copy import deepcopy
from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QHeaderView, QTreeWidget, QTreeWidgetItem, QVBoxLayout)

import lbplayers as P
from ..i18n import _
from ..ui import hint


@dataclass(frozen=True)
class SquadSelection:
    recipe: dict
    generation: int
    club: str
    rows: tuple


@dataclass(frozen=True)
class RosterPlayer:
    key: str
    ref: str
    name: str
    pid: str
    hidden: bool
    home: str | None = None
    current: str | None = None
    problem: str = ""


class SquadDraft:
    """Copy just the affected club entries."""

    def __init__(self, players):
        self.players = players
        self.updates = {}

    def club(self, key):
        if key not in self.updates:
            self.updates[key] = deepcopy(self.players.get(key) or {})
        return self.updates[key]

    @staticmethod
    def discard(club, field, item):
        items = club.get(field)
        if items and item in items:
            items.remove(item)
            if not items:
                club.pop(field)

    @staticmethod
    def take_edit(club, ref):
        edits = club.get("edits") or {}
        values = edits.pop(ref, {})
        if not edits:
            club.pop("edits", None)
        return values


def draft_transfer(players, selected, destination, is_national):
    draft = SquadDraft(players)
    by_ref = {player.ref: player for player in selected}
    carried = {}
    # A call-up is independent of a player's club assignment.
    for club, changes in players.items():
        if is_national(club):
            continue
        for ref in dict.fromkeys(changes.get("join") or ()):
            player = by_ref.get(ref)
            if player is None:
                continue
            club_changes = draft.club(club)
            SquadDraft.discard(club_changes, "join", ref)
            if club == player.current:
                carried[ref] = SquadDraft.take_edit(club_changes, ref)
    for player in selected:
        target = draft.club(destination)
        if destination == player.home:
            key = str(P.split_ref(player.ref)[1])
            SquadDraft.discard(target, "remove", key)
        else:
            key = player.ref
            target.setdefault("join", []).append(key)
        if carried.get(player.ref):
            target.setdefault("edits", {}).setdefault(key, {}).update(carried[player.ref])
    return draft.updates


def draft_removal(players, club, selected, live_count, national=False, built=None):
    """Prepare releases and cancellations using their existing roster rules. built: {player key: id}
    the last Build gave the club's players; an added player who moves up a place when a copy before
    him is taken out keeps his id by it ("keep_id", lbplayers._keep_ids)"""
    draft = SquadDraft(players)
    current = draft.club(club)
    effects = []
    copies = set()
    revision = 0
    releases_player = False
    for player in selected:
        key = player.key
        if key in (current.get("join") or ()):
            SquadDraft.discard(current, "join", key)
            SquadDraft.take_edit(current, key)
            revision -= 1
            status = _("Cancel call-up") if national else _("Cancel arrival")
        elif player.current and player.current != club:
            SquadDraft.discard(draft.club(player.current), "join", player.ref)
            revision += int(key not in (current.get("remove") or ()))
            status = _("Cancel transfer")
        elif key.startswith("+"):
            copies.add(int(key[1:]))
            revision -= 1
            status = _("Cancel added player")
        elif key in (current.get("remove") or ()):
            SquadDraft.discard(current, "remove", key)
            revision += 1
            status = _("Restore to squad")
        else:
            current.setdefault("remove", []).append(key)
            revision -= 1
            releases_player = True
            status = _("Remove from club")
        effects.append((player, status))
    if copies:
        built = built or {}
        remaining = []
        for i, entry in enumerate(current.get("add") or ()):
            if i in copies:
                continue
            pid = str(built.get("+%d" % i, "")).strip()
            if (i > min(copies) and pid.isdigit() and not str(entry.get("id", "")).strip()
                    and not str(entry.get("keep_id", "")).strip()):
                # the ids file has him as "+<place>": without it he took the id of the copy before him
                entry = dict(entry, keep_id=pid)
            remaining.append(entry)
        if remaining:
            current["add"] = remaining
        else:
            current.pop("add", None)
    # A batch accounts for its combined effect. Keep the single-player cancellation rule.
    too_short = (not club.isdigit() and (releases_player or len(selected) > 1)
                 and revision < 0 and live_count + revision < P.MIN_SQUAD)
    problem = _("A new club keeps at least %d players.") % P.MIN_SQUAD if too_short else ""
    return draft.updates, effects, bool(copies), problem


def roster_table(entries, column):
    table = QTreeWidget()
    table.setRootIsDecorated(False)
    table.setHeaderLabels([_("Player"), _("Player ID"), _(column), _("Hidden by filters")])
    table.header().setSectionResizeMode(0, QHeaderView.Stretch)
    table.header().setSectionResizeMode(2, QHeaderView.Stretch)
    table.setColumnWidth(1, 86)
    table.setColumnWidth(3, 115)
    for player, status in entries:
        entry = QTreeWidgetItem([player.name, player.pid or player.key, status, _("Yes") if player.hidden else ""])
        entry.setToolTip(0, player.name)
        entry.setToolTip(2, status)
        table.addTopLevelItem(entry)
    return table


def review_roster(parent, title, entries, *, problem="", confirmation=""):
    dialog = QDialog(parent)
    dialog.setObjectName("adddialog")
    dialog.setWindowTitle(_(title))
    layout = QVBoxLayout(dialog)
    count = len(entries)
    summary = hint(_("%(selected)d selected · %(hidden)d hidden") % {
        "selected": count, "hidden": sum(player.hidden for player, _status in entries)})
    layout.addWidget(summary)
    if problem:
        warning = hint(problem)
        warning.setProperty("state", "err")
        warning.setTextFormat(Qt.PlainText)
        layout.addWidget(warning)
    layout.addWidget(roster_table(entries, "Status"))
    buttons = QDialogButtonBox(QDialogButtonBox.Cancel if confirmation else QDialogButtonBox.Close)
    if confirmation:
        accept = buttons.addButton(confirmation, QDialogButtonBox.AcceptRole)
        accept.setEnabled(not problem)
        buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)
    dialog.resize(690, 390)
    return dialog.exec() == QDialog.Accepted
