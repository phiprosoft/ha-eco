"""Tests for local report periods and missing-data handling."""

import math
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

import pytest
from homeassistant.components.blueprint.models import (  # pyright: ignore[reportPrivateImportUsage]
    Blueprint,
    BlueprintInputs,
)
from homeassistant.components.blueprint.schemas import BLUEPRINT_SCHEMA
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.template import Template
from homeassistant.util import dt as dt_util
from homeassistant.util.yaml import load_yaml_dict
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.electricity_lens import services as service_module
from custom_components.electricity_lens.const import DOMAIN
from custom_components.electricity_lens.coordinator import computed_hourly_query
from custom_components.electricity_lens.reports import (
    DailyReport,
    aggregate_report,
    compare_daily_anomalies,
    new_sustained_anomalies,
    report_csv,
    report_windows,
)

from .conftest import setup_entry


def _scheduled_report_blueprint() -> Blueprint:
    blueprint_path = (
        Path(__file__).parents[1]
        / "blueprints"
        / "automation"
        / "ha_eco"
        / "scheduled_report.yaml"
    )
    return Blueprint(
        load_yaml_dict(blueprint_path),
        path=str(blueprint_path),
        expected_domain="automation",
        schema=BLUEPRINT_SCHEMA,
    )


async def test_scheduled_report_blueprint_validates_and_substitutes_inputs(
    hass,
) -> None:
    blueprint = _scheduled_report_blueprint()
    assert blueprint.validate() is None
    inputs = BlueprintInputs(
        blueprint,
        {
            "use_blueprint": {
                "input": {
                    "period": "week",
                    "at": "08:00:00",
                    "area": "household",
                    "figure": "cost",
                    "notification_actions": [
                        {
                            "action": "persistent_notification.create",
                            "data": {"message": "{{ ha_eco_report.report_id }}"},
                        }
                    ],
                    "notification_mode": "increase",
                    "increase_threshold_percent": 25,
                    "notification_dedupe_entity": "input_text.last_report",
                    "forecast_cost_sensor": "sensor.cost_forecast",
                    "forecast_dedupe_entity": "input_text.last_forecast_alert",
                }
            }
        },
    )
    inputs.validate()
    automation = inputs.async_substitute()
    assert automation["actions"][0]["action"] == "electricity_lens.report"
    assert automation["actions"][0]["data"]["period"] == "week"
    assert automation["actions"][0]["response_variable"] == "ha_eco_report"
    assert automation["variables"]["report_notification_mode"] == "increase"
    assert "report_notification_actions" not in automation["variables"]
    assert automation["variables"]["report_change_threshold"] == 25
    assert automation["variables"]["report_dedupe_entity"] == "input_text.last_report"
    assert automation["variables"]["report_forecast_sensor"] == "sensor.cost_forecast"
    assert (
        automation["variables"]["report_forecast_dedupe_entity"]
        == "input_text.last_forecast_alert"
    )
    notify_choice = next(
        action["choose"][0] for action in automation["actions"] if "choose" in action
    )
    assert (
        notify_choice["sequence"][1]["sequence"][0]["action"]
        == "persistent_notification.create"
    )
    assert any(
        item.get("then", [{}])[0].get("action") == "input_text.set_value"
        for item in notify_choice["sequence"]
        if "if" in item
    )
    condition = Template(notify_choice["conditions"][0]["value_template"], hass)
    report = {"budget_exceeded": None, "change_percent": 30}
    assert (
        condition.async_render(
            {
                **automation["variables"],
                "ha_eco_report": report,
            }
        )
        is True
    )
    assert (
        condition.async_render(
            {
                **automation["variables"],
                "report_notification_mode": "anomaly",
                "ha_eco_report": {
                    "budget_exceeded": False,
                    "change_percent": 0,
                    "anomalies": {"anomaly_dates": ["2026-03-01"]},
                },
            }
        )
        is True
    )
    assert (
        condition.async_render(
            {
                **automation["variables"],
                "report_notification_mode": "anomaly",
                "ha_eco_report": {
                    "budget_exceeded": False,
                    "change_percent": 0,
                    "anomalies": {"anomaly_dates": []},
                },
            }
        )
        is False
    )
    assert (
        condition.async_render(
            {
                **automation["variables"],
                "report_notification_mode": "any_alert",
                "ha_eco_report": {
                    "budget_exceeded": False,
                    "change_percent": 0,
                    "anomalies": {"anomaly_dates": ["2026-03-01"]},
                },
            }
        )
        is True
    )
    for runs, expected in (
        ([{"direction": "decrease"}], True),
        ([{"direction": "increase"}], False),
        ([], False),
    ):
        assert (
            condition.async_render(
                {
                    **automation["variables"],
                    "report_notification_mode": "sustained_decrease",
                    "ha_eco_report": {
                        "budget_exceeded": False,
                        "change_percent": 0,
                        "anomalies": {"new_sustained_runs": runs},
                    },
                }
            )
            is expected
        )
    hass.states.async_set("input_text.last_report", "same-report")
    assert (
        condition.async_render(
            {
                **automation["variables"],
                "ha_eco_report": {
                    "report_id": "same-report",
                    "budget_exceeded": None,
                    "change_percent": 30,
                },
            }
        )
        is False
    )
    assert (
        condition.async_render(
            {
                **automation["variables"],
                "ha_eco_report": {**report, "change_percent": 10},
            }
        )
        is False
    )
    assert (
        condition.async_render(
            {
                **automation["variables"],
                "report_notification_mode": "decrease",
                "ha_eco_report": {"budget_exceeded": None, "change_percent": -30},
            }
        )
        is True
    )
    assert (
        condition.async_render(
            {
                **automation["variables"],
                "report_notification_mode": "decrease",
                "ha_eco_report": {"budget_exceeded": None, "change_percent": -10},
            }
        )
        is False
    )
    assert (
        condition.async_render(
            {
                **automation["variables"],
                "report_notification_mode": "budget",
                "ha_eco_report": {"budget_exceeded": True, "change_percent": None},
            }
        )
        is True
    )
    assert (
        condition.async_render(
            {
                **automation["variables"],
                "report_notification_mode": "budget",
                "ha_eco_report": {"budget_exceeded": None, "change_percent": None},
            }
        )
        is False
    )
    assert (
        condition.async_render(
            {
                **automation["variables"],
                "report_notification_mode": "any_alert",
                "ha_eco_report": {"budget_exceeded": False, "change_percent": 30},
            }
        )
        is True
    )
    assert (
        condition.async_render(
            {
                **automation["variables"],
                "report_notification_mode": "any_alert",
                "ha_eco_report": {"budget_exceeded": False, "change_percent": -30},
            }
        )
        is True
    )
    assert (
        condition.async_render(
            {
                **automation["variables"],
                "report_notification_mode": "budget_or_decrease",
                "ha_eco_report": {"budget_exceeded": False, "change_percent": -30},
            }
        )
        is True
    )
    assert (
        condition.async_render(
            {
                **automation["variables"],
                "report_notification_mode": "budget_or_increase",
                "ha_eco_report": {"budget_exceeded": False, "change_percent": None},
            }
        )
        is False
    )
    assert (
        condition.async_render(
            {
                **automation["variables"],
                "report_notification_mode": "always",
                "ha_eco_report": {"budget_exceeded": None, "change_percent": None},
            }
        )
        is True
    )
    assert (
        condition.async_render(
            {
                **automation["variables"],
                "report_notification_mode": "forecast_budget",
                "forecast_should_notify": True,
                "ha_eco_report": {"budget_exceeded": None, "change_percent": None},
            }
        )
        is True
    )
    assert (
        condition.async_render(
            {
                **automation["variables"],
                "report_notification_mode": "forecast_budget",
                "forecast_should_notify": False,
                "ha_eco_report": {"budget_exceeded": None, "change_percent": None},
            }
        )
        is False
    )


