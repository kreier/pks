"""Allow invoking the PKS CLI via `python -m pks`."""

from pks.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
