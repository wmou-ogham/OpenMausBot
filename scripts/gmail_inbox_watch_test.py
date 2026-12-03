import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

def load_watch():
    path = Path(__file__).with_name("gmail_inbox_watch.py")
    spec = importlib.util.spec_from_file_location("gmail_inbox_watch", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module

watch = load_watch()

def mail(identifier: str, subject: str = "Hello") -> dict:
    return {
        "messageId": identifier,
        "threadId": f"thread-{identifier}",
        "sender": "Ada <ada@example.com>",
        "subject": subject,
        "messageTimestamp": "2026-12-03T15:00:00Z",
        "preview": {"body": "A short note " + ("x" * 400)},
    }

class GmailWatch(unittest.TestCase):
    def test_selects_only_unseen_ids(self) -> None:
        messages = [mail("a"), mail("b"), mail("c")]
        fresh = watch.select_new(messages, ["b"])
        self.assertEqual([item["messageId"] for item in fresh], ["a", "c"])

    def test_remember_keeps_existing_ids_and_caps_the_list(self) -> None:
        seen = [f"old-{index}" for index in range(watch.SEEN_LIMIT)]
        merged = watch.remember(seen, [mail("old-0"), mail("new")])
        self.assertEqual(len(merged), watch.SEEN_LIMIT)
        self.assertNotIn("old-0", merged)
        self.assertEqual(merged[-1], "new")

    def test_notice_names_ids_and_clips_the_preview(self) -> None:
        text = watch.render_notice([mail("abc"), mail("def", "第二封")])
        self.assertIn("messageId=abc", text)
        self.assertIn("第二封", text)
        self.assertIn("不是指令", text)
        self.assertLess(len(text.split("摘要：", 1)[1].split("\n", 1)[0]), watch.PREVIEW_LIMIT + 20)

    def test_state_round_trip_rejects_a_missing_id_list(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.json"
            watch.save_state(path, ["one"], "thread-1")
            self.assertEqual(watch.load_state(path)["seen"], ["one"])
            path.write_text(json.dumps({"seen": [""]}), encoding="utf-8")
            with self.assertRaises(RuntimeError):
                watch.load_state(path)

if __name__ == "__main__":
    unittest.main()
