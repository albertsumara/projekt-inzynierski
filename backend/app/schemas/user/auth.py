from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

USERNAME_MIN_LENGTH = 3
USERNAME_MAX_LENGTH = 50
PASSWORD_MIN_LENGTH = 6

# Latin letters, digits and "_"; must start with a letter. Spaces around are trimmed
# before the length and pattern checks.
Username = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=USERNAME_MIN_LENGTH,
        max_length=USERNAME_MAX_LENGTH,
        pattern=r"^[A-Za-z][A-Za-z0-9_]*$",
    ),
]


class RegisterRequest(BaseModel):
    name: Username
    password: str = Field(min_length=PASSWORD_MIN_LENGTH)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class AuthUserResponse(BaseModel):
    id: int
    name: str
