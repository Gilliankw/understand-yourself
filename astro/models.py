"""Core astrological data models."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class Sign(Enum):
    ARIES = 0
    TAURUS = 1
    GEMINI = 2
    CANCER = 3
    LEO = 4
    VIRGO = 5
    LIBRA = 6
    SCORPIO = 7
    SAGITTARIUS = 8
    CAPRICORN = 9
    AQUARIUS = 10
    PISCES = 11

    @property
    def cn(self) -> str:
        return _SIGN_CN[self]

    @property
    def en(self) -> str:
        return self.name.capitalize()

    @classmethod
    def from_longitude(cls, lon: float) -> "Sign":
        return cls(int(lon // 30) % 12)


_SIGN_CN = {
    Sign.ARIES: "白羊座",
    Sign.TAURUS: "金牛座",
    Sign.GEMINI: "双子座",
    Sign.CANCER: "巨蟹座",
    Sign.LEO: "狮子座",
    Sign.VIRGO: "处女座",
    Sign.LIBRA: "天秤座",
    Sign.SCORPIO: "天蝎座",
    Sign.SAGITTARIUS: "射手座",
    Sign.CAPRICORN: "摩羯座",
    Sign.AQUARIUS: "水瓶座",
    Sign.PISCES: "双鱼座",
}

# 星座守护星（传统）
SIGN_RULERS: dict[Sign, str] = {
    Sign.ARIES: "Mars",
    Sign.TAURUS: "Venus",
    Sign.GEMINI: "Mercury",
    Sign.CANCER: "Moon",
    Sign.LEO: "Sun",
    Sign.VIRGO: "Mercury",
    Sign.LIBRA: "Venus",
    Sign.SCORPIO: "Pluto",
    Sign.SAGITTARIUS: "Jupiter",
    Sign.CAPRICORN: "Saturn",
    Sign.AQUARIUS: "Uranus",
    Sign.PISCES: "Neptune",
}

# 凶星
MALEFIC_PLANETS = {"Saturn", "Mars", "Pluto"}

# 行星权重（用于格局中识别核心星）
PLANET_WEIGHT: dict[str, int] = {
    "Sun": 10,
    "Moon": 10,
    "Mercury": 7,
    "Venus": 7,
    "Mars": 8,
    "Jupiter": 8,
    "Saturn": 9,
    "Uranus": 6,
    "Neptune": 6,
    "Pluto": 7,
    "North Node": 5,
    "South Node": 5,
}

# 行星中文名
PLANET_CN: dict[str, str] = {
    "Sun": "太阳",
    "Moon": "月亮",
    "Mercury": "水星",
    "Venus": "金星",
    "Mars": "火星",
    "Jupiter": "木星",
    "Saturn": "土星",
    "Uranus": "天王星",
    "Neptune": "海王星",
    "Pluto": "冥王星",
    "North Node": "北交点",
    "South Node": "南交点",
}

# 入庙 / 旺 / 落陷 / 失势
DOMICILE: dict[str, list[Sign]] = {
    "Sun": [Sign.LEO],
    "Moon": [Sign.CANCER],
    "Mercury": [Sign.GEMINI, Sign.VIRGO],
    "Venus": [Sign.TAURUS, Sign.LIBRA],
    "Mars": [Sign.ARIES, Sign.SCORPIO],
    "Jupiter": [Sign.SAGITTARIUS, Sign.PISCES],
    "Saturn": [Sign.CAPRICORN, Sign.AQUARIUS],
    "Uranus": [Sign.AQUARIUS],
    "Neptune": [Sign.PISCES],
    "Pluto": [Sign.SCORPIO],
}

EXALTATION: dict[str, Sign] = {
    "Sun": Sign.ARIES,
    "Moon": Sign.TAURUS,
    "Mercury": Sign.VIRGO,
    "Venus": Sign.PISCES,
    "Mars": Sign.CAPRICORN,
    "Jupiter": Sign.CANCER,
    "Saturn": Sign.LIBRA,
}

DETRIMENT: dict[str, list[Sign]] = {
    "Sun": [Sign.AQUARIUS],
    "Moon": [Sign.CAPRICORN],
    "Mercury": [Sign.SAGITTARIUS, Sign.PISCES],
    "Venus": [Sign.ARIES, Sign.SCORPIO],
    "Mars": [Sign.TAURUS, Sign.LIBRA],
    "Jupiter": [Sign.GEMINI, Sign.VIRGO],
    "Saturn": [Sign.CANCER, Sign.LEO],
}

FALL: dict[str, Sign] = {
    "Sun": Sign.LIBRA,
    "Moon": Sign.SCORPIO,
    "Mercury": Sign.PISCES,
    "Venus": Sign.VIRGO,
    "Mars": Sign.CANCER,
    "Jupiter": Sign.CAPRICORN,
    "Saturn": Sign.ARIES,
}

# 计算哪些星体（排除 Chiron，pyswisseph Moshier 模式无法计算）
COMPUTED_PLANETS = [
    "Sun", "Moon", "Mercury", "Venus", "Mars",
    "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto",
    "North Node",
]


class AspectType(Enum):
    CONJUNCTION = "conjunction"
    OPPOSITION = "opposition"
    TRINE = "trine"
    SQUARE = "square"
    SEXTILE = "sextile"

    @property
    def cn(self) -> str:
        return _ASPECT_CN[self]

    @property
    def angle(self) -> float:
        return _ASPECT_ANGLE[self]

    @property
    def is_hard(self) -> bool:
        return self in (AspectType.OPPOSITION, AspectType.SQUARE)

    @property
    def is_soft(self) -> bool:
        return self in (AspectType.TRINE, AspectType.SEXTILE)


_ASPECT_CN = {
    AspectType.CONJUNCTION: "合相",
    AspectType.OPPOSITION: "对冲",
    AspectType.TRINE: "三分",
    AspectType.SQUARE: "刑相",
    AspectType.SEXTILE: "六分",
}

_ASPECT_ANGLE = {
    AspectType.CONJUNCTION: 0.0,
    AspectType.OPPOSITION: 180.0,
    AspectType.TRINE: 120.0,
    AspectType.SQUARE: 90.0,
    AspectType.SEXTILE: 60.0,
}


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class PlanetPosition:
    name: str
    longitude: float      # 黄经 0-360
    latitude: float = 0.0
    speed: float = 0.0    # 日速，负值为逆行
    house: int = 0        # 所在宫位 1-12
    sign: Sign = Sign.ARIES

    @property
    def cn(self) -> str:
        return PLANET_CN.get(self.name, self.name)

    @property
    def weight(self) -> int:
        return PLANET_WEIGHT.get(self.name, 5)

    @property
    def retrograde(self) -> bool:
        return self.speed < 0

    def dignity_status(self) -> str:
        s = self.sign
        if s in DOMICILE.get(self.name, []):
            return "domicile"
        if EXALTATION.get(self.name) == s:
            return "exaltation"
        if s in DETRIMENT.get(self.name, []):
            return "detriment"
        if FALL.get(self.name) == s:
            return "fall"
        return "peregrine"

    def dignity_cn(self) -> str:
        return {
            "domicile": "入庙",
            "exaltation": "旺",
            "detriment": "失势",
            "fall": "落陷",
            "peregrine": "漂游",
        }.get(self.dignity_status(), "")


@dataclass
class Aspect:
    planet_a: str
    planet_b: str
    aspect_type: AspectType
    orb: float            # 实际偏差度数

    @property
    def is_hard(self) -> bool:
        return self.aspect_type.is_hard

    @property
    def is_soft(self) -> bool:
        return self.aspect_type.is_soft

    @property
    def cn(self) -> str:
        pa = PLANET_CN.get(self.planet_a, self.planet_a)
        pb = PLANET_CN.get(self.planet_b, self.planet_b)
        return f"{pa}{self.aspect_type.cn}{pb}（偏差{self.orb:.1f}°）"


@dataclass
class HouseData:
    number: int           # 1-12
    cusp_longitude: float
    cusp_sign: Sign
    ruler_name: str       # 守护星名称
    planets_in_house: list[str] = field(default_factory=list)


@dataclass
class PatternInfo:
    pattern_type: str     # "T-Square" / "Grand Trine" / "Grand Cross" / "Stellium"
    involved_planets: list[str]
    involved_houses: list[int]
    apex_planet: Optional[str] = None
    description: str = ""
    priority: int = 0     # 0 = Level 0


@dataclass
class HouseAnalysis:
    house_number: int
    cusp_sign: Sign
    ruler_name: str
    ruler_sign: Sign
    ruler_house: int
    ruler_dignity: str
    ruler_aspects: list[Aspect]
    planets_in_house: list[PlanetPosition]
    mutual_receptions: list[dict]
    patterns_touching: list[PatternInfo]
    stress_level: str     # "high" / "medium" / "low"
    extra_context: dict = field(default_factory=dict)


@dataclass
class NatalChart:
    birth_date: str
    birth_time: str
    latitude: float
    longitude: float
    timezone_str: str

    planets: dict[str, PlanetPosition] = field(default_factory=dict)
    houses: dict[int, HouseData] = field(default_factory=dict)
    aspects: list[Aspect] = field(default_factory=list)
    patterns: list[PatternInfo] = field(default_factory=list)
    house_analyses: dict[int, HouseAnalysis] = field(default_factory=dict)

    def get_planet(self, name: str) -> Optional[PlanetPosition]:
        return self.planets.get(name)

    def get_house(self, number: int) -> Optional[HouseData]:
        return self.houses.get(number)

    def get_aspects_for(self, planet_name: str) -> list[Aspect]:
        return [
            a for a in self.aspects
            if a.planet_a == planet_name or a.planet_b == planet_name
        ]

    def get_planets_in_house(self, house_num: int) -> list[PlanetPosition]:
        return [p for p in self.planets.values() if p.house == house_num]


# 宫位领域名称
HOUSE_DOMAINS: dict[int, str] = {
    1: "自我与人格",
    2: "财富与价值观",
    3: "学习与沟通",
    4: "家庭与原生家庭",
    5: "爱情与创造",
    6: "工作与健康",
    7: "婚姻与伴侣",
    8: "生死、欲望与他人资源",
    9: "迁居、高等教育与出国",
    10: "事业与社会地位",
    11: "社交与圈层",
    12: "潜意识与精神世界",
}
