"""Write custom_components/electricity_lens/translations/*.json.

Custom integrations ship finished translation files; Home Assistant's
strings.json references are not resolved for them. Many forms share fields and
appear in the first setup as well as when adding or changing a category, so
the texts are written once here and put together per step.

Run: python scripts/translations.py
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

OUT = Path(__file__).parent.parent / "custom_components/electricity_lens/translations"

TEXTS: dict[str, dict[str, Any]] = {
    "en": {
        "categories": {
            "pv": "Solar",
            "heat_pump": "Heat pump",
            "wallbox": "Electric car",
        },
        "add": {
            "pv": "Add solar",
            "heat_pump": "Add heat pump",
            "wallbox": "Add electric car",
        },
        "overview": {
            "title": "HA Eco",
            "description": "Computes the consumption, electricity mix, and costs of your household and of each device. If you like, also what your solar panels, heat pump, and electric car have saved, and when they pay for themselves.\n\nFrom your energy dashboard:\n{grid} Grid import with electricity price\n{export} Feed-in\n{compensation} Feed-in compensation\n✓ Solar production: {solar} sources\n{battery} Battery\n✓ Individual devices: {devices}",
            "no_devices": "Heat pump and electric car need individual devices in the [energy dashboard](/config/energy).",
            "no_solar": "Solar needs solar production in the [energy dashboard](/config/energy).",
            "household_only": "Without solar production and individual devices in the [energy dashboard](/config/energy), only the household is computed.",
            "categories": "Which savings should be evaluated? (optional)",
        },
        "household": {
            "title": "Household",
            "description": "Optional. The standing charge is added to the grid costs. Cheap and expensive hours follow from your grid price on their own.",
        },
        "options": {
            "title": "What do you want to change?",
            "household": "Standing charge",
            "household_description": "A new standing charge applies from the next full hour.",
            "recompute": "Computes everything again with the current data: the household and all savings. For example after you corrected a wrong reading in the statistics. Your values stay as they are.",
        },
        "statistics": {
            "household": "Household",
            "other": "Other",
            "area_grid": "Grid",
            "area_solar": "Solar",
            "energy": "consumption",
            "solar": "solar power",
            "cost": "costs",
            "solar_cost": "solar power costs",
            "cheap": "cheap grid power",
            "cheap_cost": "cheap grid power costs",
            "expensive": "expensive grid power",
            "expensive_cost": "expensive grid power costs",
            "grid_cost": "Grid costs",
            "grid_import_cost": "Grid import costs",
            "grid_feed_in": "Feed-in compensation",
            "grid_standing_charge": "Standing charge",
            "grid_cheap_saving": "Tariff saving",
            "grid_hours": "Counted hours",
            "grid_cheap_hours": "Cheap hours",
            "grid_expensive_hours": "Expensive hours",
            "heat": "heat",
            "distance": "distance",
            "alternative_cost": "comparison costs",
            "solar_saving": "saving by solar power",
            "battery_saving": "battery saving",
            "saving": "saving",
        },
        "pv": {
            "description": "Data available from {since}. HA Eco calculates solar savings only from this date; earlier production is not included. This is not the plant's commissioning date. Production, feed-in, battery, and electricity prices come from the energy dashboard.",
            "no_export": "**The energy dashboard has no feed-in.** All solar power then counts as used in the house.",
        },
        "heat_pump": "Compares the heat pump with your former heating, if there was one.",
        "wallbox": "Compares the electric car with a combustion car, if you like. What is charged at the wallbox is measured.",
        "values": {
            "title": "Average since {since}",
            "gas": "For the time since {since}, Home Assistant does not know your gas prices. Enter averages. They also apply from now on, until you change them. Savings are counted only from this date; earlier savings are not included. This is the start of meter data, not the installation or purchase date.",
            "oil": "For the time since {since}, Home Assistant does not know your heating oil prices. Enter averages. They also apply from now on, until you change them. Savings are counted only from this date; earlier savings are not included. This is the start of meter data, not the installation or purchase date.",
            "lpg": "For the time since {since}, Home Assistant does not know your LPG prices. Enter averages. They also apply from now on, until you change them. Savings are counted only from this date; earlier savings are not included. This is the start of meter data, not the installation or purchase date.",
            "pellets": "For the time since {since}, Home Assistant does not know your pellet prices. Enter averages. They also apply from now on, until you change them. Savings are counted only from this date; earlier savings are not included. This is the start of meter data, not the installation or purchase date.",
            "district_heating": "For the time since {since}, Home Assistant does not know your district heating prices. Enter averages. They also apply from now on, until you change them. Savings are counted only from this date; earlier savings are not included. This is the start of meter data, not the installation or purchase date.",
            "electric": "For the time since {since}, Home Assistant does not know your heating electricity prices. Enter averages. They also apply from now on, until you change them. Savings are counted only from this date; earlier savings are not included. This is the start of meter data, not the installation or purchase date.",
            "none": "Without a former heating there is nothing to compare with, so there is no saving. HA Eco shows the heat pump's heat, COP, and heat price. The values apply since {since} and from now on, until you change them.",
            "wallbox": "For the time since {since}, Home Assistant knows neither fuel prices nor consumptions. Enter averages. They also apply from now on, until you change them. Savings are counted only from this date; earlier savings are not included. This is the start of meter data, not the installation or purchase date.",
            "wallbox_none": "Without a comparison there is no saving. HA Eco shows the charging costs, their mix, and the average price. A tariff of your own applies since {since} and from now on, until you change it.",
        },
        "now": {
            "title": "Values from now on",
            "description": "New values apply from the next full hour. What was computed stays.",
        },
        "before": {
            "title": "Before the setup",
            "description": "Averages for {since} to {until}. If you change them, this period is computed again.",
        },
        "meters": {
            "title": "Meters and extra cost",
            "description": "Other meters or another former heating compute everything again. The extra cost applies at once.",
        },
        "investment": {"title": "Purchase cost"},
        "recompute": {
            "title": "Recompute",
            "pv": "Computes the solar saving again with the current data, for example after you corrected a wrong reading in the statistics. Your values stay as they are.",
            "heat_pump": "Computes the heat pump again with the current data, for example after you corrected a wrong reading in the statistics. Your values stay as they are.",
            "wallbox": "Computes the electric car again with the current data, for example after you corrected a wrong reading in the statistics. Your values stay as they are.",
        },
        "menu": {
            "title": "What do you want to change?",
            "now": "Values from now on",
            "before": "Averages before the setup",
            "meters": "Meters and extra cost",
            "investment": "Purchase cost",
            "recompute": "Recompute",
            "historical": "Historical saving",
        },
        "historical": {
            "title": "Historical energy data",
            "description": "Enter totals from the start date through the moment you save (today). These values replace all Home Assistant recorder data in that interval; HA Eco resumes meter-based calculations at the next full hour. No partial periods or artificial hourly/monthly history are calculated.",
        },
        "fields": {
            "investment": ("Purchase cost (optional)", "For the payback"),
            "historical_enabled": (
                "Include historical energy data",
                "Can be disabled at any time; entered values are preserved.",
            ),
            "historical_saving": (
                "Total saving so far",
                "Total amount in your Home Assistant currency. Not the investment cost.",
            ),
            "historical_since": (
                "Period start date",
                "Date from which this total amount applies.",
            ),
            "since": (
                "Start of the total period",
                "Start of the period covered by the totals below through the time you save. It may be before or after Home Assistant recording began.",
            ),
            "solar_kwh": (
                "Solar production",
                "Total PV production in kWh from the start date through saving.",
            ),
            "export_kwh": (
                "Energy fed into the grid",
                "Total energy exported to the grid in kWh over the same period.",
            ),
            "battery_charge_kwh": (
                "Battery charged",
                "Total energy charged into the battery over the same period.",
            ),
            "battery_discharge_kwh": (
                "Battery discharged",
                "Total energy discharged from the battery over the same period.",
            ),
            "electricity_kwh": (
                "Electricity consumed",
                "Total electricity consumed by the heat pump or charged into the car, in kWh.",
            ),
            "heat_kwh": (
                "Useful heat produced",
                "Measured heat over the same period. Takes precedence over COP.",
            ),
            "electricity_price": (
                "Average electricity price",
                "Average price per kWh for the entire period from the start date through saving. For dynamic tariffs, use a consumption-weighted average where possible.",
            ),
            "feed_in_price": (
                "Average feed-in compensation",
                "Average compensation per exported kWh over the same period.",
            ),
            "battery_investment": (
                "Battery purchase cost (optional)",
                "The battery's own payback starts with its first recorded charge or discharge; earlier savings are not included. Enter the battery cost here only; the PV purchase cost above must exclude it. The PV payback includes both.",
            ),
            "standing_charge": (
                "Standing charge per month (optional)",
                "As on the electricity bill; billed by the day, as suppliers do",
            ),
            "meters": (
                "Electricity consumption",
                "Total meter, or heating and hot water separately",
            ),
            "heat_device": (
                "Heat meter device (optional)",
                "Takes over the device's heat meter; with several, choose them below",
            ),
            "heat_meters": (
                "Produced heat (optional)",
                "Select heat meters in the same order as their matching electricity meters; COP is needed until all have data",
            ),
            "heating": (
                "Former heating",
                "None, as in a new build: no saving, but heat, COP, and heat price",
            ),
            "gas_price": ("Gas price", "Unit price on the gas bill"),
            "oil_price": ("Heating oil price", "Average price per litre"),
            "lpg_price": ("LPG price", "Average price per litre"),
            "pellets_price": ("Pellet price", "Average price per kilogram"),
            "district_heating_price": (
                "District heating price",
                "Unit price per kWh on the heating bill",
            ),
            "electric_price": (
                "Heating electricity price",
                "Unit price per kWh of the former heating tariff",
            ),
            "fuel_price": ("Fuel price", None),
            "scop": ("COP", "Estimates the heat from the electricity consumption"),
            "scop_entity": (
                "COP sensor (optional)",
                "Provides the current COP; replaces the manual value from now on",
            ),
            "tariff": (
                "Own electricity tariff (optional)",
                "Only with a separate heat pump tariff; otherwise the energy dashboard's price counts",
            ),
            "gas_price_entity": (
                "Gas price sensor (optional)",
                "Replaces the average from now on",
            ),
            "oil_price_entity": (
                "Heating oil price sensor (optional)",
                "Replaces the average from now on",
            ),
            "lpg_price_entity": (
                "LPG price sensor (optional)",
                "Replaces the average from now on",
            ),
            "pellets_price_entity": (
                "Pellet price sensor (optional)",
                "Replaces the average from now on",
            ),
            "district_heating_price_entity": (
                "District heating price sensor (optional)",
                "Replaces the average from now on",
            ),
            "electric_price_entity": (
                "Heating electricity price sensor (optional)",
                "Replaces the average from now on",
            ),
            "fuel_price_entity": (
                "Fuel price sensor (optional)",
                "Replaces the average from now on",
            ),
            "ev_consumption": (
                "Electric car consumption",
                "At the wallbox with charging losses, usually 10–15 % above the car's display. With several cars, their average.",
            ),
            "combustion_consumption": (
                "Combustion car consumption",
                "What a comparable combustion car would have used",
            ),
            "ev_consumption_entity": (
                "EV consumption sensor (optional)",
                "Provides the current consumption in kWh/100 km from the changeover time",
            ),
            "combustion_consumption_entity": (
                "Combustion car consumption sensor (optional)",
                "Provides the current comparison consumption in l/100 km from the changeover time",
            ),
        },
        "overrides": {
            "heat_pump_investment": (
                "Extra cost (optional)",
                "Extra purchase cost over the former heating. For the payback.",
            ),
            "wallbox_investment": (
                "Extra cost (optional)",
                "Extra purchase cost over a combustion car. For the payback.",
            ),
            "wallbox_meters": ("Charging meters", "Wallbox or charging points"),
            "comparison": (
                "Compared with",
                "Nothing, as for a second car: no saving, but charging costs and mix",
            ),
            "wallbox_tariff": (
                "Own electricity tariff (optional)",
                "Only with a separate tariff for the car; otherwise the energy dashboard's price counts",
            ),
            "scop_until": (
                "COP",
                "Estimates the heat until {heat_until}; there are no readings before",
            ),
            "scop_before": (
                "COP",
                "Estimates the heat where none was measured",
            ),
            "now_gas_price_entity": (
                "Gas price sensor (optional)",
                "Replaces the gas price",
            ),
            "now_oil_price_entity": (
                "Heating oil price sensor (optional)",
                "Replaces the heating oil price",
            ),
            "now_lpg_price_entity": (
                "LPG price sensor (optional)",
                "Replaces the LPG price",
            ),
            "now_pellets_price_entity": (
                "Pellet price sensor (optional)",
                "Replaces the pellet price",
            ),
            "now_district_heating_price_entity": (
                "District heating price sensor (optional)",
                "Replaces the district heating price",
            ),
            "now_electric_price_entity": (
                "Heating electricity price sensor (optional)",
                "Replaces the heating electricity price",
            ),
            "now_fuel_price_entity": (
                "Fuel price sensor (optional)",
                "Replaces the fuel price",
            ),
            "historical_heat_pump_electricity_kwh": (
                "Historical electricity total",
                "Total heat-pump electricity consumption from the start date through saving.",
            ),
            "historical_wallbox_electricity_kwh": (
                "Historical electricity total",
                "Total energy charged at the wallbox from the start date through saving.",
            ),
            "historical_scop": (
                "Seasonal COP",
                "Estimates heat from electricity when no measured heat total is entered.",
            ),
            "historical_fuel_price": (
                "Average fuel price",
                "Consumption-weighted average price of the former heating fuel or petrol over the same period.",
            ),
            "historical_ev_consumption": (
                "Electric car consumption",
                "Average kWh per 100 km at the wallbox, including charging losses.",
            ),
            "historical_combustion_consumption": (
                "Combustion car consumption",
                "Average fuel consumption of a comparable combustion car in litres per 100 km.",
            ),
        },
        "heating": {
            "gas": "Gas",
            "oil": "Oil",
            "lpg": "LPG",
            "pellets": "Pellets",
            "district_heating": "District heating",
            "electric": "Electric heating",
            "none": "None (new build)",
        },
        "comparison": {"combustion": "Combustion car", "none": "Nothing"},
        "errors": {
            "meters_required": "Choose at least one meter.",
            "heating_required": "Choose the former heating.",
            "heat_device_none": "This device has no energy meter. Choose the heat meters below.",
            "heat_device_ambiguous": "This device has several energy meters. Choose the heat meters below, in the order of the electricity meters.",
            "value_required": "Enter a value above 0.",
            "scop_range": "Enter a COP between 1 and 10.",
            "investment_without_comparison": "Without a comparison there is no saving to pay back an extra cost. Leave it empty.",
            "historical_values_required": "Enter all required historical energy totals, average prices, and a start date.",
            "historical_future_date": "The start date cannot be in the future.",
        },
        "aborts": {
            "no_energy_dashboard": "First set up the grid import with an electricity price in the [energy dashboard](/config/energy). Then you can add HA Eco.",
            "energy_interface": "The energy dashboard cannot be read. This version of Home Assistant is not supported yet; please look for an update of HA Eco.",
            "single_instance_allowed": "HA Eco is already set up. Add more on its integration page.",
            "already_configured": "This is already set up. You can change it with Reconfigure.",
            "meters_in_use": "One or more selected meters are assigned to another HA Eco system. Choose different meters.",
            "not_available": "The energy dashboard does not provide the data for this. Solar needs solar production, heat pump and electric car need individual devices.",
            "values_from": "The new values apply from {time}.",
            "recomputing": "It is being computed again. This usually takes less than a minute.",
            "investment_saved": "Saved. The purchase cost applies at once.",
            "household_saved": "Saved. The standing charge applies from {time}.",
            "recomputing_all": "Everything is being computed again. With several years of data this can take a few minutes.",
        },
        "create_entry": 'The past is now being computed; with several years of data this can take a few minutes. Add the dashboard "HA Eco" under [Settings › Dashboards](/config/lovelace/dashboards) › "Add dashboard". Its cards are also under "Add card".',
        "devices": {"total": "Electricity Lens"},
        "entities": {
            "saving": "Saving",
            "payback": "Paid back",
            "saving_per_year": "Saving per year",
            "projected_saving_per_year": "Annual saving estimate",
            "annual_return": "Return per year",
            "balance": "Balance",
            "forecast_rest_today": "Solar left today",
            "forecast_tomorrow": "Solar tomorrow",
            "analytics_energy": "{area}: consumption next 7 days",
            "analytics_production": "{area}: production next 7 days",
            "analytics_grid_import": "{area}: grid import next 7 days",
            "analytics_charged_energy": "{area}: charged energy next 7 days",
            "analytics_heating_energy": "{area}: electricity next 7 days",
            "analytics_cost": "{area}: costs next 7 days",
            "analytics_heat": "{area}: heat next 7 days",
            "analytics_export": "{area}: feed-in next 7 days",
            "analytics_saving": "{area}: saving next 7 days",
            "analytics_import_cost": "{area}: grid costs next 7 days",
            "analytics_cheap_saving": "{area}: tariff saving next 7 days",
            "analytics_distance": "{area}: estimated distance next 7 days",
            "analytics_charge": "Battery charge next 7 days",
            "analytics_discharge": "Battery discharge next 7 days",
            "analytics_battery_saving": "{area}: battery saving next 7 days",
            "analytics_cop": "{area}: COP next 7 days",
            "analytics_cost_per_kwh": "{area}: avg. price next 7 days",
            "analytics_heat_price": "{area}: heat price next 7 days",
            "analytics_kwh_per_100km": "{area}: estimated kWh/100 km next 7 days",
            "analytics_cost_per_100km": "{area}: costs/100 km next 7 days",
            "analytics_solar_share": "{area}: solar share next 7 days",
            "analytics_battery_throughput_ratio": "Battery discharge / charge next 7 days",
        },
        "attributes": {
            "category": "Area",
            "calculating": "Calculating",
            "counting_since": "Data available since",
            "investment": "Investment",
            "balance": "Balance",
            "yearly_from": "Yearly figures from",
            "price": "Price",
            "heating": "Former heating",
            "heat_estimated": "Heat partly estimated",
            "measured_heat_kwh": "Measured heat (kWh)",
            "estimated_heat_kwh": "Estimated heat (kWh)",
            "historical_saving": "Historical saving",
            "historical_since": "Historical period from",
            "historical_method": "Historical calculation method",
            "historical_estimated": "Historical heat estimated",
            "historical_until": "Historical data through",
            "basis_days": "Days in estimate",
        },
        "figure_attributes": {
            "payback": {"investment": "Investment", "years_left": "Years left"},
            "annual_return": {
                "surplus": "Beyond the investment",
                "surplus_percent": "Beyond the investment (percent)",
            },
            "balance": {
                "saved": "Saved",
                "invested": "Invested",
                "per_year": "Saving per year",
            },
        },
        "exceptions": {
            "energy_interface": "Cannot read the energy dashboard: {error}",
            "not_loaded": "HA Eco is not loaded",
            "invalid_report_selection": "The area or figure is unavailable",
            "invalid_report_period": "The report period is not supported",
        },
        "services": {
            "report": {
                "name": "Create energy report",
                "description": "Return a completed local-period report and comparison.",
            },
        },
        "report_period": {
            "day": "Day",
            "week": "Week",
            "month": "Month",
            "year": "Year",
        },
        "issues": {
            "energy_interface": (
                "HA Eco cannot read the energy dashboard",
                "This version of Home Assistant stores the energy dashboard or its statistics in a way HA Eco does not understand. The savings are unavailable until HA Eco is updated.",
            ),
            "no_grid_price": (
                "HA Eco is missing the electricity price",
                "The energy dashboard has no grid import with an electricity price anymore. The savings keep their last values until it is set up again in the [energy dashboard](/config/energy).",
            ),
            "missing_meter": (
                "{category}: meter missing in the energy dashboard",
                "The energy dashboard no longer has: {meters}. {category} keeps its last figures until this is fixed. Add the meter back in the [energy dashboard](/config/energy), or choose other meters with Reconfigure on the integration page of HA Eco.",
            ),
            "missing_price_entity": (
                "{category}: price sensor missing",
                "The price sensor {entity} no longer exists. Until it is replaced, its last value counts. Choose another one, or none, under Reconfigure › Values from now on on the integration page of HA Eco.",
            ),
            "invalid_price_entity": (
                "{category}: price sensor has an incompatible unit",
                "The unit {unit} of {entity} cannot be read as {expected}. Use that unit, cents per fuel unit, or a unitless numeric helper. Until corrected, the last valid price or the entered average counts.",
            ),
        },
    },
    "de": {
        "categories": {
            "pv": "PV-Anlage",
            "heat_pump": "Wärmepumpe",
            "wallbox": "E-Auto",
        },
        "add": {
            "pv": "PV-Anlage hinzufügen",
            "heat_pump": "Wärmepumpe hinzufügen",
            "wallbox": "E-Auto hinzufügen",
        },
        "overview": {
            "title": "HA Eco",
            "description": "Berechnet Verbrauch, Strommix und Kosten deines Haushalts und jedes Geräts. Wenn du möchtest, auch was PV-Anlage, Wärmepumpe und E-Auto gespart haben und wann sie sich bezahlt machen.\n\nAus deinem Energie-Dashboard:\n{grid} Netzbezug mit Strompreis\n{export} Einspeisung\n{compensation} Einspeisevergütung\n✓ PV-Erzeugung: {solar} Quellen\n{battery} Batterie\n✓ Einzelne Geräte: {devices}",
            "no_devices": "Für Wärmepumpe und E-Auto fehlen einzelne Geräte im [Energie-Dashboard](/config/energy).",
            "no_solar": "Für die PV-Anlage fehlt die PV-Erzeugung im [Energie-Dashboard](/config/energy).",
            "household_only": "Ohne PV-Erzeugung und einzelne Geräte im [Energie-Dashboard](/config/energy) wird nur der Haushalt berechnet.",
            "categories": "Welche Ersparnisse sollen ausgewertet werden? (optional)",
        },
        "household": {
            "title": "Haushalt",
            "description": "Optional. Der Grundpreis kommt zu den Netzkosten dazu. Günstige und teure Stunden ergeben sich von selbst aus deinem Netzpreis.",
        },
        "options": {
            "title": "Was möchtest du ändern?",
            "household": "Grundpreis",
            "household_description": "Ein neuer Grundpreis gilt ab der nächsten vollen Stunde.",
            "recompute": "Rechnet alles mit den aktuellen Messdaten neu: den Haushalt und alle Ersparnisse. Zum Beispiel nachdem du einen falschen Messwert in den Statistiken korrigiert hast. Deine Werte bleiben, wie sie sind.",
        },
        "statistics": {
            "household": "Haushalt",
            "other": "Sonstiges",
            "area_grid": "Netz",
            "area_solar": "PV",
            "energy": "Verbrauch",
            "solar": "PV-Strom",
            "cost": "Kosten",
            "solar_cost": "Kosten PV-Strom",
            "cheap": "günstiger Netzstrom",
            "cheap_cost": "Kosten günstiger Netzstrom",
            "expensive": "teurer Netzstrom",
            "expensive_cost": "Kosten teurer Netzstrom",
            "grid_cost": "Netzkosten",
            "grid_import_cost": "Kosten Netzbezug",
            "grid_feed_in": "Einspeisevergütung",
            "grid_standing_charge": "Grundpreis",
            "grid_cheap_saving": "Tarifersparnis",
            "grid_hours": "Gezählte Stunden",
            "grid_cheap_hours": "Günstige Stunden",
            "grid_expensive_hours": "Teure Stunden",
            "heat": "Wärme",
            "distance": "Strecke",
            "alternative_cost": "Vergleichskosten",
            "solar_saving": "Ersparnis durch PV-Strom",
            "battery_saving": "Batterie-Ersparnis",
            "saving": "Ersparnis",
        },
        "pv": {
            "description": "Datenbasis ab {since}: HA Eco berechnet die PV-Ersparnis erst ab diesem Datum. Frühere Erträge sind nicht enthalten. Das ist nicht das Inbetriebnahmedatum der Anlage. Erzeugung, Einspeisung, Batterie und Strompreise kommen aus dem Energie-Dashboard.",
            "no_export": "**Im Energie-Dashboard ist keine Einspeisung erfasst.** Dann zählt der ganze PV-Strom als selbst verbraucht.",
        },
        "heat_pump": "Vergleicht die Wärmepumpe mit deiner früheren Heizung, falls es eine gab.",
        "wallbox": "Vergleicht das E-Auto mit einem Verbrenner, wenn du möchtest. Gemessen wird, was an der Wallbox geladen wird.",
        "values": {
            "title": "Durchschnitt seit {since}",
            "gas": "Für die Zeit seit dem {since} kennt Home Assistant deine Gaspreise nicht. Trage Durchschnittswerte ein. Sie gelten auch ab jetzt, bis du sie änderst. Die Ersparnis wird erst ab diesem Datum berechnet; frühere Ersparnisse sind nicht enthalten. Das ist der Beginn der Zählerdaten, nicht das Inbetriebnahme- oder Kaufdatum.",
            "oil": "Für die Zeit seit dem {since} kennt Home Assistant deine Heizölpreise nicht. Trage Durchschnittswerte ein. Sie gelten auch ab jetzt, bis du sie änderst. Die Ersparnis wird erst ab diesem Datum berechnet; frühere Ersparnisse sind nicht enthalten. Das ist der Beginn der Zählerdaten, nicht das Inbetriebnahme- oder Kaufdatum.",
            "lpg": "Für die Zeit seit dem {since} kennt Home Assistant deine Flüssiggaspreise nicht. Trage Durchschnittswerte ein. Sie gelten auch ab jetzt, bis du sie änderst. Die Ersparnis wird erst ab diesem Datum berechnet; frühere Ersparnisse sind nicht enthalten. Das ist der Beginn der Zählerdaten, nicht das Inbetriebnahme- oder Kaufdatum.",
            "pellets": "Für die Zeit seit dem {since} kennt Home Assistant deine Pelletpreise nicht. Trage Durchschnittswerte ein. Sie gelten auch ab jetzt, bis du sie änderst. Die Ersparnis wird erst ab diesem Datum berechnet; frühere Ersparnisse sind nicht enthalten. Das ist der Beginn der Zählerdaten, nicht das Inbetriebnahme- oder Kaufdatum.",
            "district_heating": "Für die Zeit seit dem {since} kennt Home Assistant deine Fernwärmepreise nicht. Trage Durchschnittswerte ein. Sie gelten auch ab jetzt, bis du sie änderst. Die Ersparnis wird erst ab diesem Datum berechnet; frühere Ersparnisse sind nicht enthalten. Das ist der Beginn der Zählerdaten, nicht das Inbetriebnahme- oder Kaufdatum.",
            "electric": "Für die Zeit seit dem {since} kennt Home Assistant deine Heizstrompreise nicht. Trage Durchschnittswerte ein. Sie gelten auch ab jetzt, bis du sie änderst. Die Ersparnis wird erst ab diesem Datum berechnet; frühere Ersparnisse sind nicht enthalten. Das ist der Beginn der Zählerdaten, nicht das Inbetriebnahme- oder Kaufdatum.",
            "none": "Ohne frühere Heizung gibt es keinen Vergleich und damit keine Ersparnis. HA Eco zeigt Wärme, COP und Wärmepreis der Wärmepumpe. Die Werte gelten seit dem {since} und ab jetzt, bis du sie änderst.",
            "wallbox": "Für die Zeit seit dem {since} kennt Home Assistant weder Spritpreise noch Verbräuche. Trage Durchschnittswerte ein. Sie gelten auch ab jetzt, bis du sie änderst. Die Ersparnis wird erst ab diesem Datum berechnet; frühere Ersparnisse sind nicht enthalten. Das ist der Beginn der Zählerdaten, nicht das Inbetriebnahme- oder Kaufdatum.",
            "wallbox_none": "Ohne Vergleich gibt es keine Ersparnis. HA Eco zeigt Ladekosten, Strommix und Durchschnittspreis. Ein eigener Tarif gilt seit dem {since} und ab jetzt, bis du ihn änderst.",
        },
        "now": {
            "title": "Werte ab jetzt",
            "description": "Neue Werte gelten ab der nächsten vollen Stunde. Bisher Berechnetes bleibt.",
        },
        "before": {
            "title": "Vor der Einrichtung",
            "description": "Durchschnittswerte für den {since} bis {until}. Änderst du sie, wird dieser Zeitraum neu berechnet.",
        },
        "meters": {
            "title": "Zähler und Mehrkosten",
            "description": "Andere Zähler oder eine andere frühere Heizung berechnen alles neu. Mehrkosten gelten sofort.",
        },
        "investment": {"title": "Anschaffungskosten"},
        "recompute": {
            "title": "Neu berechnen",
            "pv": "Rechnet die PV-Anlage mit den aktuellen Messdaten neu, zum Beispiel nachdem du einen falschen Messwert in den Statistiken korrigiert hast. Deine Werte bleiben, wie sie sind.",
            "heat_pump": "Rechnet die Wärmepumpe mit den aktuellen Messdaten neu, zum Beispiel nachdem du einen falschen Messwert in den Statistiken korrigiert hast. Deine Werte bleiben, wie sie sind.",
            "wallbox": "Rechnet das E-Auto mit den aktuellen Messdaten neu, zum Beispiel nachdem du einen falschen Messwert in den Statistiken korrigiert hast. Deine Werte bleiben, wie sie sind.",
        },
        "menu": {
            "title": "Was möchtest du ändern?",
            "now": "Werte ab jetzt",
            "before": "Durchschnittswerte vor der Einrichtung",
            "meters": "Zähler und Mehrkosten",
            "investment": "Anschaffungskosten",
            "recompute": "Neu berechnen",
            "historical": "Historische Ersparnis",
        },
        "historical": {
            "title": "Historische Energiedaten",
            "description": "Trage Gesamtwerte vom Startdatum bis zum Speichern ein (heute). Diese Werte ersetzen alle Home-Assistant-Aufzeichnungen in diesem Zeitraum; ab der nächsten vollen Stunde rechnet HA Eco wieder mit den Zählern. Es werden keine Teilzeiträume oder künstlichen Stunden-/Monatsverläufe berechnet.",
        },
        "fields": {
            "investment": ("Anschaffungskosten (optional)", "Für die Amortisation"),
            "historical_enabled": (
                "Historische Energiedaten berücksichtigen",
                "Kann jederzeit deaktiviert werden; die Eingaben bleiben gespeichert.",
            ),
            "historical_saving": (
                "Bisherige Gesamtersparnis",
                "Gesamtbetrag in der Währung deiner HA-Installation. Nicht die Investitionskosten.",
            ),
            "historical_since": (
                "Beginn des Zeitraums",
                "Datum, ab dem dieser Gesamtbetrag gilt.",
            ),
            "since": (
                "Beginn des Gesamtzeitraums",
                "Beginn des Zeitraums, für den du die untenstehenden Gesamtwerte bis zum Speichern ermittelt hast. Das Datum darf vor oder nach dem Beginn der HA-Aufzeichnung liegen.",
            ),
            "solar_kwh": (
                "PV-Erzeugung",
                "Gesamte PV-Erzeugung in kWh vom Startdatum bis zum Speichern.",
            ),
            "export_kwh": (
                "Netzeinspeisung",
                "Gesamte Netzeinspeisung in kWh im selben Zeitraum.",
            ),
            "battery_charge_kwh": (
                "Batterie geladen",
                "Gesamte in die Batterie geladene Energie im selben Zeitraum.",
            ),
            "battery_discharge_kwh": (
                "Batterie entladen",
                "Gesamte aus der Batterie entnommene Energie im selben Zeitraum.",
            ),
            "electricity_kwh": (
                "Stromverbrauch",
                "Gesamter Stromverbrauch der Wärmepumpe bzw. gesamte geladene Energie des E-Autos in kWh.",
            ),
            "heat_kwh": (
                "Erzeugte Wärme",
                "Gemessene Wärmemenge im selben Zeitraum. Hat Vorrang vor dem COP.",
            ),
            "electricity_price": (
                "Durchschnittlicher Strompreis",
                "Durchschnittlicher Preis je kWh für den gesamten Zeitraum vom Startdatum bis zum Speichern. Bei dynamischen Tarifen möglichst den verbrauchsgewichteten Durchschnitt verwenden.",
            ),
            "feed_in_price": (
                "Durchschnittliche Einspeisevergütung",
                "Durchschnittliche Vergütung pro eingespeister kWh im selben Zeitraum.",
            ),
            "battery_investment": (
                "Anschaffungskosten der Batterie (optional)",
                "Die eigene Amortisation beginnt mit dem ersten erfassten Laden oder Entladen; frühere Ersparnisse sind nicht enthalten. Trage die Batteriekosten nur hier ein; die PV-Anschaffungskosten oben müssen sie ausschließen. Die PV-Amortisation berücksichtigt beide Beträge.",
            ),
            "standing_charge": (
                "Grundpreis pro Monat (optional)",
                "Laut Stromrechnung; wird tagesgenau berechnet, wie beim Versorger",
            ),
            "meters": (
                "Stromverbrauch",
                "Gesamtzähler, oder Heizung und Warmwasser einzeln",
            ),
            "heat_device": (
                "Gerät des Wärmemengenzählers (optional)",
                "Übernimmt dessen Wärmemengenzähler; bei mehreren wähle sie unten",
            ),
            "heat_meters": (
                "Erzeugte Wärme (optional)",
                "Wähle Wärmemengenzähler in derselben Reihenfolge wie die zugehörigen Stromzähler; bis alle Daten liefern, wird der COP benötigt",
            ),
            "heating": (
                "Frühere Heizung",
                "Keine, etwa im Neubau: keine Ersparnis, aber Wärme, COP und Wärmepreis",
            ),
            "gas_price": ("Gaspreis", "Arbeitspreis laut Gasrechnung"),
            "oil_price": ("Heizölpreis", "Durchschnittlicher Literpreis"),
            "lpg_price": ("Flüssiggaspreis", "Durchschnittlicher Literpreis"),
            "pellets_price": ("Pelletpreis", "Durchschnittlicher Preis pro Kilogramm"),
            "district_heating_price": (
                "Fernwärmepreis",
                "Arbeitspreis pro kWh laut Wärmeabrechnung",
            ),
            "electric_price": (
                "Heizstrompreis",
                "Arbeitspreis pro kWh des früheren Heizstromtarifs",
            ),
            "fuel_price": ("Spritpreis", None),
            "scop": ("COP", "Schätzt die Wärme aus dem Stromverbrauch"),
            "scop_entity": (
                "COP-Sensor (optional)",
                "Liefert den aktuellen COP; ersetzt den manuellen Wert ab jetzt",
            ),
            "tariff": (
                "Eigener Stromtarif (optional)",
                "Nur bei eigenem Wärmepumpentarif, sonst gilt der Preis aus dem Energie-Dashboard",
            ),
            "gas_price_entity": (
                "Gaspreis-Sensor (optional)",
                "Ersetzt den Durchschnitt ab jetzt",
            ),
            "oil_price_entity": (
                "Heizölpreis-Sensor (optional)",
                "Ersetzt den Durchschnitt ab jetzt",
            ),
            "lpg_price_entity": (
                "Flüssiggaspreis-Sensor (optional)",
                "Ersetzt den Durchschnitt ab jetzt",
            ),
            "pellets_price_entity": (
                "Pelletpreis-Sensor (optional)",
                "Ersetzt den Durchschnitt ab jetzt",
            ),
            "district_heating_price_entity": (
                "Fernwärmepreis-Sensor (optional)",
                "Ersetzt den Durchschnitt ab jetzt",
            ),
            "electric_price_entity": (
                "Heizstrompreis-Sensor (optional)",
                "Ersetzt den Durchschnitt ab jetzt",
            ),
            "fuel_price_entity": (
                "Spritpreis-Sensor (optional)",
                "Ersetzt den Durchschnitt ab jetzt",
            ),
            "ev_consumption": (
                "Verbrauch E-Auto",
                "Ab Wallbox mit Ladeverlusten, meist 10–15 % über der Anzeige im Auto. Bei mehreren Autos der Durchschnitt.",
            ),
            "combustion_consumption": (
                "Verbrauch Verbrenner",
                "Was ein vergleichbarer Verbrenner gebraucht hätte",
            ),
            "ev_consumption_entity": (
                "E-Auto-Verbrauchssensor (optional)",
                "Liefert den aktuellen Verbrauch in kWh/100 km ab dem Umstellungszeitpunkt",
            ),
            "combustion_consumption_entity": (
                "Verbrenner-Verbrauchssensor (optional)",
                "Liefert den aktuellen Vergleichsverbrauch in l/100 km ab dem Umstellungszeitpunkt",
            ),
        },
        "overrides": {
            "heat_pump_investment": (
                "Mehrkosten (optional)",
                "Mehrkosten der Anschaffung gegenüber der früheren Heizung. Für die Amortisation.",
            ),
            "wallbox_investment": (
                "Mehrkosten (optional)",
                "Mehrkosten der Anschaffung gegenüber einem Verbrenner. Für die Amortisation.",
            ),
            "wallbox_meters": ("Ladezähler", "Wallbox oder Ladepunkte"),
            "comparison": (
                "Verglichen mit",
                "Nichts, etwa bei einem Zweitwagen: keine Ersparnis, aber Ladekosten und Strommix",
            ),
            "wallbox_tariff": (
                "Eigener Stromtarif (optional)",
                "Nur bei eigenem Autostromtarif, sonst gilt der Preis aus dem Energie-Dashboard",
            ),
            "scop_until": (
                "COP",
                "Schätzt die Wärme bis {heat_until}, dafür fehlen Messwerte",
            ),
            "scop_before": (
                "COP",
                "Schätzt die Wärme, wo keine gemessen wurde",
            ),
            "now_gas_price_entity": (
                "Gaspreis-Sensor (optional)",
                "Ersetzt den Gaspreis",
            ),
            "now_oil_price_entity": (
                "Heizölpreis-Sensor (optional)",
                "Ersetzt den Heizölpreis",
            ),
            "now_lpg_price_entity": (
                "Flüssiggaspreis-Sensor (optional)",
                "Ersetzt den Flüssiggaspreis",
            ),
            "now_pellets_price_entity": (
                "Pelletpreis-Sensor (optional)",
                "Ersetzt den Pelletpreis",
            ),
            "now_district_heating_price_entity": (
                "Fernwärmepreis-Sensor (optional)",
                "Ersetzt den Fernwärmepreis",
            ),
            "now_electric_price_entity": (
                "Heizstrompreis-Sensor (optional)",
                "Ersetzt den Heizstrompreis",
            ),
            "now_fuel_price_entity": (
                "Spritpreis-Sensor (optional)",
                "Ersetzt den Spritpreis",
            ),
            "historical_heat_pump_electricity_kwh": (
                "Historische Strommenge",
                "Gesamter Stromverbrauch der Wärmepumpe vom Startdatum bis zum Speichern.",
            ),
            "historical_wallbox_electricity_kwh": (
                "Historische Strommenge",
                "Gesamte an der Wallbox geladene Energie vom Startdatum bis zum Speichern.",
            ),
            "historical_scop": (
                "Saisonaler COP",
                "Schätzt die Wärme aus dem Stromverbrauch, wenn keine gemessene Wärmemenge eingetragen ist.",
            ),
            "historical_fuel_price": (
                "Durchschnittlicher Spritpreis",
                "Verbrauchsgewichteter durchschnittlicher Preis der früheren Heizung bzw. des Kraftstoffs im selben Zeitraum.",
            ),
            "historical_ev_consumption": (
                "Verbrauch E-Auto",
                "Durchschnittliche kWh pro 100 km an der Wallbox einschließlich Ladeverlusten.",
            ),
            "historical_combustion_consumption": (
                "Verbrauch Verbrenner",
                "Durchschnittlicher Kraftstoffverbrauch eines vergleichbaren Verbrenners in Litern pro 100 km.",
            ),
        },
        "heating": {
            "gas": "Gas",
            "oil": "Öl",
            "lpg": "Flüssiggas",
            "pellets": "Pellets",
            "district_heating": "Fernwärme",
            "electric": "Stromheizung",
            "none": "Keine (Neubau)",
        },
        "comparison": {"combustion": "Verbrenner", "none": "Nichts"},
        "errors": {
            "meters_required": "Wähle mindestens einen Zähler.",
            "heating_required": "Wähle die frühere Heizung.",
            "heat_device_none": "Dieses Gerät hat keinen Energiezähler. Wähle die Wärmemengenzähler unten.",
            "heat_device_ambiguous": "Dieses Gerät hat mehrere Energiezähler. Wähle die Wärmemengenzähler unten, in der Reihenfolge der Stromzähler.",
            "value_required": "Gib einen Wert über 0 an.",
            "scop_range": "Gib einen COP zwischen 1 und 10 an.",
            "investment_without_comparison": "Ohne Vergleich gibt es keine Ersparnis, die Mehrkosten zurückzahlt. Lass das Feld leer.",
            "historical_values_required": "Trage alle erforderlichen historischen Energiemengen, Durchschnittspreise und ein Startdatum ein.",
            "historical_future_date": "Das Startdatum darf nicht in der Zukunft liegen.",
        },
        "aborts": {
            "no_energy_dashboard": "Richte zuerst im [Energie-Dashboard](/config/energy) den Netzbezug mit Strompreis ein. Danach kannst du HA Eco hinzufügen.",
            "energy_interface": "Das Energie-Dashboard lässt sich nicht lesen. Diese Version von Home Assistant wird noch nicht unterstützt; bitte sieh nach, ob es ein Update von HA Eco gibt.",
            "single_instance_allowed": "HA Eco ist schon eingerichtet. Weitere Auswertungen fügst du auf der Integrationsseite hinzu.",
            "already_configured": "Das ist schon eingerichtet. Ändern kannst du es über »Neu konfigurieren«.",
            "meters_in_use": "Mindestens ein ausgewählter Zähler ist bereits einem anderen HA-Eco-System zugeordnet. Wähle andere Zähler.",
            "not_available": "Das Energie-Dashboard liefert die Daten dafür nicht. Die PV-Anlage braucht die PV-Erzeugung, Wärmepumpe und E-Auto brauchen einzelne Geräte.",
            "values_from": "Die neuen Werte gelten ab {time} Uhr.",
            "recomputing": "Wird neu berechnet. Das dauert meist unter einer Minute.",
            "investment_saved": "Gespeichert. Die Anschaffungskosten gelten sofort.",
            "household_saved": "Gespeichert. Der Grundpreis gilt ab {time} Uhr.",
            "recomputing_all": "Alles wird neu berechnet. Bei mehreren Jahren an Daten kann das ein paar Minuten dauern.",
        },
        "create_entry": "Die Vergangenheit wird jetzt nachgerechnet, bei mehreren Jahren an Daten kann das ein paar Minuten dauern. Das Dashboard »HA Eco« fügst du unter [Einstellungen › Dashboards](/config/lovelace/dashboards) › »Dashboard hinzufügen« hinzu. Seine Karten findest du auch unter »Karte hinzufügen«.",
        "devices": {"total": "Electricity Lens"},
        "entities": {
            "saving": "Ersparnis",
            "payback": "Amortisiert",
            "saving_per_year": "Ersparnis pro Jahr",
            "projected_saving_per_year": "Hochgerechnete Jahresersparnis",
            "annual_return": "Rendite pro Jahr",
            "balance": "Bilanz",
            "forecast_rest_today": "PV heute noch",
            "forecast_tomorrow": "PV morgen",
            "analytics_energy": "{area}: Verbrauch nächste 7 Tage",
            "analytics_production": "{area}: Erzeugung nächste 7 Tage",
            "analytics_grid_import": "{area}: Netzbezug nächste 7 Tage",
            "analytics_charged_energy": "{area}: Geladene Energie nächste 7 Tage",
            "analytics_heating_energy": "{area}: Stromverbrauch nächste 7 Tage",
            "analytics_cost": "{area}: Kosten nächste 7 Tage",
            "analytics_heat": "{area}: Wärme nächste 7 Tage",
            "analytics_export": "{area}: Einspeisung nächste 7 Tage",
            "analytics_saving": "{area}: Ersparnis nächste 7 Tage",
            "analytics_import_cost": "{area}: Netzkosten nächste 7 Tage",
            "analytics_cheap_saving": "{area}: Tarifersparnis nächste 7 Tage",
            "analytics_distance": "{area}: Geschätzte Strecke nächste 7 Tage",
            "analytics_charge": "Batterieladung nächste 7 Tage",
            "analytics_discharge": "Batterieentladung nächste 7 Tage",
            "analytics_battery_saving": "{area}: Batterieersparnis nächste 7 Tage",
            "analytics_cop": "{area}: COP nächste 7 Tage",
            "analytics_cost_per_kwh": "{area}: Ø Strompreis nächste 7 Tage",
            "analytics_heat_price": "{area}: Wärmepreis nächste 7 Tage",
            "analytics_kwh_per_100km": "{area}: Geschätzte kWh/100 km nächste 7 Tage",
            "analytics_cost_per_100km": "{area}: Kosten/100 km nächste 7 Tage",
            "analytics_solar_share": "{area}: PV-Anteil nächste 7 Tage",
            "analytics_battery_throughput_ratio": "Batterie Entladung / Ladung nächste 7 Tage",
        },
        "attributes": {
            "category": "Bereich",
            "calculating": "Wird berechnet",
            "counting_since": "Datenbasis ab",
            "investment": "Investition",
            "balance": "Bilanz",
            "yearly_from": "Jahreswerte ab",
            "price": "Preis",
            "heating": "Frühere Heizung",
            "heat_estimated": "Wärme teilweise geschätzt",
            "measured_heat_kwh": "Gemessene Wärme (kWh)",
            "estimated_heat_kwh": "Geschätzte Wärme (kWh)",
            "historical_saving": "Historische Ersparnis",
            "historical_since": "Historischer Zeitraum ab",
            "historical_method": "Methode der historischen Berechnung",
            "historical_estimated": "Historische Wärme geschätzt",
            "historical_until": "Historische Daten bis",
            "basis_days": "Tage in der Berechnungsgrundlage",
        },
        "figure_attributes": {
            "payback": {"investment": "Investition", "years_left": "Restliche Jahre"},
            "annual_return": {
                "surplus": "Über die Investition hinaus",
                "surplus_percent": "Über die Investition hinaus (Prozent)",
            },
            "balance": {
                "saved": "Gespart",
                "invested": "Investiert",
                "per_year": "Ersparnis pro Jahr",
            },
        },
        "exceptions": {
            "energy_interface": "Das Energie-Dashboard kann nicht gelesen werden: {error}",
            "not_loaded": "HA Eco ist nicht geladen",
            "invalid_report_selection": "Der Bereich oder die Kennzahl ist nicht verfügbar",
            "invalid_report_period": "Der Berichtszeitraum wird nicht unterstützt",
        },
        "services": {
            "report": {
                "name": "Energiebericht erstellen",
                "description": "Gibt einen abgeschlossenen lokalen Zeitraum mit Vergleich zurück.",
            },
        },
        "report_period": {
            "day": "Tag",
            "week": "Woche",
            "month": "Monat",
            "year": "Jahr",
        },
        "issues": {
            "energy_interface": (
                "HA Eco kann das Energie-Dashboard nicht lesen",
                "Diese Home-Assistant-Version speichert das Energie-Dashboard oder seine Statistiken so, wie HA Eco es nicht versteht. Die Ersparnisse sind nicht verfügbar, bis HA Eco aktualisiert ist.",
            ),
            "no_grid_price": (
                "HA Eco fehlt der Strompreis",
                "Im Energie-Dashboard gibt es keinen Netzbezug mit Strompreis mehr. Die Ersparnisse behalten ihre letzten Werte, bis er im [Energie-Dashboard](/config/energy) wieder eingerichtet ist.",
            ),
            "missing_meter": (
                "{category}: Zähler fehlt im Energie-Dashboard",
                "Im Energie-Dashboard fehlt: {meters}. {category} behält die letzten Werte, bis das behoben ist. Trag den Zähler im [Energie-Dashboard](/config/energy) wieder ein, oder wähle mit »Neu konfigurieren« auf der Integrationsseite von HA Eco andere Zähler.",
            ),
            "missing_price_entity": (
                "{category}: Preis-Sensor fehlt",
                "Den Preis-Sensor {entity} gibt es nicht mehr. Bis er ersetzt ist, gilt sein letzter Wert. Wähle auf der Integrationsseite von HA Eco unter »Neu konfigurieren › Werte ab jetzt« einen anderen oder keinen.",
            ),
            "invalid_price_entity": (
                "{category}: Preis-Sensor hat eine unpassende Einheit",
                "Die Einheit {unit} von {entity} passt nicht zu {expected}. Verwende diese Einheit, Cent je Brennstoffeinheit oder einen numerischen Helfer ohne Einheit. Bis zur Korrektur gilt der letzte gültige Preis oder der eingetragene Durchschnitt.",
            ),
        },
    },
}


def fields(
    t: dict[str, Any], keys: list[str], overrides: dict[str, str] | None = None
) -> dict[str, Any]:
    """Return the labels and hints of these fields.

    overrides maps a field to another entry of "overrides" whose texts it uses.
    """
    overrides = overrides or {}
    data: dict[str, str] = {}
    hints: dict[str, str] = {}
    for key in keys:
        name, hint = (
            t["overrides"][overrides[key]] if key in overrides else t["fields"][key]
        )
        data[key] = name
        if hint:
            hints[key] = hint
    result: dict[str, Any] = {"data": data}
    if hints:
        result["data_description"] = hints
    return result


def form(title: str, description: str | None, block: dict[str, Any]) -> dict[str, Any]:
    """Return one step."""
    step: dict[str, Any] = {"title": title}
    if description:
        step["description"] = description
    return {**step, **block}


def overview_steps(t: dict[str, Any]) -> dict[str, Any]:
    """Return the overview and its variants that name what is missing."""
    o = t["overview"]
    block = {"data": {"categories": o["categories"]}}
    return {
        "user": form(o["title"], o["description"], block),
        "user_no_devices": form(
            o["title"], f"{o['description']}\n\n{o['no_devices']}", block
        ),
        "user_no_solar": form(
            o["title"], f"{o['description']}\n\n{o['no_solar']}", block
        ),
        "user_household_only": form(
            o["title"], f"{o['description']}\n\n{o['household_only']}", {}
        ),
    }


def household_step(t: dict[str, Any], title: str, description: str) -> dict[str, Any]:
    """Return the household's form."""
    return form(
        title,
        description,
        fields(t, ["standing_charge"]),
    )


