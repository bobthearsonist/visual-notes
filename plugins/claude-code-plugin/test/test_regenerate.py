"""Run the hook the way a client does: event JSON on stdin, result on stdout."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parents[1] / "hooks" / "run-regenerate-visual.sh"
LOOSE = {
    "title": "Garden plan → spring",
    "count": 2,
    "nodes": [
        {"data": {"id": "Seed Tray", "label": "Seed tray"}, "classes": "task active"},
        {"data": {"id": "Raised Bed", "label": "Raised bed"}, "classes": "system context"},
    ],
    "edges": [{"data": {"source": "Seed Tray", "target": "Raised Bed", "label": "moves to"}}],
}


class HookTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.vault = Path(tmp.name)
        (self.vault / ".obsidian").mkdir()
        self.sidecar = self.vault / "2026-01-02 garden-overview.json"

    def run_hook(self, event, tool, **tool_input):
        payload = {"hook_event_name": event, "tool_name": tool, "tool_input": tool_input}
        env = {**os.environ, "CLAUDE_PLUGIN_OPTION_VISUAL_NOTES_ENABLED": "true"}
        result = subprocess.run(
            ["bash", str(HOOK), event],
            input=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            capture_output=True, env=env, check=True,
        )
        return json.loads(result.stdout)["hookSpecificOutput"] if result.stdout else None

    def conformed_text(self):
        out = self.run_hook("PreToolUse", "Write", file_path=str(self.sidecar), content=json.dumps(LOOSE))
        return out["updatedInput"]["content"]

    def test_write_is_conformed_before_it_reaches_the_disk(self):
        out = self.run_hook("PreToolUse", "Write", file_path=str(self.sidecar), content=json.dumps(LOOSE))

        self.assertEqual(out["hookEventName"], "PreToolUse")
        self.assertNotIn("permissionDecision", out)
        self.assertEqual(out["updatedInput"]["file_path"], str(self.sidecar))
        graph = json.loads(out["updatedInput"]["content"])
        self.assertTrue(graph["_pinned"])
        self.assertNotIn("count", graph)
        self.assertEqual(graph["title"], LOOSE["title"])
        self.assertEqual([n["data"]["id"] for n in graph["nodes"]], ["seed-tray", "raised-bed"])
        self.assertFalse(self.sidecar.exists())

    def test_conformed_sidecar_is_not_written_again(self):
        text = self.conformed_text()
        self.sidecar.write_text(text, encoding="utf-8")
        before = self.sidecar.stat().st_mtime_ns

        self.assertIsNone(self.run_hook("PreToolUse", "Write", file_path=str(self.sidecar), content=text))
        self.assertIsNone(self.run_hook("PostToolUse", "Write", file_path=str(self.sidecar), content=text))
        self.assertEqual(self.sidecar.stat().st_mtime_ns, before)

    def test_edit_is_replaced_by_one_conformed_edit(self):
        text = self.conformed_text()
        self.sidecar.write_text(text, encoding="utf-8")
        out = self.run_hook("PreToolUse", "Edit", file_path=str(self.sidecar),
                            old_string='"id": "raised-bed"', new_string='"id": "Cold Frame"')

        updated = out["updatedInput"]
        self.assertEqual(updated["old_string"], text)
        self.assertIn('"id": "cold-frame"', updated["new_string"])

    def test_edit_that_conforms_or_would_fail_is_left_alone(self):
        self.sidecar.write_text(self.conformed_text(), encoding="utf-8")
        for old in ('"label": "Seed tray"', "not in the file", '"classes"'):
            with self.subTest(old=old):
                self.assertIsNone(self.run_hook("PreToolUse", "Edit", file_path=str(self.sidecar),
                                                old_string=old, new_string='"label": "Tray"'))

    def test_post_run_still_conforms_a_loose_file(self):
        self.sidecar.write_text(json.dumps(LOOSE), encoding="utf-8")
        out = self.run_hook("PostToolUse", "Write", file_path=str(self.sidecar))
        self.assertIn("pinned", out["additionalContext"])
        self.assertTrue(json.loads(self.sidecar.read_text(encoding="utf-8"))["_pinned"])

    def test_invalid_json_and_files_out_of_scope_are_left_alone(self):
        self.assertIsNone(self.run_hook("PreToolUse", "Write", file_path=str(self.sidecar), content="{"))
        self.assertIsNone(self.run_hook("PreToolUse", "Write", file_path=str(self.vault / "data.json"),
                                        content=json.dumps(LOOSE)))
        with tempfile.TemporaryDirectory() as outside:
            self.assertIsNone(self.run_hook("PreToolUse", "Write", file_path=f"{outside}/x-overview.json",
                                            content=json.dumps(LOOSE)))


if __name__ == "__main__":
    unittest.main()
