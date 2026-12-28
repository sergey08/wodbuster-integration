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


class MultipleBoxes(WodBusterError):
    """The account belongs to several boxes; the user must pick one."""

    def __init__(self, message="account has several boxes", choices=()):
        super().__init__(message)
        # Tuple of (host, label) pairs, hosts already validated.
        self.choices = tuple(choices)


class SessionExpired(WodBusterError):
    """The saved session is no longer valid."""


class Blocked(WodBusterError):
    """A challenge (for example Cloudflare) blocked the request."""


class Unreachable(WodBusterError):
    """The platform could not be reached."""


class UnexpectedResponse(WodBusterError):
    """The platform returned something we do not understand."""
