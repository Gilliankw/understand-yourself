"""Natal chart calculator using pyswisseph (Moshier analytical ephemeris)."""
from __future__ import annotations

import logging
from datetime import datetime

import pytz
import swisseph as swe

from config import HOUSE_SYSTEM, ORB_DEFAULTS
from astro.models import (
    NatalChart, PlanetPosition, HouseData, Aspect, AspectType,
    Sign, SIGN_RULERS, COMPUTED_PLANETS, PLANET_CN,
)

logger = logging.getLogger(__name__)

# 使用内置星历，不依赖外部文件
swe.set_ephe_path(None)

# planet name → pyswisseph ID
_PLANET_IDS: dict[str, int] = {
    "Sun": swe.SUN,
    "Moon": swe.MOON,
    "Mercury": swe.MERCURY,
    "Venus": swe.VENUS,
    "Mars": swe.MARS,
    "Jupiter": swe.JUPITER,
    "Saturn": swe.SATURN,
    "Uranus": swe.URANUS,
    "Neptune": swe.NEPTUNE,
    "Pluto": swe.PLUTO,
    "North Node": swe.TRUE_NODE,
}

_ASPECT_DEFS: list[tuple[AspectType, float]] = [
    (AspectType.CONJUNCTION, 0.0),
    (AspectType.OPPOSITION, 180.0),
    (AspectType.TRINE, 120.0),
    (AspectType.SQUARE, 90.0),
    (AspectType.SEXTILE, 60.0),
]


def calculate_natal_chart(
    birth_date: str,
    birth_time: str,
    latitude: float,
    longitude: float,
    timezone_str: str,
) -> NatalChart:
    chart = NatalChart(
        birth_date=birth_date,
        birth_time=birth_time,
        latitude=latitude,
        longitude=longitude,
        timezone_str=timezone_str,
    )

    jd = _to_julian_day(birth_date, birth_time, timezone_str)
    _calculate_planets(chart, jd)
    _calculate_houses(chart, jd)
    _assign_planets_to_houses(chart)
    _calculate_aspects(chart)
    return chart


def _to_julian_day(birth_date: str, birth_time: str, tz_str: str) -> float:
    tz = pytz.timezone(tz_str)
    dt_naive = datetime.strptime(f"{birth_date} {birth_time}", "%Y-%m-%d %H:%M")
    dt_local = tz.localize(dt_naive)
    dt_utc = dt_local.astimezone(pytz.utc)
    jd = swe.julday(
        dt_utc.year, dt_utc.month, dt_utc.day,
        dt_utc.hour + dt_utc.minute / 60.0 + dt_utc.second / 3600.0,
    )
    return jd


def _calculate_planets(chart: NatalChart, jd: float) -> None:
    flags = swe.FLG_MOSEPH | swe.FLG_SPEED
    for name in COMPUTED_PLANETS:
        planet_id = _PLANET_IDS.get(name)
        if planet_id is None:
            continue
        try:
            result, _ = swe.calc_ut(jd, planet_id, flags)
            lon = result[0] % 360
            lat = result[1]
            speed = result[3]
            chart.planets[name] = PlanetPosition(
                name=name,
                longitude=lon,
                latitude=lat,
                speed=speed,
                sign=Sign.from_longitude(lon),
            )
        except Exception as e:
            logger.warning(f"Failed to calculate planet {name}: {e}")


def _calculate_houses(chart: NatalChart, jd: float) -> None:
    try:
        cusps, ascmc = swe.houses(
            jd, chart.latitude, chart.longitude, HOUSE_SYSTEM
        )
    except Exception as e:
        logger.error(f"House calculation failed: {e}")
        return

    for i in range(1, 13):
        cusp_lon = cusps[i - 1] % 360
        sign = Sign.from_longitude(cusp_lon)
        ruler = SIGN_RULERS.get(sign, "Sun")
        chart.houses[i] = HouseData(
            number=i,
            cusp_longitude=cusp_lon,
            cusp_sign=sign,
            ruler_name=ruler,
        )


def _assign_planets_to_houses(chart: NatalChart) -> None:
    cusps = [chart.houses[i].cusp_longitude for i in range(1, 13)]

    def _house_of(lon: float) -> int:
        lon = lon % 360
        for h in range(12):
            start = cusps[h]
            end = cusps[(h + 1) % 12]
            if start <= end:
                if start <= lon < end:
                    return h + 1
            else:
                if lon >= start or lon < end:
                    return h + 1
        return 1

    for planet in chart.planets.values():
        planet.house = _house_of(planet.longitude)


def _calculate_aspects(chart: NatalChart) -> None:
    names = list(chart.planets.keys())
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            pa_name = names[i]
            pb_name = names[j]
            pa = chart.planets[pa_name]
            pb = chart.planets[pb_name]

            diff = abs(pa.longitude - pb.longitude)
            if diff > 180:
                diff = 360 - diff

            for asp_type, asp_angle in _ASPECT_DEFS:
                orb_limit = ORB_DEFAULTS.get(asp_type.value, 5.0)
                deviation = abs(diff - asp_angle)
                if deviation <= orb_limit:
                    chart.aspects.append(Aspect(
                        planet_a=pa_name,
                        planet_b=pb_name,
                        aspect_type=asp_type,
                        orb=round(deviation, 2),
                    ))
                    break
