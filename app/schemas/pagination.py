from typing import TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class PaginatedResponse[T](BaseModel):
    """Generic paginated response schema.

    Attributes:
        items: List of items for the current page.
        total: Total number of items across all pages.
        page: Current page number (1-indexed).
        size: Number of items per page.
        pages: Total number of pages.
        has_next: Whether there is a next page.
        has_previous: Whether there is a previous page.
    """

    items: list[T]
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    size: int = Field(ge=1)
    pages: int = Field(ge=0)
    has_next: bool
    has_previous: bool

    model_config = ConfigDict(from_attributes=True)
