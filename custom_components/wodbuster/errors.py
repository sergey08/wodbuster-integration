"""Errors for the WodBuster client."""


class WodBusterError(Exception):
    """Base error."""


class ConfigError(WodBusterError):
    """Invalid configuration (for example a bad box host)."""


class LoginRejected(WodBusterError):
    """The platform rejected the email/password pair."""

    def __init__(self, message="login rejected", attempts_left=None):
        super().__init__(message)
        self.attempts_left = attempts_left


class BoxNotFound(WodBusterError):
    """The box could not be detected automatically."""


class SessionExpired(WodBusterError):
    """The saved session is no longer valid."""


class Blocked(WodBusterError):
    """A challenge (for example Cloudflare) blocked the request."""


class Unreachable(WodBusterError):
    """The platform could not be reached."""


class UnexpectedResponse(WodBusterError):
    """The platform returned something we do not understand."""
