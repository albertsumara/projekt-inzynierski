import json

import pytest
from models.image_classifier import ImageClassifier
from paths import (
    CUSTOM_FOOD_CLASSES_PATH,
    IMAGENET_FOOD_CLASSES_PATH,
    IMAGENET_TO_CUSTOM_PATH,
    RECIPES_SEED_PATH,
)


def _load(path):
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def _classifier_with_mapping(mapping: dict[int, int]) -> ImageClassifier:
    classifier = ImageClassifier()
    classifier._imagenet_to_custom = mapping
    return classifier


def test_mapped_imagenet_class_is_replaced_by_custom_class():
    classifier = _classifier_with_mapping({930: 1009})

    result = classifier._map_to_custom_classes([{"id_ml": 930, "confidence": 0.4}])

    assert result == [{"id_ml": 1009, "confidence": 0.4}]


def test_duplicates_after_mapping_keep_highest_confidence():
    classifier = _classifier_with_mapping({85: 1010, 542: 1010})

    result = classifier._map_to_custom_classes(
        [
            {"id_ml": 1010, "confidence": 0.3},
            {"id_ml": 542, "confidence": 0.5},
            {"id_ml": 85, "confidence": 0.1},
        ]
    )

    assert result == [{"id_ml": 1010, "confidence": 0.5}]


def test_unmapped_classes_are_left_unchanged():
    classifier = _classifier_with_mapping({930: 1009})

    result = classifier._map_to_custom_classes(
        [
            {"id_ml": 954, "confidence": 0.7},
            {"id_ml": 1000, "confidence": 0.2},
        ]
    )

    assert result == [
        {"id_ml": 954, "confidence": 0.7},
        {"id_ml": 1000, "confidence": 0.2},
    ]


def test_mapping_points_from_imagenet_classes_to_custom_classes():
    mapping = _load(IMAGENET_TO_CUSTOM_PATH)
    imagenet_ids = set(_load(IMAGENET_FOOD_CLASSES_PATH))
    custom_ids = {int(class_id) for class_id in _load(CUSTOM_FOOD_CLASSES_PATH)}

    assert set(mapping) <= imagenet_ids
    assert set(mapping.values()) <= custom_ids


def test_recipes_do_not_use_mapped_imagenet_products():
    mapped_ids = {int(class_id) for class_id in _load(IMAGENET_TO_CUSTOM_PATH)}

    used_mapped_ids = {
        ingredient["id_ml"]
        for recipe in _load(RECIPES_SEED_PATH)
        for ingredient in recipe["ingredients"]
        if ingredient["id_ml"] in mapped_ids
    }

    assert used_mapped_ids == set()


@pytest.mark.parametrize(
    "confidences, expected",
    [
        ([1.0, 0.6, 0.1], [0.7706, 0.2262, 0.0031]),
        ([1.0, 1.0, 0.0], [0.5, 0.5, 0.0]),
        ([0.9, 0.05, 0.05], [0.9, 0.05, 0.05]),
        ([0.7, 0.15, 0.05], [0.7, 0.15, 0.05]),
    ],
)
def test_limit_total_confidence(confidences, expected):
    results = [
        {"id_ml": index, "confidence": confidence}
        for index, confidence in enumerate(confidences)
    ]

    limited = ImageClassifier._limit_total_confidence(results)

    assert [r["id_ml"] for r in limited] == [0, 1, 2]
    assert [r["confidence"] for r in limited] == pytest.approx(expected, abs=0.001)
