"""
Load variables from a local ``.env`` file (never commit ``.env``).

Import this module first in each script so ``os.environ`` is populated
before Click / OpenJarvis read configuration.
"""

from __future__ import annotations

from pathlib import Path

_ENV_FILE = Path(__file__).resolve().parent / ".env"


def load_dotenv_file() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv(_ENV_FILE, override=False)


# Run on import so CLI ``envvar=`` and OpenJarvis see values.
load_dotenv_file()
