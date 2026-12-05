"""Automated tests for Horizon 26.3 discovery, auto-install, resource prep, and launch."""

import hashlib
import json
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import launcher_core


HORIZON_PRESET = next(p for p in launcher_core.VERSIONS_PRESETS if p["loader"] == "horizon")


class TestHorizonSupport(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp_dir.name)
        self.data_dir = self.base / ".doruklauncher"
        self.mc_dir = self.data_dir / ".minecraft"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.mc_dir.mkdir(parents=True, exist_ok=True)

        self.patchers = [
            mock.patch.object(launcher_core, "DATA_DIR", self.data_dir),
            mock.patch.object(launcher_core, "CONFIG_FILE", self.data_dir / "config.json"),
            mock.patch.object(launcher_core, "MINECRAFT_DIR", self.mc_dir),
            # Isolate from host machine's /home/admin/mc-cEdition and ~/.local/share/horizon
            mock.patch.object(
                launcher_core,
                "_candidate_horizon_roots",
                lambda preset: [self.data_dir / "instances" / preset["instance_name"]],
            ),
        ]
        for p in self.patchers:
            p.start()

    def tearDown(self):
        for p in reversed(self.patchers):
            p.stop()
        self.tmp_dir.cleanup()

    def test_select_horizon_asset_name_by_platform(self):
        self.assertEqual(launcher_core._select_horizon_asset_name("win32", "AMD64"), "horizon-windows-x64.zip")
        self.assertEqual(launcher_core._select_horizon_asset_name("win32", "ARM64"), "horizon-windows-arm64.zip")
        self.assertEqual(launcher_core._select_horizon_asset_name("linux", "x86_64"), "horizon-linux-x86_64.tar.gz")
        self.assertEqual(launcher_core._select_horizon_asset_name("darwin", "arm64"), "horizon-macos-arm64.zip")
        self.assertEqual(launcher_core._select_horizon_asset_name("darwin", "x86_64"), "horizon-macos-x64.zip")

    def test_resolve_horizon_download_url_prefers_stable_then_nightly(self):
        catalog = [
            {
                "tag_name": "nightly",
                "draft": False,
                "assets": [
                    {"name": "horizon-windows-x64.zip", "browser_download_url": "https://dl.playhorizon.dev/nightly/horizon-windows-x64.zip"},
                    {"name": "horizon-windows-arm64.zip", "browser_download_url": "https://dl.playhorizon.dev/nightly/horizon-windows-arm64.zip"},
                ],
            },
            {
                "tag_name": "v0.2.97",
                "draft": False,
                "assets": [
                    {"name": "horizon-windows-x64.zip", "browser_download_url": "https://dl.playhorizon.dev/v0.2.97/horizon-windows-x64.zip"},
                ],
            },
        ]
        url, tag = launcher_core._resolve_horizon_download_url("horizon-windows-x64.zip", releases_data=catalog)
        self.assertEqual(tag, "v0.2.97")
        self.assertIn("/v0.2.97/horizon-windows-x64.zip", url)

        url2, tag2 = launcher_core._resolve_horizon_download_url("horizon-windows-arm64.zip", releases_data=catalog)
        self.assertEqual(tag2, "nightly")
        self.assertIn("/nightly/horizon-windows-arm64.zip", url2)

    def test_find_horizon_requires_both_binary_and_prepared_resources(self):
        inst_dir = self.data_dir / "instances" / HORIZON_PRESET["instance_name"]
        inst_dir.mkdir(parents=True, exist_ok=True)
        exe_name = launcher_core._horizon_exe_name("horizon-client")

        # Neither binary nor resources exist
        self.assertIsNone(launcher_core.get_installed_loader_version_id(HORIZON_PRESET))

        # Binary exists, resources missing -> still not ready
        (inst_dir / exe_name).write_bytes(b"fake-bin")
        self.assertIsNone(launcher_core.get_installed_loader_version_id(HORIZON_PRESET))

        # Both binary and horizon-resources.json exist -> ready!
        res_dir = inst_dir / ".local" / "horizon-client" / "26.3"
        res_dir.mkdir(parents=True, exist_ok=True)
        (res_dir / "horizon-resources.json").write_text("{}", encoding="utf-8")
        self.assertEqual(launcher_core.get_installed_loader_version_id(HORIZON_PRESET), "horizon-26.3")

    def test_extract_horizon_archive_flattens_wrapper_and_preserves_saves(self):
        inst_dir = self.data_dir / "instances" / HORIZON_PRESET["instance_name"]
        saves_dir = inst_dir / "saves" / "MyWorld"
        saves_dir.mkdir(parents=True, exist_ok=True)
        (saves_dir / "level.dat").write_bytes(b"precious-save")
        (inst_dir / "options.txt").write_text("fov:90\n", encoding="utf-8")

        archive = self.base / "horizon-windows-x64.zip"
        with zipfile.ZipFile(archive, "w") as zf:
            zf.writestr("horizon-windows-x64/horizon-client.exe", b"client-exe")
            zf.writestr("horizon-windows-x64/horizon-prepare.exe", b"prepare-exe")
            zf.writestr("horizon-windows-x64/research-lock.json", "{}")
            zf.writestr("horizon-windows-x64/options.txt", "fov:70\n")

        launcher_core._extract_horizon_archive(archive, inst_dir)

        self.assertTrue((inst_dir / "horizon-client.exe").is_file())
        self.assertTrue((inst_dir / "horizon-prepare.exe").is_file())
        self.assertTrue((inst_dir / "research-lock.json").is_file())
        # User saves & options preserved
        self.assertEqual((saves_dir / "level.dat").read_bytes(), b"precious-save")
        self.assertEqual((inst_dir / "options.txt").read_text(encoding="utf-8"), "fov:90\n")

    def test_install_horizon_preset_end_to_end_mocked(self):
        inst_dir = self.data_dir / "instances" / HORIZON_PRESET["instance_name"]
        client_name = launcher_core._horizon_exe_name("horizon-client")
        prepare_name = launcher_core._horizon_exe_name("horizon-prepare")

        fake_srv_bytes = b"mock-minecraft-26.3-server-jar"
        fake_srv_sha1 = hashlib.sha1(fake_srv_bytes).hexdigest()

        def fake_download(url, dest_path, progress_cb=None, start_pct=0, end_pct=100):
            dest_path.parent.mkdir(parents=True, exist_ok=True)
            if "horizon-" in str(dest_path.name):
                with zipfile.ZipFile(dest_path, "w") as zf:
                    zf.writestr(f"horizon-pkg/{client_name}", b"client")
                    zf.writestr(f"horizon-pkg/{prepare_name}", b"prepare")
                    zf.writestr("horizon-pkg/research-lock.json", "{}")
            else:
                dest_path.write_bytes(fake_srv_bytes)
            if progress_cb:
                progress_cb(end_pct)

        def fake_install_mc(mc_ver, mc_dir, callback=None):
            vdir = Path(mc_dir) / "versions" / mc_ver
            vdir.mkdir(parents=True, exist_ok=True)
            (vdir / f"{mc_ver}.jar").write_bytes(b"client-jar")
            (vdir / f"{mc_ver}.json").write_text(
                json.dumps({
                    "id": mc_ver,
                    "downloads": {
                        "server": {
                            "url": "https://piston-data.mojang.com/fake/server.jar",
                            "sha1": fake_srv_sha1,
                        }
                    },
                }),
                encoding="utf-8",
            )

        ran_cmds = []

        def fake_run_prepare(cmd, cwd, java_exe, log_cb):
            ran_cmds.append(cmd)
            if "--prepare" in cmd:
                res_dir = Path(cwd) / ".local" / "horizon-client" / "26.3"
                res_dir.mkdir(parents=True, exist_ok=True)
                (res_dir / "horizon-resources.json").write_text("{}", encoding="utf-8")
            return 0, ["ok"]

        logs = []
        with mock.patch.object(launcher_core, "_select_horizon_asset_name", return_value="horizon-windows-x64.zip"), \
             mock.patch.object(launcher_core, "_resolve_horizon_download_url", return_value=("https://dl.playhorizon.dev/v0.2.97/horizon-windows-x64.zip", "v0.2.97")), \
             mock.patch.object(launcher_core, "_stream_download_file", side_effect=fake_download), \
             mock.patch.object(launcher_core.mll.install, "install_minecraft_version", side_effect=fake_install_mc), \
             mock.patch.object(launcher_core, "ensure_java_runtime", return_value="/fake/java25/bin/java"), \
             mock.patch.object(launcher_core, "_run_horizon_prepare_cmd", side_effect=fake_run_prepare):
            ver_id = launcher_core.install_preset(
                HORIZON_PRESET,
                progress_callback=lambda _p: None,
                status_callback=lambda _s: None,
                java_path="",
                log_callback=logs.append,
            )

        self.assertEqual(ver_id, "horizon-26.3")
        self.assertEqual(launcher_core.get_installed_loader_version_id(HORIZON_PRESET), "horizon-26.3")
        self.assertTrue((inst_dir / client_name).is_file())
        self.assertTrue((inst_dir / ".local" / "horizon-client" / "26.3" / "horizon-resources.json").is_file())
        self.assertEqual(len(ran_cmds), 2)
        self.assertIn("--prepare", ran_cmds[0])
        self.assertIn("sounds", ran_cmds[1])


if __name__ == "__main__":
    unittest.main()
