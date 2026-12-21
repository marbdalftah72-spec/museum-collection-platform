"""Allow ``python -m museum_collection``."""
from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
