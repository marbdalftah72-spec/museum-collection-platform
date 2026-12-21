"""Typed exception hierarchy for the museum platform."""


class MuseumError(Exception):
    """Base class for every domain error raised by the platform."""

    status_code = 400


class ValidationError(MuseumError):
    """Input failed validation (bad field, bad range, bad format)."""

    status_code = 422


class NotFoundError(MuseumError):
    """A referenced record does not exist."""

    status_code = 404


class ConflictError(MuseumError):
    """The request conflicts with current state (overlap, duplicate)."""

    status_code = 409


class CapacityError(ConflictError):
    """A gallery, exhibition or booking capacity would be exceeded."""
