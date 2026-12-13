"""Exchange Clubs workflow against real FL27 tables using offscreen Qt."""
import copy
from pathlib import Path
import sys
import tempfile
import time
from types import SimpleNamespace
from unittest.mock import patch

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication, QDialog, QDialogButtonBox, QLabel, QMessageBox, QTreeWidgetItem

import leaguebuilder as B
import membership
import test_membership as T
from modstudio import gamecrest, theme
from modstudio.game import Game
from modstudio.pages import exchange_clubs as UI
from modstudio.pages.leagues import Leagues
from modstudio.project import Project


WORLD = "_FL26ExchangeClubsTest"
LOWER = "Brazil Test Division Three"


def fixture(base, folder, artwork_source=None):
    recipe = {"world": WORLD, "leagues": [
        {"name": LOWER, "country": "Brazil", "clubs": 10, "above": 163, "exchange": 1,
         "club_names": ["Brazil Works %02d" % i for i in range(1, 11)],
         "club_kits": ["plain #275089 #ffffff #111111"] * 10}],
        "edits": {"clubs": {"1245": {"name": "First Division Club"}}}, "uecl": False}
    release = T.make_newlife(str(folder / "newlife"), base)
    T.NL.put_club(recipe, release, recipe["leagues"][0], 1, "98305", B.game_info(base))
    if artwork_source:
        images = gamecrest.league_logos(Game(artwork_source), [90], cache=str(folder / "logos"))
        if 90 in images:
            logo = folder / "fixture-division.png"
            logo.write_bytes(images[90])
            recipe["leagues"][0]["logo"] = str(logo)
    return recipe


def catalog(project, previous=None):
    return UI.plan_exchange(project, project.recipe, previous, catalog=True)["exchange_view"]


def choose(dialog, panel, club):
    for item in panel.items():
        if item.data(0, Qt.UserRole) == club:
            assert item.flags() & Qt.ItemIsUserCheckable
            item.setCheckState(0, Qt.Checked)
            return
    raise AssertionError(club)


def names(panel):
    return {item.text(0) for item in panel.items()}


def accept_review(app):
    review = app.activeModalWidget()
    assert review.windowTitle() == "Review Changes"
    buttons = review.findChild(QDialogButtonBox)
    next(b for b in buttons.buttons() if b.text() == "Apply Movements").click()


def workspace_action(project):
    project.app.project = project
    page = Leagues(project.app)
    assert page.current() is None
    rows = (("g21", 4, "Brasileirão", "game", (29, 21, "Brasileirão", [])),
            ("o" + LOWER, 4, LOWER, "ours", 0))
    with patch.object(page, "show_ours"), patch.object(UI, "open_exchange") as opened:
        for entry in rows:
            item = QTreeWidgetItem([entry[2]])
            item.setData(0, Qt.UserRole, entry)
            page.tree.addTopLevelItem(item)
            page.tree.setCurrentItem(item)
            button = page.ours_exchange if entry[3] == "ours" else page.game_exchange
            assert button.isEnabled()
            button.click()
            opened.assert_called_with(page, entry[0])
    return page