async def test_scheduled_report_forecast_budget_alert_is_unknown_safe_and_rearms(
    hass,
) -> None:
    inputs = BlueprintInputs(
        _scheduled_report_blueprint(),
        {
            "use_blueprint": {
                "input": {
                    "period": "day",
                    "at": "08:00:00",
                    "area": "household",
                    "figure": "cost",
                    "notification_actions": [
                        {"action": "persistent_notification.create"}
                    ],
                    "notification_mode": "forecast_budget",
                    "forecast_cost_sensor": "sensor.cost_forecast",
                    "forecast_dedupe_entity": "input_text.last_forecast_alert",
                }
            }
        },
    )
    inputs.validate()
    automation = inputs.async_substitute()
    notify_variables = next(
        action["variables"] for action in automation["actions"] if "variables" in action
    )
    forecast_condition = Template(notify_variables["forecast_should_notify"], hass)
    reset_condition = Template(
        automation["actions"][1]["if"][0]["value_template"], hass
    )
    context = {
        **automation["variables"],
        "report_notification_mode": "forecast_budget",
    }

    hass.states.async_set(
        "sensor.cost_forecast",
        "350",
        {"scenario_30_days": 350, "budget": 300, "budget_exceeded": True},
    )
    assert forecast_condition.async_render(context) is True
    projection = Template(
        notify_variables["ha_eco_forecast_budget"]["projected_30_day"], hass
    )
    limit = Template(notify_variables["ha_eco_forecast_budget"]["budget_30_day"], hass)
    assert projection.async_render(context, parse_result=True) == 350
    assert limit.async_render(context, parse_result=True) == 300

    hass.states.async_set("input_text.last_forecast_alert", "exceeded")
    assert forecast_condition.async_render(context) is False
    hass.states.async_set(
        "sensor.cost_forecast",
        "290",
        {"scenario_30_days": 290, "budget": 300, "budget_exceeded": False},
    )
    assert forecast_condition.async_render(context) is False
    assert reset_condition.async_render(context) is True

    hass.states.async_set("input_text.last_forecast_alert", "clear")
    hass.states.async_set(
        "sensor.cost_forecast",
        "350",
        {"scenario_30_days": 350, "budget": 300, "budget_exceeded": True},
    )
    assert forecast_condition.async_render(context) is True
    hass.states.async_set(
        "sensor.cost_forecast",
        "unavailable",
        {"scenario_30_days": 350, "budget": 300, "budget_exceeded": True},
    )
    assert forecast_condition.async_render(context) is False


