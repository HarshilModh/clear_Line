"""One command for the demo: clean state, a rehearsal, then the web app. No network needed.

Run: uv run --offline python demo.py
"""

import argparse
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import webbrowser
from pathlib import Path

import uvicorn
from pydantic import BaseModel
from rich.console import Console

from api import Workspace, create_app
from clearline.extract import Extractor
from clearline.resolve import Memory
from config import ROOT
from evals.run_eval import MODEL, evaluate

console = Console()


class Rehearsal(BaseModel):
    matched: int
    waiting: int
    rerun_writes: int
    wrong_auto: int
    missing_answers: int
    rules_automation: float
    model_automation: float

    @property
    def ready(self) -> bool:
        return not (self.rerun_writes or self.wrong_auto or self.missing_answers)


def replay() -> Extractor:
    """Recorded answers only, whatever the environment says."""
    return Extractor(mode="replay")


def rehearse() -> Rehearsal:
    """Run the whole pipeline twice and the evaluation, on a throwaway copy."""
    with tempfile.TemporaryDirectory() as folder:
        temp = Path(folder)
        memory = Memory(aliases=temp / "aliases.json", rules=temp / "rules.json",
                        cases=temp / "cases.json")
        work = Workspace(temp / "erp.db", temp / "audit.jsonl", memory, replay)
        work.run(fresh=True)
        rerun = work.run(fresh=False)
        summary = work.summary()
        report = evaluate(replay, holdout=temp / "none.json", memory=memory)
    rules, model = report.scores[0], next(s for s in report.scores if s.mode == MODEL)
    return Rehearsal(
        matched=summary["auto"], waiting=summary["exceptions"], rerun_writes=rerun["new_writes"],
        wrong_auto=sum(len(s.wrong_auto) for s in report.scores),
        missing_answers=model.missing_answers,
        rules_automation=rules.automation_rate, model_automation=model.automation_rate)


def build_web() -> None:
    """Rebuild the screen if the tools are installed, else use the last build."""
    built = (ROOT / "web" / "dist" / "index.html").exists()
    if shutil.which("npm") and (ROOT / "web" / "node_modules").is_dir():
        result = subprocess.run(["npm", "--prefix", str(ROOT / "web"), "run", "build"],
                                capture_output=True, text=True)
        if result.returncode == 0:
            return
        console.print(result.stdout + result.stderr, markup=False)
    elif built:
        return
    raise SystemExit("The web app is not built. With network, run: npm --prefix web install")


def port_is_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            probe.bind(("127.0.0.1", port))
        except OSError:
            return False
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description="Start the demo from a clean state.")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    if not port_is_free(args.port):
        sys.exit(f"Port {args.port} is in use. Stop the other server, or pass --port 8001.")

    build_web()
    result = rehearse()
    console.print(
        f"Rehearsal: {result.matched} matched, {result.waiting} to a person, "
        f"{result.rerun_writes} new writes on rerun.\n"
        f"Evaluation: {result.wrong_auto} wrong auto-matches. Automation "
        f"{result.rules_automation:.0%} with rules, {result.model_automation:.0%} with the model.")
    if not result.ready:
        console.print(f"[bold red]NOT READY[/] ({result.missing_answers} model answers missing)")
        sys.exit(1)

    app = create_app(make_extractor=replay)
    Workspace(ROOT / "erp.db", ROOT / "audit.jsonl", Memory(), replay).reset()
    address = f"http://127.0.0.1:{args.port}"
    console.print(f"[bold green]Ready.[/] Clean ledger, nothing learned. Open {address} "
                  "(Ctrl+C stops).")
    if not args.no_browser:
        threading.Timer(1.0, webbrowser.open, [address]).start()
    uvicorn.run(app, host="127.0.0.1", port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