def pv_steps(t: dict[str, Any]) -> dict[str, Any]:
    """Return the PV step and its variant without feed-in."""
    title = t["categories"]["pv"]
    block = fields(t, ["investment", "battery_investment"])
    return {
        "pv": form(title, t["pv"]["description"], block),
        "pv_no_export": form(
            title, f"{t['pv']['no_export']}\n\n{t['pv']['description']}", block
        ),
    }


def meters_block(t: dict[str, Any], category: str) -> dict[str, Any]:
    """Return the fields of the first step of heat pump or electric car."""
    if category == "heat_pump":
        return fields(
            t,
            ["meters", "heat_device", "heat_meters", "heating", "investment"],
            {"investment": "heat_pump_investment"},
        )
    return fields(
        t,
        ["meters", "comparison", "investment"],
        {
            "meters": "wallbox_meters",
            "comparison": "comparison",
            "investment": "wallbox_investment",
        },
    )


def heat_pump_values_steps(t: dict[str, Any], prefix: str) -> dict[str, Any]:
    """Return the values forms of the heat pump for each former heating.

    prefix is heat_pump_values (setup), now, or before. The setup has variants
    with and without the seasonal COP, and with the date until which it
    estimates the heat. Without a former heating there is no price to ask for.
    """
    steps: dict[str, Any] = {}
    for heating in t["heating"]:
        compared = heating != "none"
        price, entity = f"{heating}_price", f"{heating}_price_entity"
        priced = [price] if compared else []
        sensor = [entity] if compared else []
        if prefix == "heat_pump_values":
            variants = {
                "": [*priced, "tariff", *sensor],
                "_scop": [*priced, "scop", "scop_entity", "tariff", *sensor],
                "_scop_until": [
                    *priced,
                    "scop",
                    "scop_entity",
                    "tariff",
                    *sensor,
                ],
            }
            title, description = t["values"]["title"], t["values"][heating]
        else:
            keys = [*priced, "scop", "tariff"]
            if prefix == "now":
                keys.insert(-1, "scop_entity")
            variants = {"": [*keys, *sensor] if prefix == "now" else keys}
            title, description = t[prefix]["title"], t[prefix]["description"]
        for suffix, keys in variants.items():
            overrides: dict[str, str] = {}
            if suffix == "_scop_until":
                overrides["scop"] = "scop_until"
            if prefix == "before":
                overrides["scop"] = "scop_before"
            if prefix == "now":
                overrides[entity] = f"now_{entity}"
            steps[f"{prefix}_{heating}{suffix}"] = form(
                title, description, fields(t, keys, overrides)
            )
    return steps