def test_month_report_windows_use_complete_local_calendar_months() -> None:
    now = dt_util.as_local(datetime.fromisoformat("2026-03-15T12:00:00+01:00"))
    start, end, previous = report_windows("month", now)
    assert (start.date().isoformat(), end.date().isoformat()) == (
        "2026-02-01",
        "2026-03-01",
    )
    assert previous.date().isoformat() == "2026-01-01"


@pytest.mark.parametrize(
    ("period", "expected"),
    [
        ("day", ("2026-03-14", "2026-03-15", "2026-03-13")),
        ("week", ("2026-03-02", "2026-03-09", "2026-02-23")),
        ("year", ("2025-01-01", "2026-01-01", "2024-01-01")),
    ],
)
def test_report_windows(period: str, expected: tuple[str, str, str]) -> None:
    now = dt_util.as_local(datetime.fromisoformat("2026-03-15T12:00:00+01:00"))
    windows = report_windows(period, now)
    assert tuple(window.date().isoformat() for window in windows) == expected


def test_report_windows_reject_unsupported_period() -> None:
    now = dt_util.as_local(datetime.fromisoformat("2026-03-15T12:00:00+01:00"))
    with pytest.raises(ValueError, match="Unsupported"):
        report_windows("hour", now)


def test_daily_anomalies_use_same_weekday_median_and_mad() -> None:
    target_date = datetime.fromisoformat("2026-03-02").date()
    sample_values = [9.0, 10.0, 10.0, 11.0, 10.0, 9.0, 10.0, 11.0]
    history: list[DailyReport] = [
        {
            "date": (target_date - timedelta(days=7 * week)).isoformat(),
            "value": sample_values[week - 1],
            "complete": True,
        }
        for week in range(1, 9)
    ]
    ordinary_day: DailyReport = {
        "date": target_date.isoformat(),
        "value": 11.0,
        "complete": True,
    }
    ordinary = compare_daily_anomalies(
        history,
        [ordinary_day],
    )
    assert ordinary["available"] is True
    assert ordinary["compared_days"] == 1
    assert ordinary["uncompared_days"] == 0
    assert ordinary["anomaly_dates"] == []

    unusual_day: DailyReport = {
        "date": target_date.isoformat(),
        "value": 14.0,
        "complete": True,
    }
    unusual = compare_daily_anomalies(
        history,
        [unusual_day],
    )
    assert unusual["anomaly_dates"] == [target_date.isoformat()]
    assert unusual["anomalies"][0]["baseline_days"] == 8
    assert unusual["anomalies"][0]["direction"] == "increase"
    score = unusual["anomalies"][0]["robust_z_score"]
    assert score is not None
    assert score >= 3.5

    low_day: DailyReport = {
        "date": target_date.isoformat(),
        "value": 6.0,
        "complete": True,
    }
    low = compare_daily_anomalies(
        history,
        [low_day],
    )
    assert low["anomalies"][0]["direction"] == "decrease"


def test_sustained_anomalies_require_consecutive_same_direction() -> None:
    start = datetime.fromisoformat("2026-03-02").date()
    history: list[DailyReport] = [
        {
            "date": (start + timedelta(days=day) - timedelta(weeks=week)).isoformat(),
            "value": 10.0,
            "complete": True,
        }
        for day in range(8)
        for week in range(1, 9)
    ]
    current: list[DailyReport] = [
        {
            "date": (start + timedelta(days=day)).isoformat(),
            "value": value,
            "complete": value is not None,
        }
        for day, value in enumerate([8.0, 8.0, 8.0, None, 8.0, 8.0, 12.0, 12.0])
    ]
    result = compare_daily_anomalies(history, list(reversed(current)))
    assert result["sustained_runs"] == [
        {"start": "2026-03-02", "end": "2026-03-04", "days": 3, "direction": "decrease"}
    ]


def test_new_sustained_anomalies_cross_boundaries_without_repeated_alerts() -> None:
    start = datetime.fromisoformat("2026-03-02").date()
    history: list[DailyReport] = [
        {
            "date": (start - timedelta(days=day)).isoformat(),
            "value": 8.0 if day <= 2 else 10.0,
            "complete": True,
        }
        for day in range(1, 60)
    ]
    current: list[DailyReport] = [
        {"date": start.isoformat(), "value": 8.0, "complete": True}
    ]
    assert new_sustained_anomalies(history, current, start)[0]["days"] == 3
    history[0]["value"] = None
    history[0]["complete"] = False
    assert new_sustained_anomalies(history, current, start) == []
    history[0]["value"] = 8.0
    history[0]["complete"] = True
    history[2]["value"] = 8.0
    assert new_sustained_anomalies(history, current, start) == []


