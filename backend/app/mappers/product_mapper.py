from app.db.models import IngredientsDb, ProductDb
from app.db.queries.product_query import ProductQuery, ProductSortColumn
from app.mappers.query_mapper import QueryMapper
from app.schemas.product.ingredients import Ingredients
from app.schemas.product.ingredients import Ingredients as IngredientsResponse
from app.schemas.product.product import (
    AddProductRequest,
    ListProductsRequest,
    ListProductsResponse,
    ProductFilters,
    ProductResponse,
)
from app.schemas.product.recognition import RecognizedProduct, RecognizeProductResponse


class ProductMapper:
    @staticmethod
    def to_product_query(request: ListProductsRequest) -> ProductQuery:
        filters = request.filters or ProductFilters()
        sort = request.sort

        return ProductQuery(
            id=filters.id,
            id_ml=filters.id_ml,
            calories=QueryMapper.to_number_filter(filters.calories),
            protein=QueryMapper.to_number_filter(filters.protein),
            carbs=QueryMapper.to_number_filter(filters.carbs),
            fat=QueryMapper.to_number_filter(filters.fat),
            average_size=QueryMapper.to_number_filter(filters.average_size),
            shelf_life=QueryMapper.to_number_filter(filters.shelf_life),
            sort_by=ProductSortColumn(sort.field.value) if sort else None,
            sort_order=QueryMapper.to_sort_order(sort.order if sort else None),
        )

    @staticmethod
    def to_product_response(data: ProductDb) -> ProductResponse:
        return ProductResponse(
            id=data.id,
            id_ml=data.id_ml,
            name=data.name,
            measurement_type=data.measurement_type,
            ingredients=ProductMapper.to_ingredients_response(data.ingredients),
        )

    @staticmethod
    def to_ingredients_response(ingredients: IngredientsDb) -> IngredientsResponse:
        return IngredientsResponse(
            calories=ingredients.calories,
            protein=ingredients.protein,
            carbs=ingredients.carbs,
            fat=ingredients.fat,
            average_size=ingredients.average_size,
            shelf_life=ingredients.shelf_life,
        )

    @staticmethod
    def to_list_products_response(
        products: list[ProductDb],
    ) -> ListProductsResponse:
        return ListProductsResponse(
            products=[
                ProductMapper.to_product_response(product) for product in products
            ]
        )

    @staticmethod
    def to_recognition_response(
        filename: str | None, recognitions: list[RecognizedProduct]
    ):
        return RecognizeProductResponse(
            filename=filename or "uploaded-image",
            recognitions=recognitions,
        )

    @staticmethod
    def to_recognition(
        product: ProductDb,
        confidence: float,
    ) -> RecognizedProduct:
        return RecognizedProduct(
            id=product.id,
            name=product.name,
            confidence=confidence,
        )

    @staticmethod
    def to_ingredients_db(data: Ingredients) -> IngredientsDb:
        return IngredientsDb(
            calories=round(data.calories, 2),
            protein=round(data.protein, 2),
            carbs=round(data.carbs, 2),
            fat=round(data.fat, 2),
            average_size=round(data.average_size, 2),
            shelf_life=data.shelf_life,
        )

    @staticmethod
    def to_product_db(data: AddProductRequest) -> ProductDb:
        return ProductDb(
            id_ml=data.product.id_ml,
            name=data.product.name,
            measurement_type=data.product.measurement_type,
            ingredients=ProductMapper.to_ingredients_db(data.product.ingredients),
        )
