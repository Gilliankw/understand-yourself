"""Chart pattern detection (Level 0 — System Interrupt):
  - T-Square
  - Grand Trine
  - Grand Cross
  - Stellium (3+ planets in same house or sign)
"""
from __future__ import annotations

from collections import defaultdict

from astro.models import NatalChart, PatternInfo, AspectType, PLANET_WEIGHT


def detect_patterns(chart: NatalChart) -> list[PatternInfo]:
    patterns: list[PatternInfo] = []
    patterns.extend(_detect_t_squares(chart))
    patterns.extend(_detect_grand_trines(chart))
    patterns.extend(_detect_grand_crosses(chart))
    patterns.extend(_detect_stelliums(chart))
    return _deduplicate(patterns)


# ---------------------------------------------------------------------------

def _detect_t_squares(chart: NatalChart) -> list[PatternInfo]:
    results = []
    oppositions = [a for a in chart.aspects if a.aspect_type == AspectType.OPPOSITION]
    squares = [a for a in chart.aspects if a.aspect_type == AspectType.SQUARE]
    sq_pairs: set[tuple[str, str]] = {(a.planet_a, a.planet_b) for a in squares}

    for opp in oppositions:
        pa, pb = opp.planet_a, opp.planet_b
        # Look for a planet that squares both ends of the opposition
        candidates: set[str] = set()
        for sq in squares:
            if sq.planet_a in (pa, pb):
                candidates.add(sq.planet_b)
            elif sq.planet_b in (pa, pb):
                candidates.add(sq.planet_a)

        for apex in candidates:
            if apex in (pa, pb):
                continue
            if _has_asp(sq_pairs, apex, pa) and _has_asp(sq_pairs, apex, pb):
                planets = [pa, pb, apex]
                houses = list({
                    chart.planets[p].house
                    for p in planets if p in chart.planets
                })
                apex_cn = chart.planets[apex].cn if apex in chart.planets else apex
                results.append(PatternInfo(
                    pattern_type="T-Square",
                    involved_planets=planets,
                    involved_houses=houses,
                    apex_planet=apex,
                    description=f"T三角，顶点星为{apex_cn}",
                    priority=0,
                ))
    return results


def _detect_grand_trines(chart: NatalChart) -> list[PatternInfo]:
    results = []
    trines = [a for a in chart.aspects if a.aspect_type == AspectType.TRINE]
    tr_pairs: set[tuple[str, str]] = {(a.planet_a, a.planet_b) for a in trines}
    tr_planets = list({p for a in trines for p in (a.planet_a, a.planet_b)})

    for i in range(len(tr_planets)):
        for j in range(i + 1, len(tr_planets)):
            for k in range(j + 1, len(tr_planets)):
                pa, pb, pc = tr_planets[i], tr_planets[j], tr_planets[k]
                if (
                    _has_asp(tr_pairs, pa, pb)
                    and _has_asp(tr_pairs, pb, pc)
                    and _has_asp(tr_pairs, pa, pc)
                ):
                    houses = list({
                        chart.planets[p].house
                        for p in [pa, pb, pc] if p in chart.planets
                    })
                    results.append(PatternInfo(
                        pattern_type="Grand Trine",
                        involved_planets=[pa, pb, pc],
                        involved_houses=houses,
                        description="大三角：三星顺流，才华与资源流动顺畅",
                        priority=0,
                    ))
    return results


def _detect_grand_crosses(chart: NatalChart) -> list[PatternInfo]:
    results = []
    oppositions = [a for a in chart.aspects if a.aspect_type == AspectType.OPPOSITION]
    squares = [a for a in chart.aspects if a.aspect_type == AspectType.SQUARE]
    opp_pairs: set[tuple[str, str]] = {(a.planet_a, a.planet_b) for a in oppositions}
    sq_pairs: set[tuple[str, str]] = {(a.planet_a, a.planet_b) for a in squares}

    opp_planets = list({p for a in oppositions for p in (a.planet_a, a.planet_b)})

    for i in range(len(opp_planets)):
        for j in range(i + 1, len(opp_planets)):
            pa, pb = opp_planets[i], opp_planets[j]
            if not _has_asp(opp_pairs, pa, pb):
                continue
            for k in range(len(opp_planets)):
                for l in range(k + 1, len(opp_planets)):
                    pc, pd = opp_planets[k], opp_planets[l]
                    if pc in (pa, pb) or pd in (pa, pb):
                        continue
                    if not _has_asp(opp_pairs, pc, pd):
                        continue
                    if all([
                        _has_asp(sq_pairs, pa, pc),
                        _has_asp(sq_pairs, pa, pd),
                        _has_asp(sq_pairs, pb, pc),
                        _has_asp(sq_pairs, pb, pd),
                    ]):
                        planets = [pa, pb, pc, pd]
                        houses = list({
                            chart.planets[p].house
                            for p in planets if p in chart.planets
                        })
                        results.append(PatternInfo(
                            pattern_type="Grand Cross",
                            involved_planets=planets,
                            involved_houses=houses,
                            description="大十字：四方拉扯，极端压力格局",
                            priority=0,
                        ))
    return results


def _detect_stelliums(chart: NatalChart) -> list[PatternInfo]:
    results = []

    # 3+ planets in same house
    house_planets: dict[int, list[str]] = defaultdict(list)
    for name, planet in chart.planets.items():
        if planet.house:
            house_planets[planet.house].append(name)
    for house_num, planets in house_planets.items():
        if len(planets) >= 3:
            heaviest = max(planets, key=lambda p: PLANET_WEIGHT.get(p, 5))
            results.append(PatternInfo(
                pattern_type="Stellium",
                involved_planets=list(planets),
                involved_houses=[house_num],
                apex_planet=heaviest,
                description=f"群星聚集{house_num}宫，此宫是人生主要驱动力",
                priority=0,
            ))

    # 3+ planets in same sign
    sign_planets: dict[int, list[str]] = defaultdict(list)
    for name, planet in chart.planets.items():
        sign_planets[planet.sign.value].append(name)
    for sign_val, planets in sign_planets.items():
        if len(planets) >= 3:
            houses = list({
                chart.planets[p].house
                for p in planets if p in chart.planets
            })
            heaviest = max(planets, key=lambda p: PLANET_WEIGHT.get(p, 5))
            results.append(PatternInfo(
                pattern_type="Stellium",
                involved_planets=list(planets),
                involved_houses=houses,
                apex_planet=heaviest,
                description="三星同座，能量高度集中于此星座",
                priority=0,
            ))

    return results


def _has_asp(pair_set: set[tuple[str, str]], a: str, b: str) -> bool:
    return (a, b) in pair_set or (b, a) in pair_set


def _deduplicate(patterns: list[PatternInfo]) -> list[PatternInfo]:
    seen: set[tuple] = set()
    result = []
    for p in patterns:
        key = (p.pattern_type, tuple(sorted(p.involved_planets)))
        if key not in seen:
            seen.add(key)
            result.append(p)
    return result