def wallbox_values_block(
    t: dict[str, Any], *, entity: bool, now: bool
) -> dict[str, Any]:
    """Return the fields of the car's values forms."""
    keys = ["ev_consumption", "combustion_consumption", "fuel_price", "tariff"]
    if entity:
        keys.extend(
            [
                "fuel_price_entity",
                "ev_consumption_entity",
                "combustion_consumption_entity",
            ]
        )
    overrides = {"tariff": "wallbox_tariff"}
    if now:
        overrides["fuel_price_entity"] = "now_fuel_price_entity"
    return fields(t, keys, overrides)


def wallbox_values_steps(t: dict[str, Any]) -> dict[str, Any]:
    """Return the car's values forms of the setup, with and without a comparison."""
    return {
        "wallbox_values": form(
            t["values"]["title"],
            t["values"]["wallbox"],
            wallbox_values_block(t, entity=True, now=False),
        ),
        "wallbox_values_none": form(
            t["values"]["title"],
            t["values"]["wallbox_none"],
            fields(t, ["tariff"], {"tariff": "wallbox_tariff"}),
        ),
    }


def config_steps(t: dict[str, Any]) -> dict[str, Any]:
    """Return the steps of the first setup."""
    return {
        **overview_steps(t),
        "household": household_step(
            t, t["household"]["title"], t["household"]["description"]
        ),
        **pv_steps(t),
        "heat_pump": form(
            t["categories"]["heat_pump"], t["heat_pump"], meters_block(t, "heat_pump")
        ),
        **heat_pump_values_steps(t, "heat_pump_values"),
        "wallbox": form(
            t["categories"]["wallbox"], t["wallbox"], meters_block(t, "wallbox")
        ),
        **wallbox_values_steps(t),
    }


