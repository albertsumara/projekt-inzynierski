import json

import dotenv
import numpy as np
from paths import (
    CUSTOM_FOOD_CLASSES_PATH,
    ENV_CONFIGURATION_PATH,
    IMAGENET_FOOD_CLASSES_PATH,
    IMAGENET_TO_CUSTOM_PATH,
    MODEL_PATH,
)
from PIL import Image

dotenv.load_dotenv(ENV_CONFIGURATION_PATH)

CONFIDENCE_SHARPENING = 2


class ImageClassifier:
    def __init__(self) -> None:
        self._model = None
        self._preprocess_input = None
        self._imagenet_food_class_ids: tuple[int, ...] = ()
        self._custom_class_ids: tuple[int, ...] = ()
        self._imagenet_to_custom: dict[int, int] = {}

    def _load_model(self) -> None:
        if self._model is not None:
            return

        import tensorflow as tf
        from tensorflow.keras.applications.mobilenet_v2 import preprocess_input  # type: ignore[reportMissingImports]

        with IMAGENET_FOOD_CLASSES_PATH.open("r", encoding="utf-8") as classes_file:
            self._imagenet_food_class_ids = tuple(
                sorted(int(class_id) for class_id in json.load(classes_file))
            )

        with CUSTOM_FOOD_CLASSES_PATH.open("r", encoding="utf-8") as classes_file:
            custom_classes = json.load(classes_file)
        id_by_name = {name: int(class_id) for class_id, name in custom_classes.items()}
        self._custom_class_ids = tuple(id_by_name[name] for name in sorted(id_by_name))

        with IMAGENET_TO_CUSTOM_PATH.open("r", encoding="utf-8") as mapping_file:
            self._imagenet_to_custom = {
                int(imagenet_id): int(custom_id)
                for imagenet_id, custom_id in json.load(mapping_file).items()
            }

        self._model = tf.keras.models.load_model(
            MODEL_PATH,
            compile=False,
        )

        self._preprocess_input = preprocess_input

    def _prepare_image(self, image):
        resized_image = image.convert("RGB").resize((224, 224))
        image_array = np.asarray(resized_image, dtype=np.float32)
        image_array = np.expand_dims(image_array, axis=0)
        if self._preprocess_input is None:
            raise RuntimeError("Model preprocessing has not been loaded.")
        image_array = self._preprocess_input(image_array)
        return image_array

    def _recognize_imagenet_classes(
        self,
        scores: np.ndarray,
    ) -> list[dict[str, int | float]]:
        return [
            {
                "id_ml": class_id,
                "confidence": round(float(scores[class_id]), 4),
            }
            for class_id in self._imagenet_food_class_ids
            if class_id < len(scores)
        ]

    def _recognize_custom_classes(
        self,
        scores: np.ndarray,
    ) -> list[dict[str, int | float]]:
        if len(scores) != len(self._custom_class_ids):
            raise RuntimeError(
                f"Model returns {len(scores)} custom classes, but "
                f"custom_classes.json defines {len(self._custom_class_ids)}."
            )
        return [
            {
                "id_ml": class_id,
                "confidence": round(float(score), 4),
            }
            for class_id, score in zip(self._custom_class_ids, scores)
        ]

    def recognize(self, image: Image.Image) -> list[dict[str, int | float]]:
        self._load_model()

        image_array = self._prepare_image(image)

        if self._model is None:
            raise RuntimeError("Model preprocessing has not been loaded.")
        imagenet_probabilities, custom_probabilities = self._model.predict(
            image_array,
            verbose=0,
        )

        results = self._recognize_imagenet_classes(imagenet_probabilities[0])
        results.extend(self._recognize_custom_classes(custom_probabilities[0]))
        results = self._map_to_custom_classes(results)
        top_results = sorted(
            results,
            key=lambda result: result["confidence"],
            reverse=True,
        )[:3]
        return self._limit_total_confidence(top_results)

    # used for scale outputs from models, bcs output from twq models is over 100%.
    @staticmethod
    def _limit_total_confidence(
        results: list[dict[str, int | float]],
    ) -> list[dict[str, int | float]]:
        total = sum(float(result["confidence"]) for result in results)
        if total <= 1:
            return results

        gamma = 1 + CONFIDENCE_SHARPENING * (total - 1)
        powered = [float(result["confidence"]) ** gamma for result in results]
        powered_total = sum(powered)
        return [
            {**result, "confidence": round(value / powered_total, 4)}
            for result, value in zip(results, powered)
        ]

    # used for mapping imagenet class to custom classes
    def _map_to_custom_classes(
        self,
        results: list[dict[str, int | float]],
    ) -> list[dict[str, int | float]]:
        confidence_by_id: dict[int, float] = {}
        for result in results:
            class_id = int(result["id_ml"])
            class_id = self._imagenet_to_custom.get(class_id, class_id)
            confidence = float(result["confidence"])
            if confidence > confidence_by_id.get(class_id, -1.0):
                confidence_by_id[class_id] = confidence
        return [
            {"id_ml": class_id, "confidence": confidence}
            for class_id, confidence in confidence_by_id.items()
        ]
