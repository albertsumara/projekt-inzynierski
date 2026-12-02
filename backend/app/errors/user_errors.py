class UserError(Exception):
    """Base exception for user errors."""


class UserDbError(UserError):
    """Base exception for user database errors."""


class UserNotFoundError(UserDbError):
    """Raised when a user with the given ID does not exist."""


class UsersProductNotFoundError(UserDbError):
    """Raised when a user's product with the given ID does not exist."""


class UsersMealNotFoundError(UserDbError):
    """Raised when a user's meal with the given ID does not exist."""


class UsersProfileNotFoundError(UserDbError):
    """Raised when the user has not filled in their profile yet."""


class UsersGoalNotFoundError(UserDbError):
    """Raised when the user has no nutrition goal (for the given day)."""


class UsersGoalConflictError(UserDbError):
    """Raised when another request changed the active goal at the same time."""


class UsersWeightNotFoundError(UserDbError):
    """Raised when a user's weight entry with the given ID does not exist."""


class UsersWeightAlreadyExistsError(UserDbError):
    """Raised when the user already has a weight entry for today."""


class UsersSummaryRangeError(UserError):
    """Raised when the requested summary date range is invalid."""