def menu(t: dict[str, Any], options: list[str]) -> dict[str, Any]:
    """Return the reconfigure menu."""
    return {
        "title": t["menu"]["title"],
        "menu_options": {option: t["menu"][option] for option in options},
    }


def historical_fields(category: str) -> list[str]:
    """Return the category-specific historical energy fields."""
    common = ["historical_enabled", "since"]
    if category == "pv":
        return [
            *common,
            "solar_kwh",
            "export_kwh",
            "electricity_price",
            "feed_in_price",
            "battery_charge_kwh",
            "battery_discharge_kwh",
        ]
    if category == "heat_pump":
        return [
            *common,
            "electricity_kwh",
            "heat_kwh",
            "scop",
            "electricity_price",
            "fuel_price",
        ]
    return [
        *common,
        "electricity_kwh",
        "ev_consumption",
        "combustion_consumption",
        "electricity_price",
        "fuel_price",
    ]


def subentry_steps(t: dict[str, Any], category: str) -> dict[str, Any]:
    """Return the steps of adding and changing a category."""
    recompute = form(t["recompute"]["title"], t["recompute"][category], {})
    historical_overrides = {
        "electricity_kwh": (
            "historical_heat_pump_electricity_kwh"
            if category == "heat_pump"
            else "historical_wallbox_electricity_kwh"
        ),
        "scop": "historical_scop",
        "fuel_price": "historical_fuel_price",
        "ev_consumption": "historical_ev_consumption",
        "combustion_consumption": "historical_combustion_consumption",
    }
    if category == "pv":
        return {
            **pv_steps(t),
            "reconfigure": menu(t, ["investment", "recompute", "historical"]),
            "investment": form(
                t["investment"]["title"],
                None,
                fields(t, ["investment", "battery_investment"]),
            ),
            "recompute": recompute,
            "historical": form(
                t["historical"]["title"],
                t["historical"]["description"],
                fields(t, historical_fields(category), historical_overrides),
            ),
        }
    steps = {
        "user": form(t["categories"][category], t[category], meters_block(t, category)),
        "reconfigure": menu(t, ["now", "before", "meters", "recompute", "historical"]),
        "meters": form(
            t["meters"]["title"],
            t["meters"]["description"],
            meters_block(t, category),
        ),
        "recompute": recompute,
    }
    steps["historical"] = form(
        t["historical"]["title"],
        t["historical"]["description"],
        fields(t, historical_fields(category), historical_overrides),
    )
    if category == "heat_pump":
        for prefix in ("heat_pump_values", "now", "before"):
            steps |= heat_pump_values_steps(t, prefix)
    else:
        steps |= wallbox_values_steps(t)
        tariff = fields(t, ["tariff"], {"tariff": "wallbox_tariff"})
        steps["now_none"] = form(t["now"]["title"], t["now"]["description"], tariff)
        steps["before_none"] = form(
            t["before"]["title"], t["before"]["description"], tariff
        )
        steps["now"] = form(
            t["now"]["title"],
            t["now"]["description"],
            wallbox_values_block(t, entity=True, now=True),
        )
        steps["before"] = form(
            t["before"]["title"],
            t["before"]["description"],
            wallbox_values_block(t, entity=False, now=False),
        )
    return steps


