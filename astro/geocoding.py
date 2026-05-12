"""Geocoding: city name → latitude, longitude, timezone.

Priority:
  1. Built-in CITIES database (astro/cities.py)
  2. Nominatim (OpenStreetMap, free)
  3. Google Geocoding API (if key provided)
"""
from __future__ import annotations

import logging

from astro.cities import CITIES
from config import GOOGLE_GEOCODING_API_KEY

logger = logging.getLogger(__name__)

_tf = None


def _get_tf():
    global _tf
    if _tf is None:
        from timezonefinder import TimezoneFinder
        _tf = TimezoneFinder()
    return _tf


def geocode_city(city_name: str) -> dict:
    """
    Returns {"latitude", "longitude", "timezone", "display_name"}.
    Raises ValueError if city not found.
    """
    name = city_name.strip()

    # 1. Built-in database — exact match
    if name in CITIES:
        lat, lng, tz = CITIES[name]
        return {"latitude": lat, "longitude": lng, "timezone": tz, "display_name": name}

    # Case-insensitive fallback
    name_lower = name.lower()
    for k, (lat, lng, tz) in CITIES.items():
        if k.lower() == name_lower:
            return {"latitude": lat, "longitude": lng, "timezone": tz, "display_name": k}

    # 2. Nominatim (OpenStreetMap)
    try:
        from geopy.geocoders import Nominatim
        geolocator = Nominatim(user_agent="astro-reasoning-engine-v1")
        location = geolocator.geocode(name, timeout=8)
        if location:
            lat, lng = location.latitude, location.longitude
            tf = _get_tf()
            tz = tf.timezone_at(lat=lat, lng=lng) or "UTC"
            return {
                "latitude": lat,
                "longitude": lng,
                "timezone": tz,
                "display_name": location.address,
            }
    except Exception as e:
        logger.warning(f"Nominatim failed for {name!r}: {e}")

    # 3. Google Geocoding API
    if GOOGLE_GEOCODING_API_KEY:
        try:
            from geopy.geocoders import GoogleV3
            geolocator = GoogleV3(api_key=GOOGLE_GEOCODING_API_KEY)
            location = geolocator.geocode(name, timeout=8)
            if location:
                lat, lng = location.latitude, location.longitude
                tf = _get_tf()
                tz = tf.timezone_at(lat=lat, lng=lng) or "UTC"
                return {
                    "latitude": lat,
                    "longitude": lng,
                    "timezone": tz,
                    "display_name": location.address,
                }
        except Exception as e:
            logger.warning(f"Google Geocoding failed for {name!r}: {e}")

    raise ValueError(f"找不到城市「{name}」，请检查拼写或直接输入出生地经纬度")
