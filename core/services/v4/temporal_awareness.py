# =========================================================
# FILE: core/services/v4/temporal_awareness.py
# JARVIS v4 - TEMPORAL AWARENESS RUNTIME (Stage 2F S2F-M1)
# =========================================================
#
# CONTRACT:
# - Pure stdlib runtime helpers for time model, age, and freshness status
# - All ages/status computed from injected clock + supplied timestamps
# - No persistence, file I/O, network, provider calls, or import-time side effects
# =========================================================

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Protocol


class TemporalState(str, Enum):
    UNKNOWN = "unknown"
    CURRENT = "current"
    STALE = "stale"
    EXPIRED = "expired"
    FUTURE = "future"


class TemporalClock(Protocol):
    def now(self) -> datetime:
        ...


@dataclass(frozen=True)
class TemporalAge:
    reference_at: datetime | None
    now: datetime
    signed_seconds: float | None
    absolute_seconds: float | None
    is_future: bool
    days: int | None
    hours: int | None
    minutes: int | None

    def as_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["reference_at"] = _datetime_to_iso(self.reference_at)
        payload["now"] = _datetime_to_iso(self.now)
        return payload


@dataclass(frozen=True)
class TemporalStatus:
    state: str
    age: TemporalAge
    stale_after_seconds: float | None
    expires_at: datetime | None
    reason: str
    current_or_historical: str

    def as_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["age"] = self.age.as_dict()
        payload["expires_at"] = _datetime_to_iso(self.expires_at)
        return payload


class SystemTemporalClock:
    def now(self) -> datetime:
        return datetime.now(timezone.utc)


class FixedTemporalClock:
    def __init__(self, fixed_at: datetime | str) -> None:
        parsed = parse_temporal_value(fixed_at)
        if parsed is None:
            raise ValueError("fixed clock requires a non-null datetime")
        self._fixed_at = parsed

    def now(self) -> datetime:
        return self._fixed_at


def _datetime_to_iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def parse_temporal_value(value: datetime | str | None) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)
    if isinstance(value, str):
        text = value.strip()
        if not text:
            raise ValueError("invalid temporal value: empty string")
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        try:
            parsed = datetime.fromisoformat(text)
        except ValueError as exc:
            raise ValueError(f"invalid temporal value: {value!r}") from exc
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    raise ValueError(f"invalid temporal value type: {type(value).__name__}")


def _resolve_now(
    now: datetime | str | None = None,
    clock: TemporalClock | None = None,
) -> datetime:
    if now is not None:
        parsed = parse_temporal_value(now)
        if parsed is None:
            raise ValueError("now cannot be null")
        return parsed
    if clock is not None:
        return clock.now()
    return SystemTemporalClock().now()


