from app.db.models.product_db import MeasurementType
from app.schemas.common.measurement import MeasurementUnit

_UNITS_BY_MEASUREMENT_TYPE = {
    MeasurementType.COUNTABLE: MeasurementUnit.PIECES,
    MeasurementType.WEIGHT: MeasurementUnit.GRAMS,
    MeasurementType.VOLUME: MeasurementUnit.MILLILITERS,
}


class MeasurementMapper:
    @staticmethod
    def to_unit(measurement_type: MeasurementType) -> MeasurementUnit:
        return _UNITS_BY_MEASUREMENT_TYPE[measurement_type]