def test_sustained_anomalies_from_hourly_statistics_across_report_boundary() -> None:
    start = datetime.fromisoformat("2026-03-02T00:00:00+00:00")
    history_start = start - timedelta(days=59)
    rows = {
        "energy": {
            (history_start + timedelta(hours=hour)).timestamp(): (
                8 / 24 if hour >= 57 * 24 else 10 / 24
            )
            for hour in range(60 * 24)
        }
    }
    history = aggregate_report(rows, ["energy"], history_start, start)
    current = aggregate_report(rows, ["energy"], start, start + timedelta(days=1))
    result = new_sustained_anomalies(history["daily"], current["daily"], start.date())
    assert result == [
        {"start": "2026-02-28", "end": "2026-03-02", "days": 3, "direction": "decrease"}
    ]


def test_daily_anomalies_roll_forward_within_report() -> None:
    start = datetime.fromisoformat("2026-01-05").date()
    days: list[DailyReport] = [
        {
            "date": (start + timedelta(weeks=week)).isoformat(),
            "value": 20.0 if week == 8 else 10.0,
            "complete": True,
        }
        for week in range(10)
    ]
    result = compare_daily_anomalies([], list(reversed(days)))
    assert result["compared_days"] == 4
    assert result["anomaly_dates"] == [days[8]["date"]]
    assert result["anomalies"][0]["baseline_days"] == 8


def test_daily_anomalies_skip_unrepresentable_baseline() -> None:
    target = datetime.fromisoformat("2026-03-02").date()
    history: list[DailyReport] = [
        {
            "date": (target - timedelta(weeks=week)).isoformat(),
            "value": 1e308,
            "complete": True,
        }
        for week in range(1, 9)
    ]
    result = compare_daily_anomalies(
        history, [{"date": target.isoformat(), "value": 1.0, "complete": True}]
    )
    assert result["available"] is False
    assert result["compared_days"] == 0
    assert result["anomalies"] == []


def test_daily_anomalies_preserve_detection_when_score_overflows() -> None:
    target = datetime.fromisoformat("2026-03-02").date()
    samples = [1e-310, 2e-310, 3e-310, 4e-310, 5e-310, 6e-310, 7e-310, 8e-310]
    history: list[DailyReport] = [
        {
            "date": (target - timedelta(weeks=week)).isoformat(),
            "value": value,
            "complete": True,
        }
        for week, value in enumerate(samples, 1)
    ]
    result = compare_daily_anomalies(
        history, [{"date": target.isoformat(), "value": 1.0, "complete": True}]
    )
    assert result["anomaly_dates"] == [target.isoformat()]
    assert result["anomalies"][0]["robust_z_score"] is None


def test_daily_anomalies_handle_zero_mad_and_insufficient_history() -> None:
    target_date = datetime.fromisoformat("2026-03-02").date()
    stable_history: list[DailyReport] = [
        {
            "date": (target_date - timedelta(days=7 * week)).isoformat(),
            "value": 10.0,
            "complete": True,
        }
        for week in range(1, 9)
    ]
    stable_change = compare_daily_anomalies(
        stable_history,
        [{"date": target_date.isoformat(), "value": 10.2, "complete": True}],
    )
    assert stable_change["anomaly_dates"] == [target_date.isoformat()]
    assert stable_change["anomalies"][0]["baseline_mad"] == 0
    assert stable_change["anomalies"][0]["robust_z_score"] is None

    # Compare against the baseline, not the larger of baseline and observed.
    just_above = compare_daily_anomalies(
        stable_history,
        [{"date": target_date.isoformat(), "value": 10.1005, "complete": True}],
    )
    assert just_above["anomaly_dates"] == [target_date.isoformat()]

    for baseline, observed, expected in (
        (-10.0, -9.8995, True),
        (-10.0, -9.95, False),
        (0.0, 1e-10, False),
        (0.0, 2e-9, True),
    ):
        history: list[DailyReport] = [
            {"date": day["date"], "value": baseline, "complete": day["complete"]}
            for day in stable_history
        ]
        result = compare_daily_anomalies(
            history,
            [{"date": target_date.isoformat(), "value": observed, "complete": True}],
        )
        assert bool(result["anomaly_dates"]) is expected

    unavailable = compare_daily_anomalies(
        stable_history[:5],
        [{"date": target_date.isoformat(), "value": 100.0, "complete": True}],
    )
    assert unavailable["available"] is False
    assert unavailable["compared_days"] == 0
    assert unavailable["uncompared_days"] == 1
    assert unavailable["anomaly_dates"] == []

    incomplete = compare_daily_anomalies(
        stable_history,
        [{"date": target_date.isoformat(), "value": None, "complete": False}],
    )
    assert incomplete["available"] is False


def test_anomaly_comparison_reports_partial_coverage() -> None:
    start = datetime.fromisoformat("2026-03-02").date()
    history: list[DailyReport] = [
        {
            "date": (start - timedelta(weeks=week)).isoformat(),
            "value": 10.0,
            "complete": True,
        }
        for week in range(1, 9)
    ]
    current: list[DailyReport] = [
        {"date": start.isoformat(), "value": 10.0, "complete": True},
        {
            "date": (start + timedelta(days=1)).isoformat(),
            "value": 10.0,
            "complete": True,
        },
        {
            "date": (start + timedelta(days=2)).isoformat(),
            "value": None,
            "complete": False,
        },
    ]
    result = compare_daily_anomalies(history, current)
    assert result["available"] is True
    assert result["compared_days"] == 1
    assert result["uncompared_days"] == 2
    assert result["anomaly_dates"] == []


