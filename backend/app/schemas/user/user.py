from pydantic import BaseModel


class User(BaseModel):
    """A user from the seed file. Seeding registers it like the API does."""

    name: str
    password: str
