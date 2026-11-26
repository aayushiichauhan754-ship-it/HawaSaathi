"""Indian CPCB National Air Quality Index (NAQI) calculation and classification."""

from typing import Dict, List, Optional, Tuple
from app.models.air_quality import AqiCategoryInfo, PollutantReadings


# Tuple format: (bp_lo, bp_hi, i_lo, i_hi)
Breakpoint = Tuple[float, float, int, int]

CPCB_BREAKPOINTS: Dict[str, List[Breakpoint]] = {
    "pm2_5": [
        (0.0, 30.0, 0, 50),
        (30.0, 60.0, 51, 100),
        (60.0, 90.0, 101, 200),
        (90.0, 120.0, 201, 300),
        (120.0, 250.0, 301, 400),
        (250.0, 380.0, 401, 500),
    ],
    "pm10": [
        (0.0, 50.0, 0, 50),
        (50.0, 100.0, 51, 100),
        (100.0, 250.0, 101, 200),
        (250.0, 350.0, 201, 300),
        (350.0, 430.0, 301, 400),
        (430.0, 550.0, 401, 500),
    ],
    "no2": [
        (0.0, 40.0, 0, 50),
        (40.0, 80.0, 51, 100),
        (80.0, 180.0, 101, 200),
        (180.0, 280.0, 201, 300),
        (280.0, 400.0, 301, 400),
        (400.0, 520.0, 401, 500),
    ],
    "o3": [
        (0.0, 50.0, 0, 50),
        (50.0, 100.0, 51, 100),
        (100.0, 168.0, 101, 200),
        (168.0, 208.0, 201, 300),
        (208.0, 748.0, 301, 400),
        (748.0, 900.0, 401, 500),
    ],
    "co": [
        # CO breakpoints in mg/m3 (CPCB 8-hr)
        (0.0, 1.0, 0, 50),
        (1.0, 2.0, 51, 100),
        (2.0, 10.0, 101, 200),
        (10.0, 17.0, 201, 300),
        (17.0, 34.0, 301, 400),
        (34.0, 46.0, 401, 500),
    ],
}

POLLUTANT_DISPLAY_NAMES = {
    "pm2_5": "PM2.5",
    "pm10": "PM10",
    "no2": "NO2",
    "o3": "O3",
    "co": "CO",
}


def compute_sub_index(pollutant: str, concentration: Optional[float]) -> Optional[int]:
    """Calculate CPCB NAQI sub-index for a single pollutant via linear interpolation."""
    if concentration is None or concentration < 0:
        return None
    table = CPCB_BREAKPOINTS.get(pollutant)
    if not table:
        return None

    # Cap values above the highest breakpoint ceiling at 500
    max_bp = table[-1][1]
    if concentration >= max_bp:
        return 500

    for idx, (bp_lo, bp_hi, i_lo, i_hi) in enumerate(table):
        is_first = idx == 0
        if (is_first and concentration <= bp_hi) or (not is_first and bp_lo < concentration <= bp_hi):
            ratio = (i_hi - i_lo) / (bp_hi - bp_lo)
            value = ratio * (concentration - bp_lo) + i_lo
            return int(round(max(0.0, min(500.0, value))))

    return None


def compute_indian_aqi(pollutants: PollutantReadings) -> Tuple[Optional[int], Optional[str]]:
    """Compute overall Indian NAQI as max of available sub-indices and identify dominant pollutant."""
    sub_indices: Dict[str, int] = {}
    for field_name in ("pm2_5", "pm10", "no2", "o3", "co"):
        val = getattr(pollutants, field_name)
        sub = compute_sub_index(field_name, val)
        if sub is not None:
            sub_indices[field_name] = sub

    if not sub_indices:
        return None, None

    dominant_key = max(sub_indices, key=lambda k: sub_indices[k])
    return sub_indices[dominant_key], POLLUTANT_DISPLAY_NAMES[dominant_key]


def classify_indian_aqi(
    aqi_value: Optional[int],
    dominant_pollutant: Optional[str] = None,
) -> AqiCategoryInfo:
    """Map numeric Indian NAQI (0-500) to accessible category metadata."""
    if aqi_value is None:
        return AqiCategoryInfo(
            category="Unavailable",
            color_hex="#64748B",
            badge_tone="neutral",
            icon_name="cloud-off",
            short_guidance="Live air-quality data is currently unavailable for this location.",
            dominant_pollutant=None,
        )

    if aqi_value <= 50:
        return AqiCategoryInfo(
            category="Good",
            color_hex="#0D9488",
            badge_tone="good",
            icon_name="shield-check",
            short_guidance="Minimal air pollution impact; normal outdoor routines and window ventilation are suitable.",
            dominant_pollutant=dominant_pollutant,
        )
    if aqi_value <= 100:
        return AqiCategoryInfo(
            category="Satisfactory",
            color_hex="#16A34A",
            badge_tone="satisfactory",
            icon_name="leaf",
            short_guidance="Generally acceptable air quality; sensitive individuals can monitor comfort during peak traffic.",
            dominant_pollutant=dominant_pollutant,
        )
    if aqi_value <= 200:
        return AqiCategoryInfo(
            category="Moderately Polluted",
            color_hex="#D97706",
            badge_tone="moderate",
            icon_name="alert-circle",
            short_guidance="Elevated particulate or gas levels; prefer lower-traffic corridors and midday ventilation.",
            dominant_pollutant=dominant_pollutant,
        )
    if aqi_value <= 300:
        return AqiCategoryInfo(
            category="Poor",
            color_hex="#EA580C",
            badge_tone="poor",
            icon_name="alert-triangle",
            short_guidance="Noticeable pollution burden; shift vigorous outdoor activity indoors and prioritize transit/masks.",
            dominant_pollutant=dominant_pollutant,
        )
    if aqi_value <= 400:
        return AqiCategoryInfo(
            category="Very Poor",
            color_hex="#DC2626",
            badge_tone="very_poor",
            icon_name="shield-alert",
            short_guidance="High smog levels; keep outdoor exposure brief, seal drafts during peak hours, and avoid indoor smoke.",
            dominant_pollutant=dominant_pollutant,
        )
    return AqiCategoryInfo(
        category="Severe",
        color_hex="#881337",
        badge_tone="severe",
        icon_name="octagon-alert",
        short_guidance="Severe pollution episode; avoid non-essential outdoor exertion, keep windows closed, and run HEPA filtration if available.",
        dominant_pollutant=dominant_pollutant,
    )

