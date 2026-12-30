import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import t3_settings as t3


class T3SettingsTests(unittest.TestCase):
    def test_capture_excludes_local_fields_at_every_depth(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "settings.json").write_text(json.dumps({
                "worktreesDirectory": "/private/project",
                "defaultAutoPull": True,
                "storageCleanup": {"worktreeAfterDays": 8, "local": "private"},
                "providerInstances": {"custom": {"token": "private"}},
                "sourceControlWritingStyle": {"mode": "conventional_commits", "prompt": "private"},
                "branchNamePrefix": "business",
                "defaultTheme": "private",
            }))
            (root / "client-settings.json").write_text(json.dumps({
                'voiceMicrophones': [{'deviceId': 'private'}],
                "speechCustomWords": ["private"],
                "threadDetailsItems": {"context": True, "private": True},
                "threadDetailsOrder": ["context", "private"],
                "diffLayout": {"private": "split"},
                "panelAnimationDurationMs": False,
                "unknown": "private",
            }))
            t3.capture(root, root)
            self.assertEqual(json.loads((root / "t3-settings.json").read_text()), {
                "defaultAutoPull": True, "storageCleanup": {"worktreeAfterDays": 8},
                "sourceControlWritingStyle": {"mode": "conventional_commits"},
            })
            self.assertEqual(json.loads((root / "t3-client-settings.json").read_text()), {
                "threadDetailsItems": {"context": True}, "threadDetailsOrder": ["context"],
            })

    def test_apply_keeps_local_state_and_is_idempotent(self):
        raw = json.dumps({"providerInstances": {"local": True}, "storageCleanup": {"local": 7}})
        snapshot = {"storageCleanup": {"worktreeAfterDays": 8}, "defaultTheme": "sky-chat-links"}
        result = t3.modify("settings.json", raw, snapshot)
        self.assertEqual(json.loads(result), {
            "providerInstances": {"local": True}, "defaultTheme": "sky-chat-links",
            "storageCleanup": {"local": 7, "worktreeAfterDays": 8},
        })
        self.assertEqual(t3.modify("settings.json", result, snapshot), result)
        self.assertEqual(json.loads(t3.modify("settings.json", "", snapshot)), snapshot)

    def test_new_thread_items_survive(self):
        raw = json.dumps({"threadDetailsOrder": ["local", "git"], "unknown": True})
        result = t3.modify("client-settings.json", raw, {"threadDetailsOrder": ["context", "git"]})
        self.assertEqual(json.loads(result), {"threadDetailsOrder": ["context", "git", "local"], "unknown": True})

    def test_unsafe_snapshot_or_malformed_input_fails(self):
        with self.assertRaises(ValueError):
            t3.modify("client-settings.json", "{}", {"speechCustomWords": []})
        with self.assertRaises(ValueError):
            t3.modify("settings.json", "not JSON", {})

    def test_missing_install_does_not_clear_snapshots(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "t3-settings.json"
            path.write_text("{}")
            t3.capture(Path(tmp), Path(tmp))
            self.assertEqual(path.read_text(), "{}")
            self.assertEqual(list(Path(tmp).iterdir()), [path])


if __name__ == "__main__":
    unittest.main()
