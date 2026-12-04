"""Automated tests for DorukLauncher account/player management and persistence."""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

# Ensure offscreen Qt rendering for headless test execution
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import advanced_features
import launcher_core


class AccountPersistenceTestBase(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.data_dir = Path(self.tmp_dir.name) / ".doruklauncher"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.config_file = self.data_dir / "config.json"
        self.accounts_file = self.data_dir / "accounts.json"
        self.mc_dir = self.data_dir / ".minecraft"

        self.patchers = [
            mock.patch.object(advanced_features, "DATA_DIR", self.data_dir),
            mock.patch.object(advanced_features, "CONFIG_FILE", self.config_file),
            mock.patch.object(advanced_features, "ACCOUNTS_FILE", self.accounts_file),
            mock.patch.object(launcher_core, "DATA_DIR", self.data_dir),
            mock.patch.object(launcher_core, "CONFIG_FILE", self.config_file),
            mock.patch.object(launcher_core, "MINECRAFT_DIR", self.mc_dir),
        ]
        for p in self.patchers:
            p.start()

    def tearDown(self):
        for p in reversed(self.patchers):
            p.stop()
        self.tmp_dir.cleanup()


class TestAccountManagerCore(AccountPersistenceTestBase):
    def test_fresh_install_does_not_force_dorukplayer(self):
        data = advanced_features.AccountManager.load_accounts()
        self.assertEqual(data["active"], "")
        self.assertEqual(data["accounts"], [])
        self.assertIsNone(advanced_features.AccountManager.get_active_account())

    def test_migrates_existing_config_username(self):
        self.config_file.write_text(json.dumps({"username": "dorukkdev"}), encoding="utf-8")
        data = advanced_features.AccountManager.load_accounts()
        self.assertEqual(data["active"], "dorukkdev")
        self.assertEqual([a["username"] for a in data["accounts"]], ["dorukkdev"])
        self.assertTrue(self.accounts_file.exists())

    def test_ignores_legacy_dorukplayer_placeholder_on_migration(self):
        self.config_file.write_text(json.dumps({"username": "DorukPlayer"}), encoding="utf-8")
        data = advanced_features.AccountManager.load_accounts()
        self.assertEqual(data["active"], "")
        self.assertEqual(data["accounts"], [])

    def test_add_switch_rename_delete_cycle(self):
        AM = advanced_features.AccountManager

        ok, _msg, acc, created = AM.add_offline_account("dorukkdev")
        self.assertTrue(ok and created)
        self.assertEqual(acc["username"], "dorukkdev")
        self.assertEqual(AM.get_active_username(), "dorukkdev")

        # Supports >16 char offline names like iaminspectatormode
        ok, _msg, acc, created = AM.add_offline_account("iaminspectatormode")
        self.assertTrue(ok and created)
        self.assertEqual(AM.get_active_username(), "iaminspectatormode")

        # Duplicate case-insensitive activates existing without duplicating
        ok, _msg, acc, created = AM.add_offline_account("DORUKKDEV")
        self.assertTrue(ok)
        self.assertFalse(created)
        self.assertEqual(AM.get_active_username(), "DORUKKDEV")
        self.assertEqual(len(AM.load_accounts()["accounts"]), 2)

        # Rename offline account (casing change on self)
        ok, _msg, updated = AM.rename_offline_account("DORUKKDEV", "dorukkdev")
        self.assertTrue(ok)
        self.assertEqual(updated, "dorukkdev")
        self.assertEqual(AM.get_active_username(), "dorukkdev")

        # Rename collision blocked
        ok, _msg, _updated = AM.rename_offline_account("dorukkdev", "iaminspectatormode")
        self.assertFalse(ok)

        # Rename to new name updates active
        ok, _msg, updated = AM.rename_offline_account("dorukkdev", "Wemmbu")
        self.assertTrue(ok)
        self.assertEqual(updated, "Wemmbu")
        self.assertEqual(AM.get_active_username(), "Wemmbu")

        # Invalid usernames rejected
        for bad in ["", "   ", "has space", "bad/name", "a" * 33]:
            ok, _msg, _acc, _created = AM.add_offline_account(bad)
            self.assertFalse(ok, f"Should reject invalid username: {bad!r}")

        # Remove active falls back to remaining account
        next_active = AM.remove_account("Wemmbu")
        self.assertEqual(next_active, "iaminspectatormode")

        # Remove last account leaves clean empty state (no DorukPlayer / Steve respawn)
        next_active = AM.remove_account("iaminspectatormode")
        self.assertEqual(next_active, "")
        self.assertEqual(AM.load_accounts(), {"active": "", "accounts": []})

    def test_set_active_adds_missing_offline_account(self):
        AM = advanced_features.AccountManager
        active = AM.set_active_account("QuickPlayer")
        self.assertEqual(active, "QuickPlayer")
        data = AM.load_accounts()
        self.assertEqual(data["active"], "QuickPlayer")
        self.assertEqual([a["username"] for a in data["accounts"]], ["QuickPlayer"])

    def test_microsoft_account_cannot_be_renamed(self):
        AM = advanced_features.AccountManager
        AM.save_accounts({
            "active": "OfficialSteve",
            "accounts": [{
                "type": "microsoft",
                "username": "OfficialSteve",
                "uuid": "1234",
                "token": "tok"
            }]
        })
        ok, _msg, _ = AM.rename_offline_account("OfficialSteve", "OtherName")
        self.assertFalse(ok)
        self.assertEqual(AM.get_active_username(), "OfficialSteve")


class TestLauncherAccountUI(AccountPersistenceTestBase):
    @classmethod
    def setUpClass(cls):
        import main as launcher_main
        cls.launcher_main = launcher_main
        cls.app = launcher_main.QApplication.instance() or launcher_main.QApplication([])

    def _create_window(self):
        with mock.patch.object(self.launcher_main.DiscordRPCManager, "init"):
            win = self.launcher_main.DorukLauncherApp()
        return win

    def test_selected_player_persists_across_restarts(self):
        AM = advanced_features.AccountManager
        AM.add_offline_account("dorukkdev")
        AM.add_offline_account("Wemmbu")
        AM.set_active_account("dorukkdev")

        # First launch
        win1 = self._create_window()
        self.assertEqual(win1.combo_accounts.currentData(), "dorukkdev")
        self.assertEqual(win1.config.get("username"), "dorukkdev")

        # Switch to Wemmbu via dropdown
        idx = win1.combo_accounts.findData("Wemmbu")
        self.assertGreaterEqual(idx, 0)
        win1.combo_accounts.setCurrentIndex(idx)
        self.assertEqual(win1.config.get("username"), "Wemmbu")
        self.assertEqual(AM.get_active_username(), "Wemmbu")
        win1.close()

        # Second launch (restart): MUST stay Wemmbu, NOT DorukPlayer!
        win2 = self._create_window()
        self.assertEqual(win2.combo_accounts.currentData(), "Wemmbu")
        self.assertEqual(win2.config.get("username"), "Wemmbu")
        self.assertIn("Wemmbu", win2.lbl_active_player.text())
        win2.close()

    def test_add_offline_player_updates_config_and_persists(self):
        win1 = self._create_window()
        self.assertIsNone(win1.combo_accounts.currentData())
        self.assertFalse(win1.btn_edit_acc.isEnabled())
        self.assertFalse(win1.btn_del_acc.isEnabled())

        win1.input_username.setText("YeniOyuncu")
        with mock.patch.object(self.launcher_main.QMessageBox, "information"):
            win1.on_add_offline_account()

        self.assertEqual(win1.input_username.text(), "")
        self.assertEqual(win1.combo_accounts.currentData(), "YeniOyuncu")
        self.assertEqual(win1.config.get("username"), "YeniOyuncu")
        self.assertTrue(win1.btn_edit_acc.isEnabled())
        self.assertTrue(win1.btn_del_acc.isEnabled())
        win1.close()

        # Restart launcher
        win2 = self._create_window()
        self.assertEqual(win2.combo_accounts.currentData(), "YeniOyuncu")
        self.assertEqual(win2.config.get("username"), "YeniOyuncu")
        win2.close()

    def test_typing_name_and_clicking_play_uses_typed_name(self):
        AM = advanced_features.AccountManager
        AM.add_offline_account("OldPlayer")

        win = self._create_window()
        win.input_username.setText("TypedHero")

        started_kwargs = {}

        class DummyWorker:
            def __init__(self, **kwargs):
                started_kwargs.update(kwargs)
                self.progress_signal = mock.MagicMock()
                self.status_signal = mock.MagicMock()
                self.log_signal = mock.MagicMock()
                self.error_signal = mock.MagicMock()
                self.finished_signal = mock.MagicMock()

            def start(self):
                pass

        with mock.patch.object(self.launcher_main, "WorkerThread", DummyWorker), \
             mock.patch.object(self.launcher_main.DiscordRPCManager, "update_playing"):
            win.on_launch_clicked()

        self.assertEqual(started_kwargs.get("username"), "TypedHero")
        self.assertEqual(win.combo_accounts.currentData(), "TypedHero")
        self.assertEqual(win.config.get("username"), "TypedHero")
        self.assertEqual(AM.get_active_username(), "TypedHero")
        win.close()

    def test_account_manager_dialog_crud_syncs_main_window(self):
        win = self._create_window()
        dlg = self.launcher_main.AccountManagerDialog(
            win,
            on_changed_cb=lambda: win.refresh_accounts_combo(sync_config=True)
        )

        # Add two players in dialog
        dlg.input_new_player.setText("Alpha")
        dlg._on_add()
        dlg.input_new_player.setText("Beta")
        dlg._on_add()
        self.assertEqual(win.combo_accounts.currentData(), "Beta")
        self.assertEqual(win.config.get("username"), "Beta")

        # Activate Alpha
        dlg.list_accounts.setCurrentRow(0)
        dlg._on_set_active()
        self.assertEqual(win.combo_accounts.currentData(), "Alpha")
        self.assertEqual(win.config.get("username"), "Alpha")

        # Rename Alpha -> AlphaPrime
        with mock.patch.object(self.launcher_main.QInputDialog, "getText", return_value=("AlphaPrime", True)):
            dlg._on_rename()
        self.assertEqual(win.combo_accounts.currentData(), "AlphaPrime")
        self.assertEqual(win.config.get("username"), "AlphaPrime")

        # Delete AlphaPrime -> switches to Beta
        with mock.patch.object(
            self.launcher_main.QMessageBox, "question",
            return_value=self.launcher_main.QMessageBox.StandardButton.Yes
        ):
            dlg._on_delete()
        self.assertEqual(win.combo_accounts.currentData(), "Beta")
        self.assertEqual(win.config.get("username"), "Beta")

        dlg.close()
        win.close()


if __name__ == "__main__":
    unittest.main()
