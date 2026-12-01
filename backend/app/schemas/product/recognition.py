from pydantic import BaseModel, Field


class Recognition(BaseModel):
    id_ml: int
    confidence: float = Field(ge=0.0, le=1.0)


class RecognizedProduct(BaseModel):
    id: int
    name: str
    confidence: float = Field(ge=0.0, le=1.0)


class RecognizeProductResponse(BaseModel):
    filename: str
    recognitions: list[RecognizedProduct]
