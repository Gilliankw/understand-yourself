"""Stress analysis (Level 2):
  - Under siege: planet receiving 2+ hard aspects from malefic planets
  - Angular house stress: malefic in angular house with hard aspects
"""
from __future__ import annotations

from astro.models import NatalChart, MALEFIC_PLANETS


def find_under_siege(chart: NatalChart) -> list[dict]:
    """Planets receiving 2+ hard aspects from Saturn / Mars / Pluto."""
    results = []
    for planet_name in chart.planets:
        hard_malefic = [
            a for a in chart.get_aspects_for(planet_name)
            if a.is_hard and (
                (a.planet_a == planet_name and a.planet_b in MALEFIC_PLANETS)
                or (a.planet_b == planet_name and a.planet_a in MALEFIC_PLANETS)
            )
        ]
        if len(hard_malefic) >= 2:
            malefics = [
                a.planet_b if a.planet_a == planet_name else a.planet_a
                for a in hard_malefic
            ]
            results.append({
                "planet": planet_name,
                "malefics": malefics,
                "aspects": hard_malefic,
                "ruling_houses": [
                    h for h, hd in chart.houses.items()
                    if hd.ruler_name == planet_name
                ],
            })
    return results


def find_angular_stress(chart: NatalChart) -> list[dict]:
    """Malefic planets in angular houses (1, 4, 7, 10) that also have hard aspects."""
    angular_houses = {1, 4, 7, 10}
    results = []
    for mal_name in MALEFIC_PLANETS:
        planet = chart.get_planet(mal_name)
        if not planet or planet.house not in angular_houses:
            continue
        hard_asps = [a for a in chart.get_aspects_for(mal_name) if a.is_hard]
        if hard_asps:
            results.append({
                "malefic": mal_name,
                "malefic_cn": planet.cn,
                "house": planet.house,
                "hard_aspect_count": len(hard_asps),
            })
    return results


def get_stress_level(
    siege_list: list[dict],
    angular_list: list[dict],
) -> str:
    if siege_list or len(angular_list) >= 2:
        return "high"
    if angular_list:
        return "medium"
    return "low"
