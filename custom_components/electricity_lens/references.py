"""Curated, source-checked EU energy-label reference catalogue.

Values are supplier declarations in EPREL, not independent laboratory
measurements. The catalogue is a dated snapshot, not a market ranking.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TypedDict

from .planning import InputError


class Reference(TypedDict):
    """Energy-label value and its original measurement basis."""

    id: str
    brand: str
    model: str
    category: str
    capacity: str
    value: float
    basis: str
    energy_class: str
    source: str
    checked: str


CATALOG: tuple[Reference, ...] = (
    {
        "id": "2035604",
        "brand": "Miele",
        "model": "WWB360 WCS PWash&8kg",
        "category": "washer",
        "capacity": "8 kg",
        "value": 0.378,
        "basis": "eco_40_60_cycle",
        "energy_class": "A",
        "source": "https://eprel.ec.europa.eu/fiches/washingmachines2019/Fiche_2035604_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "614075",
        "brand": "Miele",
        "model": "WED025 WCS 8kg",
        "category": "washer",
        "capacity": "8 kg",
        "value": 0.470,
        "basis": "eco_40_60_cycle",
        "energy_class": "A",
        "source": "https://eprel.ec.europa.eu/fiches/washingmachines2019/Fiche_614075_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "2176163",
        "brand": "Electrolux",
        "model": "EW2F428BP 914912593",
        "category": "washer",
        "capacity": "8 kg",
        "value": 0.471,
        "basis": "eco_40_60_cycle",
        "energy_class": "A",
        "source": "https://eprel.ec.europa.eu/fiches/washingmachines2019/Fiche_2176163_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "2015243",
        "brand": "Siemens",
        "model": "WG54G2ZWDN",
        "category": "washer",
        "capacity": "10 kg",
        "value": 0.511,
        "basis": "eco_40_60_cycle",
        "energy_class": "A",
        "source": "https://eprel.ec.europa.eu/fiches/washingmachines2019/Fiche_2015243_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "2371469",
        "brand": "HOTPOINT",
        "model": "H 91 ANTI STAIN IRE",
        "category": "washer",
        "capacity": "9 kg",
        "value": 0.442,
        "basis": "eco_40_60_cycle",
        "energy_class": "A",
        "source": "https://eprel.ec.europa.eu/fiches/washingmachines2019/Fiche_2371469_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "1409514",
        "brand": "Bosch",
        "model": "SMS4HMW06E",
        "category": "dishwasher",
        "capacity": "14 place settings",
        "value": 0.849,
        "basis": "eco_cold_fill_cycle",
        "energy_class": "D",
        "source": "https://eprel.ec.europa.eu/fiches/dishwashers2019/Fiche_1409514_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "2015235",
        "brand": "Bosch",
        "model": "SMS2ITW09E",
        "category": "dishwasher",
        "capacity": "13 place settings",
        "value": 0.937,
        "basis": "eco_cold_fill_cycle",
        "energy_class": "E",
        "source": "https://eprel.ec.europa.eu/fiches/dishwashers2019/Fiche_2015235_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "2184043",
        "brand": "Electrolux",
        "model": "EEG88700W 911438531",
        "category": "dishwasher",
        "capacity": "14 place settings",
        "value": 0.488,
        "basis": "eco_cold_fill_cycle",
        "energy_class": "A",
        "source": "https://eprel.ec.europa.eu/fiches/dishwashers2019/Fiche_2184043_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "1991365",
        "brand": "Bosch",
        "model": "SKS6ITB00E",
        "category": "dishwasher",
        "capacity": "6 place settings",
        "value": 0.553,
        "basis": "eco_cold_fill_cycle",
        "energy_class": "E",
        "source": "https://eprel.ec.europa.eu/fiches/dishwashers2019/Fiche_1991365_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "383945",
        "brand": "Liebherr",
        "model": "IRe 5100_098049251",
        "category": "refrigerator",
        "capacity": "308 L",
        "value": 114,
        "basis": "annual_kwh",
        "energy_class": "E",
        "source": "https://eprel.ec.europa.eu/informationsheet/Fiche_383945_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "2040766",
        "brand": "Powerpoint",
        "model": "P35149SKW-A",
        "category": "washer",
        "capacity": "9 kg",
        "value": 0.494,
        "basis": "eco_40_60_cycle",
        "energy_class": "A",
        "source": "https://eprel.ec.europa.eu/fiches/washingmachines2019/Fiche_2040766_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "1994653",
        "brand": "Powerpoint",
        "model": "P35148SKW-A",
        "category": "washer",
        "capacity": "8 kg",
        "value": 0.473,
        "basis": "eco_40_60_cycle",
        "energy_class": "A",
        "source": "https://eprel.ec.europa.eu/fiches/washingmachines2019/Fiche_1994653_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "2764027",
        "brand": "Powerpoint",
        "model": "P351014ML386W",
        "category": "washer",
        "capacity": "10 kg",
        "value": 0.359,
        "basis": "eco_40_60_cycle",
        "energy_class": "A",
        "source": "https://eprel.ec.europa.eu/fiches/washingmachines2019/Fiche_2764027_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "1288108",
        "brand": "Beko",
        "model": "BDIS36120Q 7671502635",
        "category": "dishwasher",
        "capacity": "11 place settings",
        "value": 0.805,
        "basis": "eco_cold_fill_cycle",
        "energy_class": "E",
        "source": "https://eprel.ec.europa.eu/fiches/dishwashers2019/Fiche_1288108_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "2148940",
        "brand": "FRIDGEMASTER",
        "model": "MC55WD24EW/SA",
        "category": "refrigerator",
        "capacity": "274 L",
        "value": 212,
        "basis": "annual_kwh",
        "energy_class": "E",
        "source": "https://eprel.ec.europa.eu/fiches/refrigeratingappliances2019/Fiche_2148940_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "2042398",
        "brand": "WHIRLPOOL",
        "model": "FFB 8469 WV UK",
        "category": "washer",
        "capacity": "8 kg",
        "value": 0.472,
        "basis": "eco_40_60_cycle",
        "energy_class": "A",
        "source": "https://eprel.ec.europa.eu/fiches/washingmachines2019/Fiche_2042398_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "995881",
        "brand": "Gorenje",
        "model": "RKI418EE1",
        "category": "refrigerator",
        "capacity": "260 L",
        "value": 218,
        "basis": "annual_kwh",
        "energy_class": "E",
        "source": "https://eprel.ec.europa.eu/fiches/refrigeratingappliances2019/Fiche_995881_DE.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "1718615",
        "brand": "Powerpoint",
        "model": "P65564FFBL-E",
        "category": "refrigerator",
        "capacity": "231 L",
        "value": 220,
        "basis": "annual_kwh",
        "energy_class": "E",
        "source": "https://eprel.ec.europa.eu/fiches/refrigeratingappliances2019/Fiche_1718615_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "2251449",
        "brand": "Hoover",
        "model": "HLE H9A2DE-80",
        "category": "tumble_dryer",
        "capacity": "9 kg",
        "value": 1.40,
        "basis": "weighted_drying_cycle",
        "energy_class": "E",
        "source": "https://eprel.ec.europa.eu/fiches/tumbledryers20232534/Fiche_2251449_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "2254621",
        "brand": "Candy",
        "model": "CSE H8A2LE-80",
        "category": "tumble_dryer",
        "capacity": "8 kg",
        "value": 1.28,
        "basis": "weighted_drying_cycle",
        "energy_class": "E",
        "source": "https://eprel.ec.europa.eu/fiches/tumbledryers20232534/Fiche_2254621_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "2463594",
        "brand": "Candy",
        "model": "GD 8N1B-S",
        "category": "tumble_dryer",
        "capacity": "8 kg",
        "value": 1.44,
        "basis": "weighted_drying_cycle",
        "energy_class": "E",
        "source": "https://eprel.ec.europa.eu/fiches/tumbledryers20232534/Fiche_2463594_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "2215345",
        "brand": "Beko",
        "model": "B3T42240S",
        "category": "tumble_dryer",
        "capacity": "8 kg",
        "value": 0.96,
        "basis": "weighted_drying_cycle",
        "energy_class": "C",
        "source": "https://eprel.ec.europa.eu/fiches/tumbledryers20232534/Fiche_2215345_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "2463570",
        "brand": "Candy",
        "model": "GD 9N2-80",
        "category": "tumble_dryer",
        "capacity": "9 kg",
        "value": 1.28,
        "basis": "weighted_drying_cycle",
        "energy_class": "D",
        "source": "https://eprel.ec.europa.eu/fiches/tumbledryers20232534/Fiche_2463570_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "2155793",
        "brand": "Candy",
        "model": "BS H9N2B-S",
        "category": "tumble_dryer",
        "capacity": "9 kg",
        "value": 1.28,
        "basis": "weighted_drying_cycle",
        "energy_class": "D",
        "source": "https://eprel.ec.europa.eu/fiches/tumbledryers20232534/Fiche_2155793_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "2365214",
        "brand": "Candy",
        "model": "GDL 8N1-80",
        "category": "tumble_dryer",
        "capacity": "8 kg",
        "value": 1.38,
        "basis": "weighted_drying_cycle",
        "energy_class": "E",
        "source": "https://eprel.ec.europa.eu/fiches/tumbledryers20232534/Fiche_2365214_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "2274355",
        "brand": "Bosch",
        "model": "WQG233DNPL",
        "category": "tumble_dryer",
        "capacity": "8 kg",
        "value": 1.02,
        "basis": "weighted_drying_cycle",
        "energy_class": "C",
        "source": "https://eprel.ec.europa.eu/fiches/tumbledryers20232534/Fiche_2274355_EN.pdf",
        "checked": "2026-12-09",
    },
    {
        "id": "2114833",
        "brand": "Siemens",
        "model": "WT45HVA3",
        "category": "tumble_dryer",
        "capacity": "8 kg",
        "value": 1.32,
        "basis": "weighted_drying_cycle",
        "energy_class": "E",
        "source": "https://eprel.ec.europa.eu/fiches/tumbledryers20232534/Fiche_2114833_EN.pdf",
        "checked": "2026-12-09",
    },
    {
        "id": "2409814",
        "brand": "Electrolux",
        "model": "EW7D495UDE 916900336",
        "category": "tumble_dryer",
        "capacity": "9 kg",
        "value": 1.06,
        "basis": "weighted_drying_cycle",
        "energy_class": "C",
        "source": "https://eprel.ec.europa.eu/fiches/tumbledryers20232534/Fiche_2409814_EN.pdf",
        "checked": "2026-12-09",
    },
    {
        "id": "2680432",
        "brand": "Gorenje",
        "model": "DG2P7E/PL",
        "category": "tumble_dryer",
        "capacity": "7 kg",
        "value": 1.25,
        "basis": "weighted_drying_cycle",
        "energy_class": "E",
        "source": "https://eprel.ec.europa.eu/fiches/tumbledryers20232534/Fiche_2680432_EN.pdf",
        "checked": "2026-12-09",
    },
    {
        "id": "1853560",
        "brand": "Samsung",
        "model": "WW11DG6B85LB",
        "category": "washer",
        "capacity": "11 kg",
        "value": 0.477,
        "basis": "eco_40_60_cycle",
        "energy_class": "A",
        "source": "https://eprel.ec.europa.eu/fiches/washingmachines2019/Fiche_1853560_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "1936846",
        "brand": "Samsung",
        "model": "WW11DB8B95GB",
        "category": "washer",
        "capacity": "11 kg",
        "value": 0.318,
        "basis": "eco_40_60_cycle",
        "energy_class": "A",
        "source": "https://eprel.ec.europa.eu/fiches/washingmachines2019/Fiche_1936846_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "1936861",
        "brand": "Samsung",
        "model": "WW90DG6U85LK",
        "category": "washer",
        "capacity": "9 kg",
        "value": 0.444,
        "basis": "eco_40_60_cycle",
        "energy_class": "A",
        "source": "https://eprel.ec.europa.eu/fiches/washingmachines2019/Fiche_1936861_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "1450863",
        "brand": "Siemens",
        "model": "SN55ZS07CE",
        "category": "dishwasher",
        "capacity": "14 place settings",
        "value": 0.645,
        "basis": "eco_cold_fill_cycle",
        "energy_class": "B",
        "source": "https://eprel.ec.europa.eu/fiches/dishwashers2019/Fiche_1450863_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "1574047",
        "brand": "Siemens",
        "model": "SR63HX74ME",
        "category": "dishwasher",
        "capacity": "10 place settings",
        "value": 0.755,
        "basis": "eco_cold_fill_cycle",
        "energy_class": "E",
        "source": "https://eprel.ec.europa.eu/fiches/dishwashers2019/Fiche_1574047_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "1942205",
        "brand": "Siemens",
        "model": "SN63EX04TE",
        "category": "dishwasher",
        "capacity": "13 place settings",
        "value": 0.635,
        "basis": "eco_cold_fill_cycle",
        "energy_class": "B",
        "source": "https://eprel.ec.europa.eu/fiches/dishwashers2019/Fiche_1942205_EN.pdf",
        "checked": "2026-12-09",
    },
    {
        "id": "2074017",
        "brand": "Bosch",
        "model": "WGG254FLSN",
        "category": "washer",
        "capacity": "10 kg",
        "value": 0.511,
        "basis": "eco_40_60_cycle",
        "energy_class": "A",
        "source": "https://eprel.ec.europa.eu/fiches/washingmachines2019/Fiche_2074017_EN.pdf",
        "checked": "2026-12-09",
    },
    {
        "id": "1910914",
        "brand": "Bosch",
        "model": "WGE02471",
        "category": "washer",
        "capacity": "7 kg",
        "value": 0.402,
        "basis": "eco_40_60_cycle",
        "energy_class": "A",
        "source": "https://eprel.ec.europa.eu/fiches/washingmachines2019/Fiche_1910914_EN.pdf",
        "checked": "2026-12-09",
    },
    {
        "id": "365195",
        "brand": "Bosch",
        "model": "SMD6ZCX60G",
        "category": "dishwasher",
        "capacity": "13 place settings",
        "value": 0.736,
        "basis": "eco_cold_fill_cycle",
        "energy_class": "C",
        "source": "https://eprel.ec.europa.eu/fiches/dishwashers2019/Fiche_365195_EN.pdf",
        "checked": "2026-12-09",
    },
    {
        "id": "1462698",
        "brand": "Bosch",
        "model": "SPS4EKI24E",
        "category": "dishwasher",
        "capacity": "10 place settings",
        "value": 0.593,
        "basis": "eco_cold_fill_cycle",
        "energy_class": "C",
        "source": "https://eprel.ec.europa.eu/fiches/dishwashers2019/Fiche_1462698_EN.pdf",
        "checked": "2026-12-09",
    },
    {
        "id": "260427",
        "brand": "Bosch",
        "model": "KGE39AICA",
        "category": "refrigerator",
        "capacity": "343 L",
        "value": 149,
        "basis": "annual_kwh",
        "energy_class": "C",
        "source": "https://eprel.ec.europa.eu/fiches/refrigeratingappliances2019/Fiche_260427_EN.pdf",
        "checked": "2026-12-09",
    },
    {
        "id": "1368059",
        "brand": "Samsung",
        "model": "RB34C600DSA",
        "category": "refrigerator",
        "capacity": "344 L",
        "value": 204,
        "basis": "annual_kwh",
        "energy_class": "D",
        "source": "https://eprel.ec.europa.eu/fiches/refrigeratingappliances2019/Fiche_1368059_EN.pdf",
        "checked": "2026-12-09",
    },
    {
        "id": "1815274",
        "brand": "Liebherr",
        "model": "Re 1400_091137651",
        "category": "refrigerator",
        "capacity": "125 L",
        "value": 90,
        "basis": "annual_kwh",
        "energy_class": "E",
        "source": "https://eprel.ec.europa.eu/fiches/refrigeratingappliances2019/Fiche_1815274_EN.pdf",
        "checked": "2026-12-09",
    },
    {
        "id": "1259273",
        "brand": "Bosch",
        "model": "KFD96APEA",
        "category": "refrigerator",
        "capacity": "574 L",
        "value": 327,
        "basis": "annual_kwh",
        "energy_class": "E",
        "source": "https://eprel.ec.europa.eu/fiches/refrigeratingappliances2019/Fiche_1259273_EN.pdf",
        "checked": "2026-12-09",
    },
    {
        "id": "1509405",
        "brand": "Samsung",
        "model": "RF59C70TES9",
        "category": "refrigerator",
        "capacity": "649 L",
        "value": 362,
        "basis": "annual_kwh",
        "energy_class": "E",
        "source": "https://eprel.ec.europa.eu/fiches/refrigeratingappliances2019/Fiche_1509405_EN.pdf",
        "checked": "2026-12-09",
    },
    {
        "id": "1432215",
        "brand": "Bosch",
        "model": "KGN27NBEAG",
        "category": "refrigerator",
        "capacity": "255 L",
        "value": 229,
        "basis": "annual_kwh",
        "energy_class": "E",
        "source": "https://eprel.ec.europa.eu/fiches/refrigeratingappliances2019/Fiche_1432215_EN.pdf",
        "checked": "2026-12-09",
    },
    {
        "id": "2227715",
        "brand": "Samsung",
        "model": "BRB80F30BES0",
        "category": "refrigerator",
        "capacity": "298 L",
        "value": 229,
        "basis": "annual_kwh",
        "energy_class": "E",
        "source": "https://eprel.ec.europa.eu/fiches/refrigeratingappliances2019/Fiche_2227715_EN.pdf",
        "checked": "2026-12-09",
    },
    {
        "id": "1750666",
        "brand": "Samsung",
        "model": "RB34C602EWW",
        "category": "refrigerator",
        "capacity": "344 L",
        "value": 254,
        "basis": "annual_kwh",
        "energy_class": "E",
        "source": "https://eprel.ec.europa.eu/fiches/refrigeratingappliances2019/Fiche_1750666_EN.pdf",
        "checked": "2026-12-09",
    },
    {
        "id": "1501946",
        "brand": "Samsung",
        "model": "RB38C636DB1",
        "category": "refrigerator",
        "capacity": "386 L",
        "value": 211,
        "basis": "annual_kwh",
        "energy_class": "D",
        "source": "https://eprel.ec.europa.eu/fiches/refrigeratingappliances2019/Fiche_1501946_EN.pdf",
        "checked": "2026-12-09",
    },
    {
        "id": "1768848",
        "brand": "Samsung",
        "model": "RF24BB620EB1",
        "category": "refrigerator",
        "capacity": "674 L",
        "value": 338,
        "basis": "annual_kwh",
        "energy_class": "E",
        "source": "https://eprel.ec.europa.eu/fiches/refrigeratingappliances2019/Fiche_1768848_EN.pdf",
        "checked": "2026-12-09",
    },
    {
        "id": "1562959",
        "brand": "Bosch",
        "model": "KIV86NSE0",
        "category": "refrigerator",
        "capacity": "267 L",
        "value": 229,
        "basis": "annual_kwh",
        "energy_class": "E",
        "source": "https://eprel.ec.europa.eu/fiches/refrigeratingappliances2019/Fiche_1562959_EN.pdf",
        "checked": "2026-12-10",
    },
    {
        "id": "1233163",
        "brand": "Bosch",
        "model": "KIR81VFE0G",
        "category": "refrigerator",
        "capacity": "310 L",
        "value": 114,
        "basis": "annual_kwh",
        "energy_class": "E",
        "source": "https://eprel.ec.europa.eu/fiches/refrigeratingappliances2019/Fiche_1233163_EN.pdf",
        "checked": "2026-12-10",
    },
    {
        "id": "1562308",
        "brand": "Bosch",
        "model": "KIN86NFE0G",
        "category": "refrigerator",
        "capacity": "260 L",
        "value": 234,
        "basis": "annual_kwh",
        "energy_class": "E",
        "source": "https://eprel.ec.europa.eu/fiches/refrigeratingappliances2019/Fiche_1562308_EN.pdf",
        "checked": "2026-12-10",
    },
    {
        "id": "2492872",
        "brand": "AEG",
        "model": "ORC6M301DV 925993849",
        "category": "refrigerator",
        "capacity": "304 L",
        "value": 194,
        "basis": "annual_kwh",
        "energy_class": "D",
        "source": "https://eprel.ec.europa.eu/fiches/refrigeratingappliances2019/Fiche_2492872_EN.pdf",
        "checked": "2026-12-10",
    },
    {
        "id": "270737",
        "brand": "Liebherr",
        "model": "ICBN 3324_993053751",
        "category": "refrigerator",
        "capacity": "247 L",
        "value": 224.84,
        "basis": "annual_kwh",
        "energy_class": "E",
        "source": "https://eprel.ec.europa.eu/fiches/refrigeratingappliances2019/Fiche_270737_EN.pdf",
        "checked": "2026-12-10",
    },
)


class CatalogResult(TypedDict):
    """Matching declarations; never a guessed device identity."""

    references: list[Reference]


class Comparison(TypedDict):
    """Comparison against the selected declaration at the supplied usage."""

    reference: Reference
    expected_week_kwh: float
    observed_week_kwh: float | None
    difference_kwh: float | None
    difference_percent: float | None


class ReferenceMatch(TypedDict):
    """An exact candidate only when the catalogue match is unique."""

    reference: Reference | None
    candidates: int


def match_reference(data: Mapping[str, object]) -> ReferenceMatch:
    """Match manufacturer and model conservatively against the local catalogue.

    Both fields must be complete; case and surrounding or repeated whitespace
    are ignored, but punctuation and model suffixes are significant. Ambiguous
    matches are never selected. A match is a candidate, not proof that the
    energy meter measures that appliance.

    Raises:
        InputError: An identity field is not a supported string.
    """
    brand = data.get("brand")
    model = data.get("model")
    for field in (brand, model):
        if field is not None and (not isinstance(field, str) or len(field) > 200):
            raise InputError("Invalid device identity")
    if not isinstance(brand, str) or not isinstance(model, str):
        return {"reference": None, "candidates": 0}

    def normalized(value: str) -> str:
        return " ".join(value.split()).lower()

    brand_key, model_key = normalized(brand), normalized(model)
    if not brand_key or not model_key:
        return {"reference": None, "candidates": 0}
    matches = [
        item
        for item in CATALOG
        if normalized(item["brand"]) == brand_key
        and normalized(item["model"]) == model_key
    ]
    return {
        "reference": matches[0].copy() if len(matches) == 1 else None,
        "candidates": len(matches),
    }


def reference_catalog(data: Mapping[str, object]) -> CatalogResult:
    """Search the dated local catalogue by exact ID or model/brand substring.

    Raises:
        InputError: The search input is invalid.
    """
    query = data.get("query", "")
    if not isinstance(query, str) or len(query) > 200:
        raise InputError("Invalid reference query")
    needle = query.strip().casefold()
    return {
        "references": [
            item.copy()
            for item in CATALOG
            if needle in f"{item['brand']} {item['model']}".casefold()
            or needle == item["id"]
        ]
    }


def compare_reference(data: Mapping[str, object]) -> Comparison:
    """Compare a complete measured week with an explicitly chosen label.

    Cycle labels require a user-confirmed count for the same week and
    comparable eco programme; washer values are weighted over full and
    partial loads. Annual labels use a simple 7/365 conversion.
    No efficiency grade or device identification is inferred from real use.

    Raises:
        InputError: The reference or supplied comparison inputs are invalid.
    """
    selected = data.get("id")
    item = next((entry for entry in CATALOG if entry["id"] == selected), None)
    if item is None:
        raise InputError("Unknown reference")
    if item["basis"] == "annual_kwh":
        expected = item["value"] * 7 / 365
    else:
        cycles = data.get("cycles")
        if (
            isinstance(cycles, bool)
            or not isinstance(cycles, int)
            or not 1 <= cycles <= 1000
        ):
            raise InputError("Expected a confirmed weekly cycle count")
        expected = item["value"] * cycles
    observed = data.get("observed")
    if observed is not None and (
        isinstance(observed, bool)
        or not isinstance(observed, int | float)
        or not 0 <= observed <= 1e9
    ):
        raise InputError("Invalid observed energy")
    actual = float(observed) if observed is not None else None
    difference = actual - expected if actual is not None else None
    return {
        "reference": item.copy(),
        "expected_week_kwh": expected,
        "observed_week_kwh": actual,
        "difference_kwh": difference,
        "difference_percent": difference / expected * 100
        if difference is not None
        else None,
    }
