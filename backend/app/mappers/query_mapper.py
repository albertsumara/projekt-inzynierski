from app.db.queries.common import FilterOperator
from app.db.queries.common import NumberFilter as QueryNumberFilter
from app.db.queries.common import SortOrder as QuerySortOrder
from app.schemas.common.filter import NumberFilter
from app.schemas.common.sort import SortOrder


class QueryMapper:
    @staticmethod
    def to_number_filter(data: NumberFilter | None) -> QueryNumberFilter | None:
        if data is None:
            return None
        return QueryNumberFilter(
            operator=FilterOperator(data.operator.value),
            value=data.value,
        )

    @staticmethod
    def to_sort_order(data: SortOrder | None) -> QuerySortOrder:
        if data is None:
            return QuerySortOrder.ASC
        return QuerySortOrder(data.value)