def test_report_marks_missing_hours_and_never_returns_partial_total() -> None:
    start = dt_util.as_local(datetime.fromisoformat("2026-01-01T00:00:00+01:00"))
    end = dt_util.as_local(datetime.fromisoformat("2026-01-03T00:00:00+01:00"))
    rows = {"energy": {start.timestamp() + index * 3600: 1.0 for index in range(47)}}
    result = aggregate_report(rows, ["energy"], start, end)
    assert result["complete"] is False
    assert result["total"] is None
    assert result["complete_days"] == 1
    assert result["daily"][1]["value"] is None


def test_report_groups_utc_hours_by_local_day_with_fractional_utc_offset() -> None:
    timezone = ZoneInfo("Asia/Kathmandu")
    start = datetime(2026, 1, 1, tzinfo=timezone)
    end = datetime(2026, 1, 2, tzinfo=timezone)
    timestamps = []
    hour = math.ceil(start.timestamp() / 3600) * 3600
    while hour < end.timestamp():
        timestamps.append(float(hour))
        hour += 3600
    assert len(timestamps) == 24

    rows = {"energy": dict.fromkeys(timestamps, 1.0)}
    result = aggregate_report(rows, ["energy"], start, end)
    assert result["complete"] is True
    assert result["complete_days"] == 1
    assert result["daily"][0]["value"] == 24.0
    assert result["total"] == 24.0

    rows["energy"].pop(timestamps[0])
    incomplete = aggregate_report(rows, ["energy"], start, end)
    assert incomplete["complete"] is False
    assert incomplete["daily"][0]["value"] is None
    assert incomplete["total"] is None


@pytest.mark.parametrize(
    ("day", "expected_hours"),
    [("2026-03-29", 23), ("2026-10-25", 25)],
)
def test_report_counts_utc_hours_across_daylight_saving_changes(
    day: str, expected_hours: int
) -> None:
    timezone = ZoneInfo("Europe/Berlin")
    start = datetime.fromisoformat(day).replace(tzinfo=timezone)
    end = (datetime.fromisoformat(day) + timedelta(days=1)).replace(tzinfo=timezone)
    timestamps = []
    hour = math.ceil(start.timestamp() / 3600) * 3600
    while hour < end.timestamp():
        timestamps.append(float(hour))
        hour += 3600
    assert len(timestamps) == expected_hours

    result = aggregate_report(
        {"energy": dict.fromkeys(timestamps, 1.0)}, ["energy"], start, end
    )
    assert result["complete"] is True
    assert result["daily"][0]["value"] == expected_hours
    assert result["total"] == expected_hours


def test_report_keeps_daily_and_period_overflow_unavailable() -> None:
    start = dt_util.as_local(datetime.fromisoformat("2026-01-01T00:00:00+01:00"))
    end = dt_util.as_local(datetime.fromisoformat("2026-01-03T00:00:00+01:00"))
    timestamps = [start.timestamp() + index * 3600 for index in range(48)]

    daily_overflow = aggregate_report(
        {"energy": dict.fromkeys(timestamps, 1e307)}, ["energy"], start, end
    )
    assert daily_overflow["total"] is None
    assert daily_overflow["daily"][0]["value"] is None
    assert daily_overflow["complete"] is True

    nonfinite_input = aggregate_report(
        {"energy": dict.fromkeys(timestamps, float("nan"))},
        ["energy"],
        start,
        end,
    )
    assert nonfinite_input["total"] is None
    assert nonfinite_input["complete"] is False

    period_values = dict.fromkeys(timestamps, 0.0)
    period_values[timestamps[0]] = 1e308
    period_values[timestamps[24]] = 1e308
    period_overflow = aggregate_report(
        {"energy": period_values}, ["energy"], start, end
    )
    assert period_overflow["daily"][0]["value"] == 1e308
    assert period_overflow["daily"][1]["value"] == 1e308
    assert period_overflow["total"] is None


def test_ratio_report_keeps_overflow_unavailable() -> None:
    start = dt_util.as_local(datetime.fromisoformat("2026-01-01T00:00:00+01:00"))
    end = dt_util.as_local(datetime.fromisoformat("2026-01-02T00:00:00+01:00"))
    timestamps = [start.timestamp() + index * 3600 for index in range(24)]
    result = aggregate_report(
        {
            "numerator": dict.fromkeys(timestamps, 1e308 / 24),
            "denominator": dict.fromkeys(timestamps, 1e-308 / 24),
        },
        ["numerator"],
        start,
        end,
        denominator_ids=["denominator"],
    )
    assert result["total"] is None
    assert result["daily"][0]["value"] is None
    assert result["complete"] is True


