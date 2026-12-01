from pydantic import BaseModel


class Token(BaseModel):
    """Response schema for authentication token.

    Attributes:
        access_token: JWT access token for Bearer authentication.
        token_type: Token type (always "bearer" for this API).
    """
    access_token: str
    token_type: str
