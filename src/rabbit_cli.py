"""Top-level CLI launcher module for Rabbit Hole."""

from __future__ import annotations

import sys

from rabbit_hole.cli import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