def main(base, screenshot_dir=None, artwork_source=None):
    app = QApplication.instance() or QApplication([])
    if screenshot_dir:
        theme.apply(app)
    with tempfile.TemporaryDirectory(prefix="exchange-clubs-test-") as temp:
        root = Path(temp)
        trial = T.game_root(temp)
        B.use_game(trial)
        project = Project(None)
        game = Game(trial)
        project.app = SimpleNamespace(game=game, settings=None)
        project.base = base
        project.recipe = fixture(base, root, artwork_source)
        original = copy.deepcopy(project.recipe)
        project._forget()
        workspace = workspace_action(project)
        expected_game_name = "First Division Club"
        authored = {"kind": "ours", "league": LOWER, "place": 0}
        newlife = {"kind": "newlife", "id": 98305}
        game_clubs = [{"kind": "game", "id": tid} for tid in (1245, 1246)]
        plan = B.plan(project.recipe, base)
        B.build(plan, base, trial, log=lambda *args: None)
        previous = T.load_plan(trial, WORLD)

        if artwork_source:
            stock_art = Game(artwork_source)
            cache = str(root / "crests")
            native_crest = gamecrest.crest
            native_logos = gamecrest.league_logos
            native_flags = gamecrest.country_flags

            # Use only the verified installation's source assets and a temporary cache.
            def crest(game, tid):
                return native_crest(stock_art, tid, cache=cache)

            def logos(game, cids):
                return native_logos(stock_art, cids, cache=str(root / "logos"))

            def flags(game, base, countries, world="", custom=None, **kwargs):
                return native_flags(stock_art, base, countries, world, custom,
                                    cache=str(root / "flags"), **kwargs)
        else:
            crest = gamecrest.crest
            logos = gamecrest.league_logos
            flags = gamecrest.country_flags
        with (
            patch.object(gamecrest, "crest", crest),
            patch.object(gamecrest, "league_logos", logos),
            patch.object(gamecrest, "country_flags", flags),
        ):
            dialog = UI.ExchangeClubsDialog(None, project, "g21", catalog(project, previous), previous)
            dialog.destination.selector.setCurrentIndex(dialog.destination.selector.findData("o" + LOWER))
            header = dialog.layout()
            assert header.itemAt(0).widget() is dialog.flag.parentWidget()
            instruction = header.itemAt(1).widget()
            assert instruction.text() == "Select an equal number of clubs from both leagues."
            assert not instruction.wordWrap()
            assert dialog.catalog["g21"]["tier"] == 1 and dialog.catalog["o" + LOWER]["tier"] == 3
            assert all(dialog.catalog[choice.key]["country"] == dialog.catalog["g21"]["country"]
                       for choice in dialog.choices)
            choose(dialog, dialog.source, game_clubs[0])
            assert not dialog.review_button.isEnabled()
            try:
                dialog.draft()
            except membership.Error as exc:
                assert "same nonzero number" in str(exc)
            else:
                raise AssertionError("An unbalanced selection reached the planner")
            choose(dialog, dialog.source, game_clubs[1])
            choose(dialog, dialog.destination, authored)
            choose(dialog, dialog.destination, newlife)
            dialog.validate_selection()
            assert dialog.review_button.isEnabled()
            dialog.source.search.setText("name absent from the list")
            assert len(dialog.source.selected()) == 2
            dialog.source.search.clear()
            assert "Promotion" in dialog.destination.selected()[0].text(1)
            assert "Relegation" in dialog.source.selected()[0].text(1)
            if screenshot_dir:
                dialog.show()
                wait_for_art(app, dialog)
                assert any(not item.icon(0).isNull() for item in dialog.source.items())
                assert any(not item.icon(0).isNull() for item in dialog.destination.items())
                shot(dialog, screenshot_dir, "05-balanced.png")
                dialog.clear()
                shot(dialog, screenshot_dir, "04-exchange.png")
                choose(dialog, dialog.source, game_clubs[0])
                shot(dialog, screenshot_dir, "06-unbalanced.png")
                choose(dialog, dialog.source, game_clubs[1])
                choose(dialog, dialog.destination, authored)
                choose(dialog, dialog.destination, newlife)
                dialog.validate_selection()
            moves = dialog.draft()
            assert {m["club"]["kind"] for m in moves} == {"game", "ours", "newlife"}
            assert project.recipe == original and not project.can_undo()

            def back():
                review = app.activeModalWidget()
                if screenshot_dir:
                    shot(review, screenshot_dir, "07-review.png")
                review.reject()

            with patch.object(UI, "plan_exchange", wraps=UI.plan_exchange) as planner:
                QTimer.singleShot(25, back)
                dialog.review()
                planner.assert_not_called()
            assert project.recipe == original and not project.can_undo()
            with patch.object(UI, "plan_exchange", side_effect=B.BuildError("Rejected by the planner")):
                dialog.validate_selection()
                assert "Rejected by the planner" in dialog.status.text()
                assert not dialog.review_button.isEnabled()
                assert project.recipe == original and not project.can_undo()
            dialog.validate_selection()
            QTimer.singleShot(25, lambda: accept_review(app))
            dialog.review()
            assert dialog.result() == QDialog.Accepted
            assert project.recipe["membership"]["movements"] == moves
            with (
                patch.object(UI, "ExchangeClubsDialog") as opens,
                patch.object(UI, "plan_exchange", wraps=UI.plan_exchange) as planner,
            ):
                UI.open_exchange(workspace, "g21")
                UI.open_exchange(workspace, "o" + LOWER)
                assert opens.call_count == 2 and planner.call_count == 1
                catalog_after_apply = opens.call_args.args[3]
                assert project.undo() and project.recipe == original
                UI.open_exchange(workspace, "g21")
                assert planner.call_count == 2 and opens.call_args.args[3] != catalog_after_apply
                assert project.redo() and project.recipe["membership"]["movements"] == moves
                UI.open_exchange(workspace, "g21")
                assert planner.call_count == 3 and opens.call_args.args[3] == catalog_after_apply
                path = str(root / "recipe.json")
                project.save(path)
                project.open(path)
                UI.open_exchange(workspace, "g21")
                assert planner.call_count == 4
            assert project.recipe["membership"]["movements"] == moves
            updated = UI.ExchangeClubsDialog(None, project, "g21", catalog(project, previous), previous)
            updated.destination.selector.setCurrentIndex(updated.destination.selector.findData("o" + LOWER))
            assert "Brazil Works 01" in names(updated.source)
            assert expected_game_name in names(updated.destination)
            choose(updated, updated.source, authored)
            choose(updated, updated.source, newlife)
            choose(updated, updated.destination, game_clubs[0])
            choose(updated, updated.destination, game_clubs[1])
            assert updated.draft() == []
            updated.clear()
            assert not updated.review_button.isEnabled()
            updated.reject()
            planned = B.plan(project.recipe, base, previous)
            B.build(planned, base, trial, True, log=lambda *args: None)
            built = T.load_plan(trial, WORLD)
            effective = built["membership"]["effective_membership"]
            for move in built["membership"]["movements"]:
                assert move["team_id"] in effective[str(move["to"]["cid"])]
            print("GAME/OURS/NewLife, non-adjacent multi-exchange, review, failure, Undo/Redo and reload passed.")

            project.recipe = copy.deepcopy(original)
            project.recipe["edits"]["swaps"] = [[2450, 1245]]
            project._forget()
            legacy = UI.LegacySwapsDialog(None, project, previous)
            warning = next(label for label in legacy.findChildren(QLabel) if label.text().startswith("?"))
            assert warning.text() == "? Revert existing legacy swaps before using this tool."
            assert theme.WARN in warning.styleSheet()
            if screenshot_dir:
                legacy.show()
                shot(legacy, screenshot_dir, "08-legacy-swaps.png")
                def cancel_confirmation():
                    box = app.activeModalWidget()
                    shot(box, screenshot_dir, "08-legacy-confirmation.png")
                    box.button(QMessageBox.Cancel).click()
                QTimer.singleShot(25, cancel_confirmation)
                legacy.revert()
            with patch.object(QMessageBox, "question", return_value=QMessageBox.Cancel):
                legacy.revert()
            assert UI.legacy_pairs(project) and not project.can_undo()
            with patch.object(QMessageBox, "question", return_value=QMessageBox.Yes):
                legacy.revert()
            assert legacy.result() == QDialog.Accepted and not UI.legacy_pairs(project)
            assert project.recipe == original and project.undo() and UI.legacy_pairs(project)
            assert project.redo() and project.recipe == original
            print("Legacy display, cancellation, confirmation, availability and Undo/Redo passed.")

            project.recipe = copy.deepcopy(original)
            project.recipe["leagues"].extend([
                {"name": "Split Brazil", "country": "Brazil", "clubs": 12,
                 "split": {"legs": 2, "groups": [6, 6], "group_legs": 1}},
                {"name": "Brazil Youth", "country": "Brazil", "clubs": 10, "age_limit": [15, 18]},
                {"name": "Regional Brazil", "country": "Brazil", "clubs": 10, "mover": "regional"},
            ])
            restrictions = catalog(project)
            for name, message in (
                ("Split Brazil", "Split leagues are not currently supported by this tool."),
                ("Brazil Youth", "Youth league exchanges are not currently supported by this tool."),
                ("Regional Brazil", "Regional league exchanges are not currently supported by this tool."),
            ):
                blocked = UI.ExchangeClubsDialog(None, project, "o" + name, restrictions)
                assert not blocked.review_button.isEnabled()
                assert blocked.status.text() == f"? {name}: {message}"
                assert theme.WARN in blocked.status.styleSheet()
                assert all(not (item.flags() & Qt.ItemIsUserCheckable) for item in blocked.source.items())
                if screenshot_dir and name == "Brazil Youth":
                    shot(blocked, screenshot_dir, "09-unsupported.png")
                blocked.reject()
            assert UI.endpoint_message("Choose a league without multiple seasonal tournaments.") == (
                "Leagues with multiple seasonal tournaments are not currently supported by this tool."
            )
            ineligible = copy.deepcopy(restrictions)
            ineligible["g21"]["clubs"][0] = {"ref": None, "replacement": 1245}
            club_dialog = UI.ExchangeClubsDialog(None, project, "g21", ineligible)
            row = next(item for item in club_dialog.source.items() if item.text(1) == "?")
            assert not row.flags() & Qt.ItemIsEnabled
            assert row.toolTip(0) == "This club is not eligible for exchange."
            club_dialog.reject()
            project.recipe["country_rules"] = ["argentina"]
            blocked_world = UI.ExchangeClubsDialog(None, project, "g21", catalog(project))
            assert blocked_world.status.text() == (
                "? Club exchanges are not currently supported in worlds using Country Rules."
            )
            assert all(not (item.flags() & Qt.ItemIsUserCheckable) for item in blocked_world.source.items())
            blocked_world.reject()
            print("Split, regional, youth and world-wide Country Rules messages and gating passed.")
            workspace.close()
            drain(app)


def drain(app):
    from PySide6.QtTest import QTest
    app.processEvents()
    QTest.qWait(200)
    app.processEvents()


def wait_for_art(app, dialog):
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        app.processEvents()
        if (not dialog.crests.running and not dialog.crests.pending
                and not dialog.source.selector.selected_logo.isNull()
                and not dialog.flag.pixmap().isNull()):
            return
        time.sleep(0.025)
    raise AssertionError("Country flag, league logo or crest loading timed out")


def shot(widget, folder, name):
    widget.show()
    QApplication.processEvents()
    assert widget.grab().save(str(Path(folder) / name))


if __name__ == "__main__":
    main(*sys.argv[1:])
