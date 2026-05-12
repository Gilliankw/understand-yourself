"""House ruler logic:
  - House cusp → ruler planet
  - Dispositor chains (recursive path tracking)
  - Mutual reception detection
"""
from __future__ import annotations

from astro.models import NatalChart, PlanetPosition


def get_house_ruler(chart: NatalChart, house_num: int) -> PlanetPosition | None:
    """Return the planet that rules the cusp sign of the given house."""
    house = chart.get_house(house_num)
    if not house:
        return None
    return chart.get_planet(house.ruler_name)


def get_ruler_destination(chart: NatalChart, house_num: int) -> int | None:
    """Which house does this house's ruler fall in?"""
    ruler = get_house_ruler(chart, house_num)
    return ruler.house if ruler else None


def find_mutual_receptions(chart: NatalChart) -> list[dict]:
    """
    Detect mutual reception: Ruler(A) is in house B AND Ruler(B) is in house A.
    Returns list of {house_a, house_b, planet_a, planet_b, binding, description}.
    """
    receptions: list[dict] = []
    checked: set[tuple[int, int]] = set()

    for a in range(1, 13):
        for b in range(a + 1, 13):
            if (a, b) in checked:
                continue
            checked.add((a, b))

            ruler_a = get_house_ruler(chart, a)
            ruler_b = get_house_ruler(chart, b)
            if not ruler_a or not ruler_b:
                continue

            if ruler_a.house == b and ruler_b.house == a:
                receptions.append({
                    "house_a": a,
                    "house_b": b,
                    "planet_a": ruler_a.name,
                    "planet_b": ruler_b.name,
                    "binding": "infinite_loop",
                    "description": (
                        f"{ruler_a.cn}（{a}宫主星）落{b}宫，"
                        f"{ruler_b.cn}（{b}宫主星）落{a}宫——两领域互为因果"
                    ),
                })

    return receptions


def build_dispositor_chain(
    chart: NatalChart,
    start_house: int,
    max_depth: int = 12,
) -> list[dict]:
    """
    Trace the ruler path from a starting house.
    Returns chain: [{house, ruler, destination, loop_detected}, ...]
    Stops on loop or when destination == current house.
    """
    chain: list[dict] = []
    visited: set[int] = set()
    current = start_house

    for _ in range(max_depth):
        if current in visited:
            chain.append({
                "house": current,
                "ruler": "",
                "destination": current,
                "loop_detected": True,
            })
            break
        visited.add(current)

        house = chart.get_house(current)
        if not house:
            break

        ruler = chart.get_planet(house.ruler_name)
        if not ruler:
            break

        destination = ruler.house
        chain.append({
            "house": current,
            "ruler": house.ruler_name,
            "destination": destination,
            "loop_detected": False,
        })

        if destination == current:
            break

        current = destination

    return chain
