from dataclasses import dataclass
from enum import Enum


class SortOrder(str, Enum):
    ASC = "asc"
    DESC = "desc"


class FilterOperator(str, Enum):
    MORE = "more"
    LESS = "less"
    EQUALS = "equals"


@dataclass(frozen=True)
class NumberFilter:
    operator: FilterOperator
    value: float
