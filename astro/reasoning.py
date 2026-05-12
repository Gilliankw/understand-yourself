"""Orchestrates the 4-level reasoning engine for the full natal chart.

Levels:
  0 - Pattern detection (T-Square, Grand Trine, Grand Cross, Stellium)
  1 - House ruler path & mutual reception
  2 - Stress: under siege, angular stress
  3 - Dignity: domicile / exaltation / detriment / fall / peregrine
"""
from __future__ import annotations

from astro.models import NatalChart, HouseAnalysis, PLANET_CN
from astro.patterns import detect_patterns
from astro.rulers import find_mutual_receptions, build_dispositor_chain
from astro.stress import find_under_siege, find_angular_stress, get_stress_level


def run_full_analysis(chart: NatalChart) -> None:
    """Run all analysis levels in-place on the chart."""

    # Level 0 — patterns
    chart.patterns = detect_patterns(chart)

    # Level 1 — mutual receptions (global list)
    mutual_receptions = find_mutual_receptions(chart)

    # Level 2 — stress
    siege_list = find_under_siege(chart)
    angular_list = find_angular_stress(chart)

    # Build HouseAnalysis for each of the 12 houses
    for house_num in range(1, 13):
        house = chart.get_house(house_num)
        if not house:
            continue

        ruler_planet = chart.get_planet(house.ruler_name)
        if not ruler_planet:
            continue

        ruler_aspects = chart.get_aspects_for(house.ruler_name)

        house_receptions = [
            mr for mr in mutual_receptions
            if mr["house_a"] == house_num or mr["house_b"] == house_num
        ]

        patterns_touching = [
            p for p in chart.patterns if house_num in p.involved_houses
        ]

        planets_in_house = chart.get_planets_in_house(house_num)

        ruler_siege = [s for s in siege_list if s["planet"] == house.ruler_name]
        ruler_angular = [a for a in angular_list if a["malefic"] == house.ruler_name]
        stress_lvl = get_stress_level(ruler_siege, ruler_angular)

        extra_context: dict = {}

        # Dispositor chain
        chain = build_dispositor_chain(chart, house_num)
        if chain:
            chain_data = []
            for step in chain:
                ruler_p = chart.get_planet(step["ruler"]) if step["ruler"] else None
                chain_data.append({
                    "house": step["house"],
                    "ruler": step["ruler"],
                    "ruler_cn": PLANET_CN.get(step["ruler"], step["ruler"]),
                    "ruler_sign_cn": ruler_p.sign.cn if ruler_p else "",
                    "destination": step["destination"],
                    "dignity": ruler_p.dignity_status() if ruler_p else "peregrine",
                    "loop_detected": step.get("loop_detected", False),
                })
            extra_context["dispositor_chain"] = chain_data

        # Angular stress on planets IN this house
        house_angular = [
            {"malefic_cn": a["malefic_cn"], "hard_aspect_count": a["hard_aspect_count"]}
            for a in angular_list
            if a["house"] == house_num
        ]
        if house_angular:
            extra_context["angular_stress"] = house_angular

        chart.house_analyses[house_num] = HouseAnalysis(
            house_number=house_num,
            cusp_sign=house.cusp_sign,
            ruler_name=house.ruler_name,
            ruler_sign=ruler_planet.sign,
            ruler_house=ruler_planet.house,
            ruler_dignity=ruler_planet.dignity_status(),
            ruler_aspects=ruler_aspects,
            planets_in_house=planets_in_house,
            mutual_receptions=house_receptions,
            patterns_touching=patterns_touching,
            stress_level=stress_lvl,
            extra_context=extra_context,
        )