def test_period_ratio_can_be_finite_when_daily_ratio_overflows() -> None:
    start = dt_util.as_local(datetime.fromisoformat("2026-01-01T00:00:00+01:00"))
    end = dt_util.as_local(datetime.fromisoformat("2026-01-03T00:00:00+01:00"))
    timestamps = [start.timestamp() + index * 3600 for index in range(48)]
    numerators = dict.fromkeys(timestamps, 0.0)
    denominators = dict.fromkeys(timestamps, 0.0)
    numerators[timestamps[0]] = 1e308
    denominators[timestamps[0]] = 1e-308
    denominators[timestamps[24]] = 1e308
    result = aggregate_report(
        {"numerator": numerators, "denominator": denominators},
        ["numerator"],
        start,
        end,
        denominator_ids=["denominator"],
    )
    assert result["daily"][0]["value"] is None
    assert result["total"] == 1
    assert result["complete"] is True


def test_period_ratio_is_unavailable_when_period_sums_overflow() -> None:
    start = dt_util.as_local(datetime.fromisoformat("2026-01-01T00:00:00+01:00"))
    end = dt_util.as_local(datetime.fromisoformat("2026-01-03T00:00:00+01:00"))
    timestamps = [start.timestamp() + index * 3600 for index in range(48)]
    numerators = dict.fromkeys(timestamps, 0.0)
    denominators = dict.fromkeys(timestamps, 0.0)
    numerators[timestamps[0]] = 1e308
    numerators[timestamps[24]] = 1e308
    denominators[timestamps[0]] = 1e308
    denominators[timestamps[24]] = 1e308
    result = aggregate_report(
        {"numerator": numerators, "denominator": denominators},
        ["numerator"],
        start,
        end,
        denominator_ids=["denominator"],
    )
    assert [day["value"] for day in result["daily"]] == [1, 1]
    assert result["total"] is None
    assert result["complete"] is True


def test_report_csv_keeps_missing_values_empty() -> None:
    start = dt_util.as_local(datetime.fromisoformat("2026-01-01T00:00:00+01:00"))
    end = dt_util.as_local(datetime.fromisoformat("2026-01-02T00:00:00+01:00"))
    missing = aggregate_report({}, ["energy"], start, end)
    exported = report_csv(missing, missing).splitlines()
    assert exported[0] == "period,date,value,complete"
    local_date = start.date().isoformat()
    assert exported[1] == f"current,{local_date},,False"
    assert exported[2] == f"previous,{local_date},,False"


def test_ratio_report_uses_period_sums() -> None:
    start = dt_util.as_local(datetime.fromisoformat("2026-01-01T00:00:00+01:00"))
    end = dt_util.as_local(datetime.fromisoformat("2026-01-02T00:00:00+01:00"))
    rows = {
        "cost": {start.timestamp() + index * 3600: 2.0 for index in range(24)},
        "energy": {start.timestamp() + index * 3600: 4.0 for index in range(24)},
    }
    result = aggregate_report(
        rows, ["cost"], start, end, denominator_ids=["energy"], scale=1
    )
    assert result["total"] == 0.5


def test_ratio_report_is_unavailable_for_missing_or_zero_denominator() -> None:
    start = dt_util.as_local(datetime.fromisoformat("2026-01-01T00:00:00+01:00"))
    end = dt_util.as_local(datetime.fromisoformat("2026-01-02T00:00:00+01:00"))
    rows = {
        "cost": {start.timestamp() + index * 3600: 2.0 for index in range(24)},
        "energy": {start.timestamp() + index * 3600: 0.0 for index in range(24)},
    }
    result = aggregate_report(rows, ["cost"], start, end, denominator_ids=["energy"])
    assert result["complete"] is True
    assert result["total"] is None
    result_missing = aggregate_report(
        {}, ["cost"], start, end, denominator_ids=["energy"]
    )
    assert result_missing["complete"] is False
    assert result_missing["total"] is None


@pytest.mark.usefixtures("energy")
async def test_report_action_returns_comparison_and_coverage(
    hass, config_entry: MockConfigEntry
) -> None:
    await setup_entry(hass, config_entry)
    previous_start = dt_util.as_local(
        datetime.fromisoformat("2026-01-01T00:00:00+00:00")
    )
    current_start = dt_util.as_local(
        datetime.fromisoformat("2026-01-02T00:00:00+00:00")
    )
    current_end = dt_util.as_local(datetime.fromisoformat("2026-01-03T00:00:00+00:00"))
    rows = {
        "sensor.energy": {
            previous_start.timestamp() + index * 3600: 1.0 for index in range(48)
        }
    }
    with (
        patch.object(
            service_module,
            "report_windows",
            return_value=(current_start, current_end, previous_start),
        ),
        patch.object(service_module, "async_figures", return_value={}),
        patch.object(
            service_module,
            "analytics_selection",
            return_value=(["sensor.energy"], [], 1.0),
        ),
        patch.object(
            service_module, "async_hourly_changes", return_value=rows
        ) as hourly_changes,
    ):
        response = await hass.services.async_call(
            DOMAIN,
            "report",
            {"area": "household", "figure": "energy", "period": "day"},
            blocking=True,
            return_response=True,
        )
        rows["sensor.energy"].clear()
        incomplete_response = await hass.services.async_call(
            DOMAIN,
            "report",
            {"area": "household", "figure": "energy", "period": "day"},
            blocking=True,
            return_response=True,
        )
    assert response["current"]["total"] == 24
    assert response["previous"]["total"] == 24
    assert response["change_percent"] == 0
    assert response["anomalies"]["available"] is False
    assert response["anomalies"]["anomaly_dates"] == []
    assert (
        hourly_changes.call_args.args[2]
        == (current_start - timedelta(days=59)).timestamp()
    )
    assert response["report_id"] == (
        f"household:energy:day:{current_start.date().isoformat()}"
    )
    assert response["csv"].startswith("period,date,value,complete\r\n")
    assert response["csv"].count("\n") == 3
    assert incomplete_response["change_percent"] is None
    assert incomplete_response["current"]["total"] is None


