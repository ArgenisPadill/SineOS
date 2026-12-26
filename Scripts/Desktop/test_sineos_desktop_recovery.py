#!/usr/bin/env python3
"""Isolated acceptance tests for SDE Alpha 0.1 recovery primitives."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("sineos-desktop-recovery.py")
SPEC = importlib.util.spec_from_file_location("sineos_desktop_recovery", SCRIPT)
RECOVERY = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(RECOVERY)


class RecoveryAcceptance(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="sineos-sde-test-")
        self.base = Path(self.temp.name)
        self.root = self.base / "root"
        self.root.mkdir()
        (self.root / ".sineos-isolated-test-root").write_text(
            "SDE Alpha 0.1 isolated ownership test", encoding="utf-8"
        )
        self.ledger = self.base / "state/ownership.json"

    def tearDown(self) -> None:
        self.temp.cleanup()

    def source(self, name: str, data: str) -> Path:
        path = self.base / name
        path.write_text(data, encoding="utf-8")
        return path

    def apply(self, path: str, data: str, severity: str = "minor") -> None:
        source = self.source("source-" + path.replace("/", "_"), data)
        RECOVERY.ownership_apply(self.root, self.ledger, "test", path, "owned",
                                 "copy", source, severity)

    def test_owned_uninstall_and_observed(self) -> None:
        (self.root / "existing").write_text("original")
        self.apply("existing", "applied")
        self.apply("new", "created")
        (self.root / "observed").write_text("leave unchanged")
        RECOVERY.ownership_record(self.root, self.ledger, "test", "observed",
                                  "observed", "none", None, "minor")
        result = RECOVERY.ownership_uninstall(self.root, self.ledger)
        self.assertEqual(result["operation"], "uninstall")
        self.assertEqual((self.root / "existing").read_text(), "original")
        self.assertFalse((self.root / "new").exists())
        self.assertEqual((self.root / "observed").read_text(), "leave unchanged")

    def test_managed_block_restores_previous_and_preserves_external_edits(self) -> None:
        old = "# BEGIN SINEOS MANAGED BLOCK\nSDE=old\n# END SINEOS MANAGED BLOCK"
        shared = self.root / "shared"
        shared.write_text("before\n" + old + "\nafter\n")
        source = self.source("block", "# BEGIN SINEOS MANAGED BLOCK\nSDE=new\n# END SINEOS MANAGED BLOCK")
        RECOVERY.ownership_apply(self.root, self.ledger, "test", "shared",
                                 "managed-block", "replace-block", source, "minor")
        shared.write_text(shared.read_text().replace("after", "after-user-edit"))
        self.assertEqual(RECOVERY.ownership_check(self.root, self.ledger)["status"], "clean")
        RECOVERY.ownership_rollback(self.root, self.ledger)
        self.assertEqual(shared.read_text(), "before\n" + old + "\nafter-user-edit\n")

    def test_minor_conflict_snapshots_and_continues(self) -> None:
        (self.root / "first").write_text("before-1")
        (self.root / "second").write_text("before-2")
        self.apply("first", "applied-1", "minor")
        self.apply("second", "applied-2")
        (self.root / "first").write_text("manual edit")
        self.assertEqual(RECOVERY.ownership_check(self.root, self.ledger)["conflict_count"], 1)
        result = RECOVERY.ownership_rollback(self.root, self.ledger)
        self.assertEqual(result["status"], "complete")
        self.assertEqual((self.root / "first").read_text(), "manual edit")
        self.assertEqual((self.root / "second").read_text(), "before-2")
        self.assertTrue((self.root / result["conflicts"][0]["snapshot"]).is_file())

    def test_conflict_snapshot_refuses_symlink_directory(self) -> None:
        (self.root / "file").write_text("before")
        self.apply("file", "applied")
        (self.root / "file").write_text("manual edit")
        outside = self.base / "outside"
        outside.mkdir()
        (self.root / ".sineos-conflicts").symlink_to(outside, target_is_directory=True)
        with self.assertRaises(RECOVERY.RecoveryError):
            RECOVERY.ownership_rollback(self.root, self.ledger)
        self.assertEqual((self.root / "file").read_text(), "manual edit")
        self.assertEqual(list(outside.iterdir()), [])

    def test_important_and_critical_conflicts_stop(self) -> None:
        for severity, status in (("important", "stopped_important_needs_validation"),
                                 ("critical", "stopped_critical")):
            with self.subTest(severity=severity):
                (self.root / "first").write_text("before")
                (self.root / "later").write_text("later-before")
                self.apply("first", "applied", severity)
                self.apply("later", "later-applied")
                (self.root / "first").write_text("manual edit")
                result = RECOVERY.ownership_rollback(self.root, self.ledger)
                self.assertEqual(result["status"], status)
                self.assertEqual((self.root / "later").read_text(), "later-applied")
                for item in self.root.iterdir():
                    if item.name == ".sineos-isolated-test-root":
                        continue
                    if item.is_dir():
                        shutil.rmtree(item)
                    else:
                        item.unlink()
                self.ledger.unlink(missing_ok=True)
                shutil.rmtree(self.base / "state", ignore_errors=True)

    def test_duplicate_apply_and_invalid_markers_fail_without_overwrite(self) -> None:
        self.apply("one", "first")
        with self.assertRaises(RECOVERY.RecoveryError):
            self.apply("one", "second")
        shared = self.root / "shared"
        shared.write_text("# BEGIN SINEOS MANAGED BLOCK\nincomplete")
        source = self.source("valid-block", "# BEGIN SINEOS MANAGED BLOCK\nSDE=x\n# END SINEOS MANAGED BLOCK")
        with self.assertRaises(RECOVERY.RecoveryError):
            RECOVERY.ownership_apply(self.root, self.ledger, "test", "shared",
                                     "managed-block", "merge", source, "minor")
        self.assertEqual(shared.read_text(), "# BEGIN SINEOS MANAGED BLOCK\nincomplete")
        with self.assertRaises(RECOVERY.RecoveryError):
            RECOVERY.ownership_apply(self.root, self.ledger, "test", "../outside",
                                     "owned", "copy", source, "minor")

    def test_ownership_operations_refuse_paths_outside_temp(self) -> None:
        with self.assertRaises(RECOVERY.RecoveryError):
            RECOVERY.ownership_check(Path.home(), self.ledger)
        with self.assertRaises(RECOVERY.RecoveryError):
            RECOVERY.require_temp_path(Path.home() / "ownership.json", "Ledger")
        with self.assertRaises(RECOVERY.RecoveryError):
            RECOVERY.shadow_restore(self.base / "missing-backup", Path.home() / "sineos-restore")

    def test_shadow_restore_resume_and_journal_validation(self) -> None:
        backup = self.make_backup()
        target = self.base / "restore"
        RECOVERY.shadow_restore(backup, target, stop_after=1)
        RECOVERY.shadow_restore(backup, target)
        state = json.loads((target / "restore-state.json").read_text())
        self.assertEqual(state["status"], "complete")
        self.assertEqual((target / "xfce/config.xml").read_text(), "config")
        self.assertEqual(os.readlink(target / "xfce/link"), "config.xml")

        corrupt = self.base / "corrupt"
        corrupt.mkdir()
        journal = corrupt / "restore-state.json"
        journal.write_text("{broken")
        with self.assertRaises(RECOVERY.RecoveryError):
            RECOVERY.shadow_restore(backup, corrupt)
        self.assertEqual(journal.read_text(), "{broken")

    def test_shadow_restore_rejects_symlink_parent(self) -> None:
        backup = self.make_backup()
        target, outside = self.base / "linked", self.base / "outside"
        target.mkdir(); outside.mkdir()
        (target / "xfce").symlink_to(outside, target_is_directory=True)
        manifest_hash = hashlib.sha256((backup / "manifest.json").read_bytes()).hexdigest()
        (target / "restore-state.json").write_text(json.dumps({
            "schema_version": 1, "backup_manifest_sha256": manifest_hash,
            "status": "in_progress", "completed": [],
        }))
        with self.assertRaises(RECOVERY.RecoveryError):
            RECOVERY.shadow_restore(backup, target)
        self.assertEqual(list(outside.iterdir()), [])

    def make_backup(self) -> Path:
        backup = self.base / "backup"
        backup.mkdir(mode=0o700)
        (backup / "xfce").mkdir()
        (backup / "xfce/config.xml").write_text("config")
        (backup / "xfce/link").symlink_to("config.xml")
        uid, gid = os.getuid(), os.getgid()
        common = {"component": "xfce", "mode": 0o600, "uid": uid, "gid": gid,
                  "restore_method": "copy", "priority": 1}
        entries = [
            {**common, "backup_path": "xfce", "type": "directory", "mode": 0o700},
            {**common, "backup_path": "xfce/config.xml", "type": "file",
             "sha256": hashlib.sha256(b"config").hexdigest()},
            {**common, "backup_path": "xfce/link", "type": "symlink",
             "target": "config.xml", "mode": 0o777},
        ]
        components = [{"name": name, "required": True, "status": "copied"}
                      for name in ("xfce", "lightdm")]
        (backup / "manifest.json").write_text(json.dumps({
            "schema_version": 1, "entries": entries, "components": components,
        }))
        (backup / "README.md").write_text("test")
        (backup / "checksums.sha256").write_text(
            f"{hashlib.sha256(b'config').hexdigest()}  xfce/config.xml\n"
        )
        for name in ("README.md", "manifest.json", "checksums.sha256"):
            os.chmod(backup / name, 0o600)
        return backup


if __name__ == "__main__":
    unittest.main(verbosity=2)