def calculate_age(
    reference_at: datetime | str | None,
    now: datetime | str | None = None,
    clock: TemporalClock | None = None,
) -> TemporalAge:
    now_dt = _resolve_now(now, clock)
    ref_dt = parse_temporal_value(reference_at)
    if ref_dt is None:
        return TemporalAge(
            reference_at=None,
            now=now_dt,
            signed_seconds=None,
            absolute_seconds=None,
            is_future=False,
            days=None,
            hours=None,
            minutes=None,
        )

    signed_seconds = (now_dt - ref_dt).total_seconds()
    is_future = signed_seconds < 0
    absolute_seconds = abs(signed_seconds)
    days = int(absolute_seconds // 86400)
    hours = int((absolute_seconds % 86400) // 3600)
    minutes = int((absolute_seconds % 3600) // 60)
    return TemporalAge(
        reference_at=ref_dt,
        now=now_dt,
        signed_seconds=signed_seconds,
        absolute_seconds=absolute_seconds,
        is_future=is_future,
        days=days,
        hours=hours,
        minutes=minutes,
    )


def _current_or_historical_for_state(state: str) -> str:
    if state == TemporalState.CURRENT.value:
        return "current"
    if state == TemporalState.STALE.value:
        return "current"
    if state == TemporalState.EXPIRED.value:
        return "historical"
    if state == TemporalState.FUTURE.value:
        return "future"
    return "unknown"


def classify_temporal_status(
    reference_at: datetime | str | None,
    now: datetime | str | None = None,
    clock: TemporalClock | None = None,
    stale_after_seconds: float | None = None,
    expires_at: datetime | str | None = None,
) -> TemporalStatus:
    now_dt = _resolve_now(now, clock)
    ref_dt = parse_temporal_value(reference_at)
    age = calculate_age(reference_at, now=now_dt, clock=None)
    expires_dt = parse_temporal_value(expires_at)

    if ref_dt is None:
        state = TemporalState.UNKNOWN.value
        reason = "reference_timestamp_missing"
    elif age.is_future:
        state = TemporalState.FUTURE.value
        reason = "reference_timestamp_in_future"
    elif expires_dt is not None and expires_dt <= now_dt:
        state = TemporalState.EXPIRED.value
        reason = "expires_at_reached"
    elif (
        stale_after_seconds is not None
        and age.absolute_seconds is not None
        and age.absolute_seconds > stale_after_seconds
    ):
        state = TemporalState.STALE.value
        reason = "stale_after_threshold_exceeded"
    else:
        state = TemporalState.CURRENT.value
        reason = "within_freshness_window"

    return TemporalStatus(
        state=state,
        age=age,
        stale_after_seconds=stale_after_seconds,
        expires_at=expires_dt,
        reason=reason,
        current_or_historical=_current_or_historical_for_state(state),
    )


def build_runtime_temporal_snapshot(
    *,
    project_started_at: datetime | str | None = None,
    kernel_started_at: datetime | str | None = None,
    memory_os_started_at: datetime | str | None = None,
    now: datetime | str | None = None,
    clock: TemporalClock | None = None,
) -> dict[str, Any]:
    now_dt = _resolve_now(now, clock)
    return {
        "runtime_now": _datetime_to_iso(now_dt),
        "project_age": calculate_age(project_started_at, now=now_dt).as_dict(),
        "kernel_age": calculate_age(kernel_started_at, now=now_dt).as_dict(),
        "memory_os_age": calculate_age(memory_os_started_at, now=now_dt).as_dict(),
    }


def _select_effective_reference(*candidates: datetime | str | None) -> datetime | None:
    for candidate in candidates:
        parsed = parse_temporal_value(candidate)
        if parsed is not None:
            return parsed
    return None


def build_memory_temporal_status(
    *,
    memory_id: str,
    created_at: datetime | str | None = None,
    updated_at: datetime | str | None = None,
    stale_after_seconds: float | None = None,
    expires_at: datetime | str | None = None,
    now: datetime | str | None = None,
    clock: TemporalClock | None = None,
) -> dict[str, Any]:
    created = parse_temporal_value(created_at)
    updated = parse_temporal_value(updated_at)
    effective_reference_at = _select_effective_reference(updated_at, created_at)
    status = classify_temporal_status(
        effective_reference_at,
        now=now,
        clock=clock,
        stale_after_seconds=stale_after_seconds,
        expires_at=expires_at,
    )
    return {
        "memory_id": memory_id,
        "created": _datetime_to_iso(created),
        "updated": _datetime_to_iso(updated),
        "effective_reference_at": _datetime_to_iso(effective_reference_at),
        "temporal_status": status.as_dict(),
    }


def build_checkpoint_temporal_status(
    *,
    checkpoint_id: str,
    completed_at: datetime | str | None = None,
    owner_accepted_at: datetime | str | None = None,
    now: datetime | str | None = None,
    clock: TemporalClock | None = None,
) -> dict[str, Any]:
    completed = parse_temporal_value(completed_at)
    owner_accepted = parse_temporal_value(owner_accepted_at)
    effective_reference_at = _select_effective_reference(owner_accepted_at, completed_at)
    status = classify_temporal_status(
        effective_reference_at,
        now=now,
        clock=clock,
    )
    return {
        "checkpoint_id": checkpoint_id,
        "completed": _datetime_to_iso(completed),
        "owner_accepted": _datetime_to_iso(owner_accepted),
        "effective_reference_at": _datetime_to_iso(effective_reference_at),
        "temporal_status": status.as_dict(),
    }


def build_source_temporal_status(
    *,
    source_id: str,
    source_timestamp: datetime | str | None = None,
    observed_at: datetime | str | None = None,
    captured_at: datetime | str | None = None,
    stale_after_seconds: float | None = None,
    now: datetime | str | None = None,
    clock: TemporalClock | None = None,
) -> dict[str, Any]:
    source_ts = parse_temporal_value(source_timestamp)
    observed = parse_temporal_value(observed_at)
    captured = parse_temporal_value(captured_at)
    effective_reference_at = _select_effective_reference(
        source_timestamp,
        observed_at,
        captured_at,
    )
    status = classify_temporal_status(
        effective_reference_at,
        now=now,
        clock=clock,
        stale_after_seconds=stale_after_seconds,
    )
    return {
        "source_id": source_id,
        "source_timestamp": _datetime_to_iso(source_ts),
        "observed_at": _datetime_to_iso(observed),
        "captured_at": _datetime_to_iso(captured),
        "effective_reference_at": _datetime_to_iso(effective_reference_at),
        "temporal_status": status.as_dict(),
    }


def owner_visible_age_summary(age: TemporalAge) -> str:
    if age.reference_at is None or age.absolute_seconds is None:
        return "unknown"
    if age.is_future:
        return "in the future"
    parts: list[str] = []
    if age.days:
        parts.append(f"{age.days} day{'s' if age.days != 1 else ''}")
    if age.hours:
        parts.append(f"{age.hours} hour{'s' if age.hours != 1 else ''}")
    if age.minutes or not parts:
        parts.append(f"{age.minutes} minute{'s' if age.minutes != 1 else ''}")
    return ", ".join(parts)
