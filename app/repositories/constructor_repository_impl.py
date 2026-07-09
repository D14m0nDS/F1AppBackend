import pandas as pd
from fastf1.ergast import Ergast

from app.models.constructor_model import Constructor
from app.models.constructor_standings_model import ConstructorStandings
from app.repositories.constructor_repository import ConstructorRepositoryInterface


class ConstructorRepositoryImpl(ConstructorRepositoryInterface):
    def __init__(self):
        self.ergast = Ergast()

    def _get_constructor_drivers(self, driver_df, constructor_id: str) -> list[dict]:
        drivers_data = driver_df[
            driver_df['constructorIds'].apply(lambda cids: constructor_id in cids)
        ]
        return [
            {
                "id": row['driverId'],
                "name": f"{row['givenName']} {row['familyName']}",
            }
            for _, row in drivers_data.iterrows()
        ]

    def _build_driver_race_result(self, row) -> dict:
        finish_time = row.get('totalRaceTime', None)
        if pd.isna(finish_time):
            finish_time = None

        position_raw = row.get('position', None)
        return {
            "id": row.get('driverId'),
            "name": f"{row.get('givenName')} {row.get('familyName')}",
            "position": float(position_raw) if position_raw and not pd.isna(position_raw) else None,
            "points": float(row.get('points', 0)),
            "time": str(finish_time) if finish_time else None,
            "status": row.get('status', 'Unknown'),
        }

    def _get_constructor_race_results(
            self,
            season: int,
            constructor_id: str,
            driver_ids: list[str],
    ) -> list[dict]:
        race_results = []
        try:
            schedule = self.ergast.get_race_schedule(season=season)
        except Exception:
            return race_results

        for _, race_row in schedule.iterrows():
            rnd = int(race_row['round'])
            try:
                round_results = self.ergast.get_race_results(season=season, round=rnd).content[0]
            except Exception:
                continue

            constructor_results = round_results[
                round_results['constructorId'] == constructor_id
            ]
            if constructor_results.empty:
                continue

            driver_results = []
            total_points = 0.0
            for driver_id in driver_ids:
                driver_row = constructor_results[constructor_results['driverId'] == driver_id]
                if driver_row.empty:
                    continue
                result = self._build_driver_race_result(driver_row.iloc[0])
                driver_results.append(result)
                total_points += result['points']

            if not driver_results:
                continue

            race_id = race_row.get('raceId') or f"{season}-{rnd}"
            race_results.append({
                "race_id": str(race_id),
                "round": rnd,
                "name": race_row.get('raceName', 'Unknown'),
                "date": str(race_row.get('raceDate', 'Unknown')),
                "total_points": total_points,
                "driver_results": driver_results,
            })

        return race_results

    def find_by_id(self, constructor_id: str) -> dict:
        try:
            current_year = 2024
            constructor_standings = self.ergast.get_constructor_standings(season=current_year)

            if not constructor_standings.content:
                return {"error": "No constructor standings available."}

            df = constructor_standings.content[0]
            if df.empty:
                return {"error": f"No constructor data for season={current_year}"}

            constructor_data = df[df['constructorId'] == constructor_id]
            if constructor_data.empty:
                return {"error": f"Constructor {constructor_id} not found in standings for {current_year}"}

            row = constructor_data.iloc[0]
            name = row.get('constructorName', 'Unknown')
            nationality = row.get('constructorNationality', 'Unknown')
            points = row.get('points', 0.0)

            driver_standings = self.ergast.get_driver_standings(season=current_year)
            if driver_standings.content and not driver_standings.content[0].empty:
                driver_df = driver_standings.content[0]
                drivers = self._get_constructor_drivers(driver_df, constructor_id)
                driver_ids = [driver['id'] for driver in drivers]
            else:
                drivers = []
                driver_ids = []

            constructor_obj = Constructor(
                constructor_id=constructor_id,
                name=name,
                nationality=nationality,
                drivers=drivers,
                points=float(points),
                race_results=self._get_constructor_race_results(
                    current_year,
                    constructor_id,
                    driver_ids,
                ),
            )
            return constructor_obj.to_dict()

        except Exception as e:
            return {"error": f"Failed to fetch constructor {constructor_id}: {str(e)}"}

    def get_all_constructors(self, season: int) -> list[dict]:
        try:
            result = self.ergast.get_constructor_standings(season=season)
            if not result.content:
                return []

            constructors_df = result.content[0]
            if constructors_df.empty:
                return []

            driver_result = self.ergast.get_driver_standings(season=season)
            driver_df = None
            if driver_result.content and not driver_result.content[0].empty:
                driver_df = driver_result.content[0]

            all_constructors = []

            for _, row in constructors_df.iterrows():
                constructor_id = row.get('constructorId', 'unknown')
                name = row.get('constructorName', 'Unknown')
                nationality = row.get('constructorNationality', 'Unknown')
                points = row.get('points', 0.0)

                if driver_df is not None:
                    drivers = self._get_constructor_drivers(driver_df, constructor_id)
                else:
                    drivers = []

                constructor_obj = Constructor(
                    constructor_id=constructor_id,
                    name=name,
                    nationality=nationality,
                    drivers=drivers,
                    points=float(points)
                )
                all_constructors.append(constructor_obj)

            return [constructor.to_dict() for constructor in all_constructors]

        except Exception as e:
            print(f"Error fetching all constructors for season={season}: {str(e)}")
            return []

    def get_constructor_standings(self, season: int) -> list[dict]:
        try:

            result = self.ergast.get_constructor_standings(season=season)

            df = result.content[0]

            return [
                ConstructorStandings(
                    constructor_id=row['constructorId'],
                    name=row['constructorName'],
                    points=row['points'],
                    position=row['position'],
                    wins=row['wins']
                ).to_dict()
                for _, row in df.iterrows()
            ]

        except Exception as e:
            raise ValueError(f"Constructor standings error: {str(e)}")