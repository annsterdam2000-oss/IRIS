"""Allow IRIS to be launched as a Python module."""

from iris.main import main


if __name__ == "__main__":
    raise SystemExit(main())
