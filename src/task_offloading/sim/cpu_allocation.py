"""Discrete, non-preemptive CPU reservations for concurrent workflow stages."""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True, slots=True)
class Reservation:
    job_id: str
    server_id: str
    slices: int
    finish_s: float


class CpuAllocation:
    """Reserve capacity until the stage's terminal event, including failures."""

    def __init__(self, capacities_hz: dict[str, float], slices: int = 2) -> None:
        if type(slices) is not int or slices < 1:
            raise ValueError("slices must be a positive integer")
        if any(not isfinite(rate) or rate <= 0 for rate in capacities_hz.values()):
            raise ValueError("CPU capacities must be finite and positive")
        self.capacities_hz = capacities_hz.copy()
        self.slices = slices
        self._active: dict[str, Reservation] = {}

    def available(self, server_id: str) -> int:
        if server_id not in self.capacities_hz:
            raise KeyError(server_id)
        return self.slices - sum(
            item.slices for item in self._active.values() if item.server_id == server_id
        )

    def rate_hz(self, server_id: str, slices: int) -> float:
        if type(slices) is not int or not 1 <= slices <= self.slices:
            raise ValueError("invalid CPU slice count")
        return self.capacities_hz[server_id] * slices / self.slices

    def reserve(self, item: Reservation) -> None:
        self.rate_hz(item.server_id, item.slices)
        if not isfinite(item.finish_s) or item.finish_s < 0:
            raise ValueError("invalid reservation finish time")
        if item.job_id in self._active:
            raise ValueError("job already holds a reservation")
        if item.slices > self.available(item.server_id):
            raise ValueError("insufficient CPU capacity")
        self._active[item.job_id] = item

    def cancel(self, job_id: str) -> None:
        self._active.pop(job_id, None)

    def release_completed(self, now_s: float) -> None:
        for item in tuple(self._active.values()):
            if item.finish_s <= now_s:
                self.cancel(item.job_id)
