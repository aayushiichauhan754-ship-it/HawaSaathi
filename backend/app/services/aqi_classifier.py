"""Indian CPCB National Air Quality Index (NAQI) calculation and classification."""

from typing import Dict, List, Literal, Optional, Tuple

from app.models.air_quality import AqiCategoryInfo, AqiCategoryName, PollutantReadings

MIN_AQI = 0
MAX_AQI = 500
MIN_CONCENTRATION = 0.0
AQI_GOOD_MAX = 50
AQI_SATISFACTORY_MAX = 100
AQI_MODERATE_MAX = 200
AQI_POOR_MAX = 300
AQI_VERY_POOR_MAX = 400
POLLUTANT_FIELDS: Tuple[str, ...] = ("pm2_5", "pm10", "no2", "o3", "co")

# Tuple format: (bp_lo, bp_hi, i_lo, i_hi)
Breakpoint = Tuple[float, float, int, int]
BadgeTone = Literal[
    "good",
    "satisfactory",
    "moderate",
    "poor",
    "very_poor",
    "severe",
    "neutral",
]
CategorySpec = Tuple[int, AqiCategoryName, str, BadgeTone, str, str]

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

POLLUTANT_DISPLAY_NAMES: Dict[str, str] = {
    "pm2_5": "PM2.5",
    "pm10": "PM10",
    "no2": "NO2",
    "o3": "O3",
    "co": "CO",
}

_AQI_CATEGORY_SPECS: Tuple[CategorySpec, ...] = (
    (
        AQI_GOOD_MAX,
        "Good",
        "#0D9488",
        "good",
        "shield-check",
        "Minimal air pollution impact; normal outdoor routines and window ventilation are suitable.",
    ),
    (
        AQI_SATISFACTORY_MAX,
        "Satisfactory",
        "#16A34A",
        "satisfactory",
        "leaf",
        "Generally acceptable air quality; sensitive individuals can monitor comfort during peak traffic.",
    ),
    (
        AQI_MODERATE_MAX,
        "Moderately Polluted",
        "#D97706",
        "moderate",
        "alert-circle",
        "Elevated particulate or gas levels; prefer lower-traffic corridors and midday ventilation.",
    ),
    (
        AQI_POOR_MAX,
        "Poor",
        "#EA580C",
        "poor",
        "alert-triangle",
        "Noticeable pollution burden; shift vigorous outdoor activity indoors and prioritize transit/masks.",
    ),
    (
        AQI_VERY_POOR_MAX,
        "Very Poor",
        "#DC2626",
        "very_poor",
        "shield-alert",
        "High smog levels; keep outdoor exposure brief, seal drafts during peak hours, and avoid indoor smoke.",
    ),
)

_SEVERE_SPEC: CategorySpec = (
    MAX_AQI,
    "Severe",
    "#881337",
    "severe",
    "octagon-alert",
    "Severe pollution episode; avoid non-essential outdoor exertion, keep windows closed, and run HEPA filtration if available.",
)


def compute_sub_index(pollutant: str, concentration: Optional[float]) -> Optional[int]:
    """Calculate the CPCB NAQI sub-index for one pollutant via linear interpolation.

    Args:
        pollutant: Pollutant field identifier (e.g., ``pm2_5`` or ``no2``).
        concentration: Measured or estimated concentration in CPCB units.

    Returns:
        Integer sub-index clamped to ``[0, 500]``, or ``None`` if invalid/missing.
    """
    if concentration is None or concentration < MIN_CONCENTRATION:
        return None
    table = CPCB_BREAKPOINTS.get(pollutant)
    if not table:
        return None
    if concentration >= table[-1][1]:
        return MAX_AQI

    for idx, (bp_lo, bp_hi, i_lo, i_hi) in enumerate(table):
        in_bucket = (idx == 0 and concentration <= bp_hi) or (
            idx > 0 and bp_lo < concentration <= bp_hi
        )
        if in_bucket:
            ratio = (i_hi - i_lo) / (bp_hi - bp_lo)
            value = ratio * (concentration - bp_lo) + i_lo
            return int(round(max(float(MIN_AQI), min(float(MAX_AQI), value))))
    return None


def compute_indian_aqi(
    pollutants: PollutantReadings,
) -> Tuple[Optional[int], Optional[str]]:
    """Compute overall Indian NAQI as the maximum sub-index across pollutants.

    Args:
        pollutants: Current pollutant concentration readings.

    Returns:
        Tuple of ``(indian_aqi, dominant_pollutant_label)``, or ``(None, None)``
        when no valid pollutant readings are present.
    """
    sub_indices: Dict[str, int] = {}
    for field_name in POLLUTANT_FIELDS:
        val = getattr(pollutants, field_name)
        sub = compute_sub_index(field_name, val)
        if sub is not None:
            sub_indices[field_name] = sub

    if not sub_indices:
        return None, None

    dominant_key = max(sub_indices, key=lambda key: sub_indices[key])
    return sub_indices[dominant_key], POLLUTANT_DISPLAY_NAMES[dominant_key]


def _build_unavailable_category() -> AqiCategoryInfo:
    """Return neutral AQI category metadata when live telemetry is unavailable.

    Returns:
        ``AqiCategoryInfo`` representing missing/unavailable AQI data.
    """
    return AqiCategoryInfo(
        category="Unavailable",
        color_hex="#64748B",
        badge_tone="neutral",
        icon_name="cloud-off",
        short_guidance="Live air-quality data is currently unavailable for this location.",
        dominant_pollutant=None,
    )


def classify_indian_aqi(
    aqi_value: Optional[int],
    dominant_pollutant: Optional[str] = None,
) -> AqiCategoryInfo:
    """Map a numeric Indian NAQI value to accessible category metadata.

    Args:
        aqi_value: Computed Indian NAQI value (0-500), or ``None`` if unavailable.
        dominant_pollutant: Display name of the dominant pollutant if known.

    Returns:
        Structured ``AqiCategoryInfo`` with colors, icon, and guidance.
    """
    if aqi_value is None:
        return _build_unavailable_category()

    matched = next(
        (spec for spec in _AQI_CATEGORY_SPECS if aqi_value <= spec[0]),
        _SEVERE_SPEC,
    )
    _, category, color_hex, badge_tone, icon_name, guidance = matched
    return AqiCategoryInfo(
        category=category,
        color_hex=color_hex,
        badge_tone=badge_tone,
        icon_name=icon_name,
        short_guidance=guidance,
        dominant_pollutant=dominant_pollutant,
    )
