"""Offline synthetic demo. Uses a disposable database; never contacts Telegram."""
import json
import tempfile
from pathlib import Path
from core import Core

CASES = (
    ("ordinary disagreement", "I disagree with that proposal."),
    ("direct insult signal", "you are an idiot"),
    ("reported quotation", 'She said "you are an idiot".'),
)

def run_demo():
    with tempfile.TemporaryDirectory(prefix="antitroll-demo-") as directory:
        core = Core(Path(directory) / "demo.sqlite")
        results = []
        for mid, (case, text) in enumerate(CASES, 1):
            decision = core.ingest({"message": {
                "chat": {"id": -1}, "message_id": mid, "text": text
            }})
            moderation = decision["moderation"]
            results.append({
                "case": case,
                "signals": decision["signals"],
                "priority": moderation["priority"],
                "finding": moderation["finding"],
                "allowed_action": moderation["allowed_action"],
            })
        return results

if __name__ == "__main__":
    print(json.dumps(run_demo(), indent=2))