def build(t: dict[str, Any]) -> dict[str, Any]:
    """Return a complete translation file."""
    categories = ["pv", "heat_pump", "wallbox"]
    errors = t["errors"]
    aborts = t["aborts"]
    attributes = {key: {"name": name} for key, name in t["attributes"].items()}
    attributes["heating"]["state"] = t["heating"]
    return {
        "config": {
            "step": config_steps(t),
            "error": errors,
            "abort": {
                key: aborts[key]
                for key in (
                    "no_energy_dashboard",
                    "energy_interface",
                    "single_instance_allowed",
                )
            },
            "create_entry": {"default": t["create_entry"]},
        },
        "options": {
            "step": {
                "init": {
                    "title": t["options"]["title"],
                    "menu_options": {
                        "household": t["options"]["household"],
                        "recompute": t["recompute"]["title"],
                    },
                },
                "household": household_step(
                    t, t["options"]["household"], t["options"]["household_description"]
                ),
                "recompute": form(
                    t["recompute"]["title"], t["options"]["recompute"], {}
                ),
            },
            "abort": {
                "household_saved": aborts["household_saved"],
                "recomputing": aborts["recomputing_all"],
            },
        },
        "config_subentries": {
            category: {
                "entry_type": t["categories"][category],
                "initiate_flow": {"user": t["add"][category]},
                "step": subentry_steps(t, category),
                "error": errors,
                "abort": {
                    key: aborts[key]
                    for key in (
                        "energy_interface",
                        "already_configured",
                        "meters_in_use",
                        "not_available",
                        "values_from",
                        "recomputing",
                        "investment_saved",
                    )
                },
            }
            for category in categories
        },
        "device": {
            "total": {"name": t["devices"]["total"]},
            **{
                category: {"name": t["categories"][category]} for category in categories
            },
        },
        "entity": {
            "sensor": {
                "saving": {
                    "name": t["entities"]["saving"],
                    "state_attributes": attributes,
                },
                "projected_saving_per_year": {
                    "name": t["entities"]["projected_saving_per_year"],
                    "state_attributes": {
                        key: attributes[key] for key in ("basis_days", "heat_estimated")
                    },
                },
                **{
                    key: {"name": t["entities"][key]}
                    for key in (
                        "saving_per_year",
                        "projected_saving_per_year",
                        "forecast_rest_today",
                        "forecast_tomorrow",
                        "analytics_energy",
                        "analytics_production",
                        "analytics_grid_import",
                        "analytics_charged_energy",
                        "analytics_heating_energy",
                        "analytics_cost",
                        "analytics_heat",
                        "analytics_export",
                        "analytics_saving",
                        "analytics_import_cost",
                        "analytics_cheap_saving",
                        "analytics_distance",
                        "analytics_charge",
                        "analytics_discharge",
                        "analytics_battery_saving",
                        "analytics_cop",
                        "analytics_cost_per_kwh",
                        "analytics_heat_price",
                        "analytics_kwh_per_100km",
                        "analytics_cost_per_100km",
                        "analytics_solar_share",
                        "analytics_battery_throughput_ratio",
                    )
                },
                **{
                    key: {
                        "name": t["entities"][key],
                        "state_attributes": {
                            attribute: {"name": name}
                            for attribute, name in names.items()
                        },
                    }
                    for key, names in t["figure_attributes"].items()
                },
            }
        },
        "exceptions": {
            key: {"message": message} for key, message in t["exceptions"].items()
        },
        "issues": {
            key: {"title": title, "description": description}
            for key, (title, description) in t["issues"].items()
        },
        "services": t["services"],
        "selector": {
            "categories": {"options": t["categories"]},
            "heating": {"options": t["heating"]},
            "comparison": {"options": t["comparison"]},
            "statistics": {"options": t["statistics"]},
            "report_period": {"options": t["report_period"]},
        },
    }


def main() -> None:
    """Write all translation files."""
    OUT.mkdir(parents=True, exist_ok=True)
    for language, texts in TEXTS.items():
        path = OUT / f"{language}.json"
        path.write_text(
            json.dumps(build(texts), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