@pytest.mark.usefixtures("energy")
async def test_report_recovers_verified_zeros_but_preserves_missing_meter_rows(
    hass, config_entry: MockConfigEntry
) -> None:
    # Arrange: the household wrote one changed hour and 24 calculated hours.
    await setup_entry(hass, config_entry)
    start = datetime(2026, 1, 2, tzinfo=ZoneInfo("UTC"))
    end = start + timedelta(days=1)
    hours = [start.timestamp() + index * 3600 for index in range(24)]
    rows = {
        "electricity_lens:household_energy": {hours[0]: 2.0},
        "electricity_lens:grid_hours": dict.fromkeys(hours, 1.0),
        "sensor.grid_import": dict.fromkeys(hours, 0.0),
        "sensor.grid_export": dict.fromkeys(hours, 0.0),
        "sensor.solar": dict.fromkeys(hours, 0.0),
    }
    rows["sensor.grid_import"][hours[0]] = 2.0
    with (
        patch.object(
            service_module, "report_windows", return_value=(start, end, start)
        ),
        patch.object(
            service_module,
            "async_hourly_changes",
            side_effect=lambda *_: {key: values.copy() for key, values in rows.items()},
        ),
    ):
        # Act: remove a raw row between the two otherwise identical reports.
        data = {"area": "household", "figure": "energy", "period": "day"}
        complete = await hass.services.async_call(
            DOMAIN, "report", data, blocking=True, return_response=True
        )
        del rows["sensor.grid_import"][hours[1]]
        incomplete = await hass.services.async_call(
            DOMAIN, "report", data, blocking=True, return_response=True
        )
    # Assert: calculated coverage alone cannot turn missing input into a zero.
    assert complete["current"]["total"] == 2.0
    assert complete["current"]["coverage_percent"] == 100
    assert incomplete["current"]["total"] is None
    assert incomplete["current"]["coverage_percent"] == 0


@pytest.mark.usefixtures("energy")
async def test_tariff_saving_report_recovers_only_covered_zero_hours(
    hass, config_entry: MockConfigEntry
) -> None:
    await setup_entry(hass, config_entry)
    start = datetime(2026, 1, 2, tzinfo=ZoneInfo("UTC"))
    end = start + timedelta(days=1)
    hours = [start.timestamp() + index * 3600 for index in range(24)]
    coverage = dict.fromkeys(hours, 1.0)
    savings = {hours[0]: 0.4}

    async def hourly(_hass, ids, *_):
        assert "electricity_lens:grid_hours" in ids
        return {
            "electricity_lens:grid_hours": coverage.copy(),
            "electricity_lens:grid_cheap_saving": savings.copy(),
        }

    with (
        patch.object(
            service_module, "report_windows", return_value=(start, end, start)
        ),
        patch.object(service_module, "async_figures", return_value={}),
        patch.object(
            service_module,
            "analytics_selection",
            return_value=(
                ["electricity_lens:grid_cheap_saving"],
                [],
                1.0,
            ),
        ),
        patch.object(service_module, "async_hourly_changes", side_effect=hourly),
    ):
        complete = await hass.services.async_call(
            DOMAIN,
            "report",
            {"area": "grid", "figure": "cheap_saving", "period": "day"},
            blocking=True,
            return_response=True,
        )
        del coverage[hours[1]]
        incomplete = await hass.services.async_call(
            DOMAIN,
            "report",
            {"area": "grid", "figure": "cheap_saving", "period": "day"},
            blocking=True,
            return_response=True,
        )

    assert complete["unit"] == hass.config.currency
    assert complete["current"]["total"] == pytest.approx(0.4)
    assert complete["current"]["coverage_percent"] == 100
    assert incomplete["current"]["total"] is None
    assert incomplete["current"]["coverage_percent"] < 100


@pytest.mark.usefixtures("energy")
async def test_report_does_not_restore_household_cost_zero_with_standing_charge(
    hass, config_entry: MockConfigEntry
) -> None:
    await setup_entry(hass, config_entry)
    coordinator = config_entry.runtime_data
    coordinator.household_state.standing_charge.points = [(0.0, 0.25)]

    query_ids, evidence = computed_hourly_query(
        ["electricity_lens:household_cost"], coordinator
    )

    assert query_ids == ["electricity_lens:household_cost"]
    assert evidence == {}


