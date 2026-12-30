"""Run the demo: NFA groups, catastrophic backtracking, grep, diagram."""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from regexengine.demo import run_demo

if __name__ == "__main__":
    run_demo()
