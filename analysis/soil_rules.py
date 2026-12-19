"""Interpretation rules shared by the analysis scripts.

pH classes and N / P / K ratings follow the thresholds used by India's
Soil Health Card (SHC) scheme, so our ratings match the government lab
classification of the same values.

SHC reports available N / P / K in kg/ha. The Arduino NPK probe reports
mg/kg, so sensor values are converted with the usual factor of 2.24
(top 15 cm of soil, bulk density about 1.5 g/cm3). The project's CSV files
store mg/kg; SHC values are divided by 2.24 on import.
"""

MGKG_TO_KGHA = 2.24

# (upper limit inclusive, name) - SHC pH ranges
PH_CLASSES = [
    (4.5, "Strongly acidic"),
    (5.5, "Moderately acidic"),
    (6.5, "Slightly acidic"),
    (7.5, "Normal"),
    (8.5, "Slightly alkaline"),
    (9.5, "Moderately alkaline (sodic)"),
    (14.1, "Strongly alkaline (highly sodic)"),
]

# (low_below, high_above) in kg/ha - SHC ratings
NPK_LIMITS = {
    "N": (280, 560),
    "P": (10, 25),
    "K": (120, 280),
}


def ph_class(ph: float) -> str:
    for upper, name in PH_CLASSES:
        if ph <= upper:
            return name
    return PH_CLASSES[-1][1]


def rating_kgha(nutrient: str, kg_ha: float) -> str:
    low, high = NPK_LIMITS[nutrient]
    if kg_ha < low:
        return "Low"
    if kg_ha > high:
        return "High"
    return "Medium"


def nutrient_rating(nutrient: str, mg_per_kg: float) -> str:
    return rating_kgha(nutrient, mg_per_kg * MGKG_TO_KGHA)


def assessment(ph: float, n: float, p: float, k: float) -> str:
    """One-line soil health note for a site (n, p, k in mg/kg)."""
    notes = []
    if ph <= 5.5:
        notes.append("acidic - liming may help")
    elif ph > 8.5:
        notes.append("sodic - gypsum / organic matter may help")
    else:
        notes.append("pH suits most crops")
    low = [name for name, val in (("N", n), ("P", p), ("K", k))
           if nutrient_rating(name, val) == "Low"]
    if low:
        notes.append("low " + ", ".join(low))
    else:
        notes.append("no nutrient rated low")
    return "; ".join(notes)
