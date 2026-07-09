import logging
import os

import fastf1
from fastf1.ergast import Ergast

logger = logging.getLogger(__name__)

DEMO_SEASON = 2024


def should_use_offline_mode() -> bool:
    explicit = os.getenv("FASTF1_OFFLINE_MODE", "").lower()
    if explicit in ("0", "false", "no"):
        return False
    if explicit in ("1", "true", "yes"):
        return True
    return bool(os.getenv("DATABASE_URL"))


def _fetch_if_missing(ergast: Ergast, fetch, probe, ergast_reachable: list[bool]):
    fastf1.Cache.offline_mode(True)
    try:
        probe()
        return
    except Exception:
        pass

    if not ergast_reachable[0]:
        return

    import fastf1.ergast.interface as ergast_interface

    fastf1.Cache.offline_mode(False)
    original_timeout = ergast_interface.TIMEOUT
    ergast_interface.TIMEOUT = 1.0
    try:
        fetch()
    except Exception:
        ergast_reachable[0] = False
        logger.info("Ergast unavailable — using cached F1 data only")
    finally:
        ergast_interface.TIMEOUT = original_timeout
        fastf1.Cache.offline_mode(True)


def warm_f1_cache():
    ergast = Ergast()
    ergast_reachable = [True]

    _fetch_if_missing(
        ergast,
        lambda: ergast.get_race_schedule(season=DEMO_SEASON),
        lambda: ergast.get_race_schedule(season=DEMO_SEASON),
        ergast_reachable,
    )

    for rnd in range(1, 25):
        _fetch_if_missing(
            ergast,
            lambda r=rnd: ergast.get_race_results(season=DEMO_SEASON, round=r),
            lambda r=rnd: ergast.get_race_results(season=DEMO_SEASON, round=r),
            ergast_reachable,
        )

    fastf1.Cache.offline_mode(True)
    logger.info("F1 cache warm-up finished")
