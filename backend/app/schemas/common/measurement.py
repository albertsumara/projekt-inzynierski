from enum import Enum


class MeasurementUnit(str, Enum):
    PIECES = "pcs"
    GRAMS = "g"
    MILLILITERS = "ml"
