"""Runs every offline test of Recoup Money (tests/test_*.py). No game needed.

    pip install lupa
    python tests/run_all.py            exit code 0 = all passed

Each test loads the mod's real script into Lua 5.1 (lupa) on a stand-in for the game (tests/harness.py) and
checks one or more numbered requirements of docs/specs; the check messages name their IDs.
"""
import importlib
import pathlib
import sys
import traceback

sys.dont_write_bytecode = True  # no __pycache__ in the repo
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import harness  # noqa: E402


def main():
    for path in sorted(HERE.glob("test_*.py")):
        importlib.import_module(path.stem)
    failed = 0
    for fn in harness.TESTS:
        try:
            fn()
            print(f"ok    {fn.__module__}.{fn.__name__}")
        except Exception as e:  # a Lua error in the mod is a failed test too
            failed += 1
            print(f"FAIL  {fn.__module__}.{fn.__name__}: {e}")
            if "-v" in sys.argv:
                traceback.print_exc()
    print(f"\n{len(harness.TESTS) - failed} of {len(harness.TESTS)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
