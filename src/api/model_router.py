import secrets

from src.api.model_service import ONNXModelService


class ABModelRouter:
    def __init__(
        self,
        model_a: ONNXModelService,
        model_b: ONNXModelService,
        model_b_percentage: int = 10,
    ) -> None:
        if not 0 <= model_b_percentage <= 100:
            raise ValueError("model_b_percentage must be between 0 and 100.")

        self.model_a = model_a
        self.model_b = model_b
        self.model_b_percentage = model_b_percentage

    def select_variant(
        self,
    ) -> tuple[str, ONNXModelService]:
        bucket = secrets.randbelow(100)

        if bucket < self.model_b_percentage:
            return "B", self.model_b

        return "A", self.model_a

    def predict(
        self,
        features: dict,
    ) -> dict:
        variant, model = self.select_variant()
        result = model.predict(features)

        return {
            **result,
            "experiment_name": "fp32-vs-int8",
            "experiment_variant": variant,
        }

    def health(self) -> dict:
        model_a_health = self.model_a.health()
        model_b_health = self.model_b.health()

        both_ready = (
            model_a_health.get("status") == "ready"
            and model_b_health.get("status") == "ready"
        )

        return {
            "status": "ready" if both_ready else "not_ready",
            "experiment": "fp32-vs-int8",
            "model_b_percentage": self.model_b_percentage,
            "variants": {
                "A": model_a_health,
                "B": model_b_health,
            },
        }
