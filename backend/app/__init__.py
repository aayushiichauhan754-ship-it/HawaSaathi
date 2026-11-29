"""HawaSaathi backend application package."""

from typing import Any

__version__ = "1.0.0"

__all__ = ["__version__", "app", "create_app"]


def __getattr__(name: str) -> Any:
    """Lazily expose ``app`` and ``create_app`` to avoid circular imports at startup.

    Args:
        name: Attribute name requested on the ``app`` package.

    Returns:
        Resolved attribute from ``app.main``.

    Raises:
        AttributeError: When an unknown attribute is requested.
    """
    if name in ("app", "create_app"):
        from app import main

        return getattr(main, name)
    raise AttributeError(f"module 'app' has no attribute {name!r}")
