from typing import List


class Constructor:
    def __init__(
            self,
            constructor_id: str,
            name: str,
            nationality: str,
            drivers: List[dict],
            points: float,
            race_results: List[dict] | None = None,
    ):
        self.id = constructor_id
        self.name = name
        self.nationality = nationality
        self.drivers = drivers
        self.points = points
        self.race_results = race_results or []

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "nationality": self.nationality,
            "drivers": self.drivers,
            "points": self.points,
            "race_results": self.race_results,
        }