@pytest.mark.usefixtures("energy")
async def test_report_action_suppresses_overflowed_change_percent(
    hass, config_entry: MockConfigEntry
) -> None:
    await setup_entry(hass, config_entry)
    start = dt_util.as_local(datetime.fromisoformat("2026-01-02T00:00:00+00:00"))
    end = dt_util.as_local(datetime.fromisoformat("2026-01-03T00:00:00+00:00"))
    previous_start = dt_util.as_local(
        datetime.fromisoformat("2026-01-01T00:00:00+00:00")
    )
    current_report = {
        "total": 1e308,
        "complete": True,
        "expected_days": 1,
        "complete_days": 1,
        "coverage_percent": 100.0,
        "daily": [{"date": "2026-01-02", "value": 1e308, "complete": True}],
    }
    previous_report = {
        **current_report,
        "total": -1e308,
        "daily": [{"date": "2026-01-01", "value": -1e308, "complete": True}],
    }
    with (
        patch.object(
            service_module,
            "report_windows",
            return_value=(start, end, previous_start),
        ),
        patch.object(service_module, "async_figures", return_value={}),
        patch.object(
            service_module,
            "analytics_selection",
            return_value=([], [], 1.0),
        ),
        patch.object(service_module, "async_hourly_changes", return_value={}),
        patch.object(
            service_module,
            "aggregate_report",
            side_effect=[current_report, previous_report, current_report],
        ),
    ):
        response = await hass.services.async_call(
            DOMAIN,
            "report",
            {"area": "household", "figure": "energy", "period": "day"},
            blocking=True,
            return_response=True,
        )
    assert response["current"]["total"] == 1e308
    assert response["change_percent"] is None


@pytest.mark.usefixtures("energy")
async def test_report_action_rejects_unsupported_period(
    hass, config_entry: MockConfigEntry
) -> None:
    await setup_entry(hass, config_entry)
    with pytest.raises(ServiceValidationError, match="period"):
        await hass.services.async_call(
            DOMAIN,
            "report",
            {"area": "household", "figure": "energy", "period": "hour"},
            blocking=True,
            return_response=True,
        )


@pytest.mark.usefixtures("energy")
async def test_report_action_rejects_unknown_figure(
    hass, config_entry: MockConfigEntry
) -> None:
    await setup_entry(hass, config_entry)
    with (
        patch.object(service_module, "async_figures", return_value={}),
        patch.object(service_module, "analytics_selection", return_value=None),
        pytest.raises(ServiceValidationError, match="figure"),
    ):
        await hass.services.async_call(
            DOMAIN,
            "report",
            {"area": "not-an-area", "figure": "energy", "period": "day"},
            blocking=True,
            return_response=True,
        )


@pytest.mark.usefixtures("energy")
async def test_report_action_requires_loaded_integration(
    hass, config_entry: MockConfigEntry
) -> None:
    await setup_entry(hass, config_entry)
    assert await hass.config_entries.async_unload(config_entry.entry_id)
    with pytest.raises(ServiceValidationError, match="not loaded"):
        await hass.services.async_call(
            DOMAIN,
            "report",
            {"area": "household", "figure": "energy", "period": "day"},
            blocking=True,
            return_response=True,
        )


@pytest.mark.parametrize(
    ("saved_budget", "expected_exceeded"), [(60.0, True), (None, None)]
)
@pytest.mark.usefixtures("energy")
async def test_cost_report_scales_saved_budget_and_preserves_unknown(
    hass,
    config_entry: MockConfigEntry,
    saved_budget: float | None,
    expected_exceeded: bool | None,
) -> None:
    await setup_entry(hass, config_entry)
    coordinator = config_entry.runtime_data
    previous_start = dt_util.as_local(
        datetime.fromisoformat("2026-01-01T00:00:00+00:00")
    )
    current_start = dt_util.as_local(
        datetime.fromisoformat("2026-01-02T00:00:00+00:00")
    )
    current_end = dt_util.as_local(datetime.fromisoformat("2026-01-03T00:00:00+00:00"))
    rows = {
        "sensor.cost": {
            previous_start.timestamp() + index * 3600: 1.0 for index in range(48)
        }
    }
    with (
        patch.object(
            service_module,
            "report_windows",
            return_value=(current_start, current_end, previous_start),
        ),
        patch.object(service_module, "async_figures", return_value={}),
        patch.object(
            service_module,
            "analytics_selection",
            return_value=(["sensor.cost"], [], 1.0),
        ),
        patch.object(service_module, "async_hourly_changes", return_value=rows),
        patch.object(
            coordinator.profiles,
            "async_get",
            return_value={"budget": saved_budget} if saved_budget is not None else None,
        ),
    ):
        response = await hass.services.async_call(
            DOMAIN,
            "report",
            {"area": "household", "figure": "cost", "period": "day"},
            blocking=True,
            return_response=True,
        )
    assert response["budget_30_day"] == saved_budget
    assert response["budget"] == (2 if saved_budget is not None else None)
    assert response["budget_exceeded"] is expected_exceeded
