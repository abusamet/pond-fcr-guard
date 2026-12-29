# SPDX-License-Identifier: MIT
"""Offline pond batch audit: FCR, survival, cost per kg and feed-rate checks.

All thresholds that depend on species or farm practice are supplied by the
farmer in the CSV files or CLI flags. This module never invents a market
price, a feed brand, or a veterinary recommendation.
"""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Dict, Iterable, List, Optional


def _num(value, default=0.0):
    try:
        if value is None or str(value).strip() == "":
            return default
        return float(str(value).replace(",", "").strip())
    except ValueError:
        return default


def _date(value):
    value = (value or "").strip()
    if not value:
        return None
    return date.fromisoformat(value)


@dataclass
class Batch:
    batch_id: str
    pond: str = ""
    species: str = ""
    stocked_on: Optional[date] = None
    stocked_count: float = 0
    initial_avg_weight_g: float = 0
    fingerling_cost_tk: float = 0
    other_cost_tk: float = 0
    target_avg_weight_g: float = 0
    expected_price_tk_per_kg: float = 0
    feed_stock_kg: float = 0
    feed_expiry_on: Optional[date] = None
    target_feed_rate_min_pct: float = 0
    target_feed_rate_max_pct: float = 0


@dataclass
class LogRow:
    batch_id: str
    on: Optional[date] = None
    feed_kg: float = 0
    feed_cost_tk: float = 0
    mortality_count: float = 0
    sample_avg_weight_g: float = 0
    harvest_kg: float = 0
    harvest_count: float = 0
    sale_tk: float = 0


@dataclass
class BatchResult:
    batch_id: str
    pond: str
    species: str
    verdict: str
    flags: List[str] = field(default_factory=list)
    alive_count: float = 0
    survival_pct: Optional[float] = None
    latest_sample_g: Optional[float] = None
    biomass_kg: float = 0
    harvest_kg: float = 0
    feed_kg: float = 0
    fcr: Optional[float] = None
    total_cost_tk: float = 0
    break_even_tk_per_kg: Optional[float] = None
    margin_tk_per_kg: Optional[float] = None
    projected_profit_tk: Optional[float] = None
    sale_tk: float = 0
    recent_feed_rate_pct: Optional[float] = None
    adg_g_per_day: Optional[float] = None
    days_to_target: Optional[float] = None
    projected_target_on: Optional[str] = None
    feed_days_left: Optional[float] = None

    def to_dict(self):
        return {
            "batch_id": self.batch_id, "pond": self.pond, "species": self.species,
            "verdict": self.verdict, "flags": self.flags,
            "alive_count": round(self.alive_count, 2),
            "survival_pct": _r(self.survival_pct),
            "latest_sample_g": _r(self.latest_sample_g),
            "biomass_kg": round(self.biomass_kg, 2),
            "harvest_kg": round(self.harvest_kg, 2),
            "feed_kg": round(self.feed_kg, 2), "fcr": _r(self.fcr),
            "total_cost_tk": round(self.total_cost_tk, 2),
            "break_even_tk_per_kg": _r(self.break_even_tk_per_kg),
            "margin_tk_per_kg": _r(self.margin_tk_per_kg),
            "projected_profit_tk": _r(self.projected_profit_tk),
            "sale_tk": round(self.sale_tk, 2),
            "recent_feed_rate_pct": _r(self.recent_feed_rate_pct),
            "adg_g_per_day": _r(self.adg_g_per_day),
            "days_to_target": _r(self.days_to_target),
            "projected_target_on": self.projected_target_on,
            "feed_days_left": _r(self.feed_days_left),
        }


def _r(v):
    return None if v is None else round(v, 3)


def parse_batches(text: str) -> List[Batch]:
    rows = []
    for r in csv.DictReader(io.StringIO(text)):
        if not (r.get("batch_id") or "").strip():
            continue
        rows.append(Batch(
            batch_id=r["batch_id"].strip(), pond=(r.get("pond") or "").strip(),
            species=(r.get("species") or "").strip(),
            stocked_on=_date(r.get("stocked_on")),
            stocked_count=_num(r.get("stocked_count")),
            initial_avg_weight_g=_num(r.get("initial_avg_weight_g")),
            fingerling_cost_tk=_num(r.get("fingerling_cost_tk")),
            other_cost_tk=_num(r.get("other_cost_tk")),
            target_avg_weight_g=_num(r.get("target_avg_weight_g")),
            expected_price_tk_per_kg=_num(r.get("expected_price_tk_per_kg")),
            feed_stock_kg=_num(r.get("feed_stock_kg")),
            feed_expiry_on=_date(r.get("feed_expiry_on")),
            target_feed_rate_min_pct=_num(r.get("target_feed_rate_min_pct")),
            target_feed_rate_max_pct=_num(r.get("target_feed_rate_max_pct")),
        ))
    return rows


def parse_logs(text: str) -> List[LogRow]:
    rows = []
    for r in csv.DictReader(io.StringIO(text)):
        if not (r.get("batch_id") or "").strip():
            continue
        rows.append(LogRow(
            batch_id=r["batch_id"].strip(), on=_date(r.get("date")),
            feed_kg=_num(r.get("feed_kg")), feed_cost_tk=_num(r.get("feed_cost_tk")),
            mortality_count=_num(r.get("mortality_count")),
            sample_avg_weight_g=_num(r.get("sample_avg_weight_g")),
            harvest_kg=_num(r.get("harvest_kg")),
            harvest_count=_num(r.get("harvest_count")),
            sale_tk=_num(r.get("sale_tk")),
        ))
    return rows


def audit(batches: Iterable[Batch], logs: Iterable[LogRow], as_of: date,
          max_fcr: float = 2.0, mortality_spike_pct: float = 1.0,
          stale_sample_days: int = 21) -> dict:
    batches = list(batches)
    logs = list(logs)
    known = {b.batch_id for b in batches}
    global_flags = []
    if any(l.batch_id not in known for l in logs):
        global_flags.append("UNKNOWN_BATCH_IN_LOGS")
    results = []
    for b in batches:
        rows = sorted([l for l in logs if l.batch_id == b.batch_id and l.on and l.on <= as_of],
                      key=lambda l: l.on)
        flags: List[str] = []
        if any(l.batch_id == b.batch_id and l.on and l.on > as_of for l in logs):
            flags.append("FUTURE_LOG_IGNORED")
        seen = set()
        for l in rows:
            key = (l.on, l.feed_kg, l.mortality_count, l.sample_avg_weight_g)
            if key in seen and (l.feed_kg or l.mortality_count):
                flags.append("POSSIBLE_DUPLICATE_LOG")
                break
            seen.add(key)
        mortality = sum(l.mortality_count for l in rows)
        harvest_count = sum(l.harvest_count for l in rows)
        harvest_kg = sum(l.harvest_kg for l in rows)
        feed_kg = sum(l.feed_kg for l in rows)
        feed_cost = sum(l.feed_cost_tk for l in rows)
        sale = sum(l.sale_tk for l in rows)
        alive = b.stocked_count - mortality - harvest_count
        if alive < 0:
            flags.append("NEGATIVE_ALIVE_COUNT")
            alive = 0
        samples = [(l.on, l.sample_avg_weight_g) for l in rows if l.sample_avg_weight_g > 0]
        latest_sample = samples[-1][1] if samples else (b.initial_avg_weight_g or None)
        if samples and len(samples) > 1 and samples[-1][1] < samples[-2][1]:
            flags.append("SAMPLE_WEIGHT_DROP")
        if not samples:
            flags.append("NO_SAMPLE_WEIGHT")
        elif (as_of - samples[-1][0]).days > stale_sample_days:
            flags.append("STALE_SAMPLE")
        biomass = alive * (latest_sample or 0) / 1000.0
        initial_biomass = b.stocked_count * b.initial_avg_weight_g / 1000.0
        gain = biomass + harvest_kg - initial_biomass
        fcr = feed_kg / gain if gain > 0 and feed_kg > 0 else None
        if fcr is not None and fcr > max_fcr:
            flags.append("HIGH_FCR")
        if feed_kg > 0 and feed_cost <= 0:
            flags.append("MISSING_FEED_COST")
        total_cost = b.fingerling_cost_tk + b.other_cost_tk + feed_cost
        produced = biomass + harvest_kg
        break_even = total_cost / produced if produced > 0 else None
        margin = (b.expected_price_tk_per_kg - break_even
                  if break_even is not None and b.expected_price_tk_per_kg > 0 else None)
        if margin is not None and margin < 0:
            flags.append("LOSS_AT_EXPECTED_PRICE")
        projected = (b.expected_price_tk_per_kg * produced - total_cost
                     if b.expected_price_tk_per_kg > 0 else None)
        spike_limit = b.stocked_count * mortality_spike_pct / 100.0
        if spike_limit > 0 and any(l.mortality_count > spike_limit for l in rows):
            flags.append("MORTALITY_SPIKE_DAY")
        window_start = as_of - timedelta(days=6)
        recent = [l for l in rows if l.on >= window_start]
        recent_feed = sum(l.feed_kg for l in recent)
        feed_rate = None
        if biomass > 0 and recent:
            feed_rate = (recent_feed / 7.0) / biomass * 100.0
            if b.target_feed_rate_max_pct > 0 and feed_rate > b.target_feed_rate_max_pct:
                flags.append("FEED_RATE_ABOVE_TARGET")
            if b.target_feed_rate_min_pct > 0 and feed_rate < b.target_feed_rate_min_pct:
                flags.append("FEED_RATE_BELOW_TARGET")
        feed_days = None
        if recent_feed > 0 and b.feed_stock_kg > 0:
            feed_days = b.feed_stock_kg / (recent_feed / 7.0)
        if b.feed_stock_kg > 0 and b.feed_expiry_on:
            if b.feed_expiry_on < as_of:
                flags.append("FEED_STOCK_EXPIRED")
            elif (b.feed_expiry_on - as_of).days <= 7:
                flags.append("FEED_EXPIRING_SOON")
            if feed_days is not None and b.feed_expiry_on < as_of + timedelta(days=feed_days):
                flags.append("FEED_EXPIRES_BEFORE_STOCK_ENDS")
        adg = None
        points = []
        if b.stocked_on and b.initial_avg_weight_g > 0:
            points.append((b.stocked_on, b.initial_avg_weight_g))
        points.extend(samples)
        if len(points) >= 2 and (points[-1][0] - points[0][0]).days > 0:
            adg = (points[-1][1] - points[0][1]) / (points[-1][0] - points[0][0]).days
        days_to_target = None
        projected_on = None
        target_reached = bool(b.target_avg_weight_g > 0 and latest_sample
                              and latest_sample >= b.target_avg_weight_g)
        if target_reached:
            flags.append("TARGET_WEIGHT_REACHED")
            days_to_target = 0.0
            projected_on = as_of.isoformat()
        elif adg and adg > 0 and b.target_avg_weight_g > 0 and latest_sample:
            days_to_target = (b.target_avg_weight_g - latest_sample) / adg
            projected_on = (as_of + timedelta(days=round(days_to_target))).isoformat()
        if harvest_kg > 0 and sale <= 0:
            flags.append("HARVEST_WITHOUT_SALE_RECORD")
        at_risk = {"HIGH_FCR", "MORTALITY_SPIKE_DAY", "LOSS_AT_EXPECTED_PRICE",
                   "NEGATIVE_ALIVE_COUNT", "FEED_STOCK_EXPIRED"}
        if target_reached and not (set(flags) & at_risk):
            verdict = "HARVEST_READY"
        elif set(flags) & at_risk:
            verdict = "AT_RISK"
        elif flags:
            verdict = "WATCH"
        else:
            verdict = "OK"
        results.append(BatchResult(
            batch_id=b.batch_id, pond=b.pond, species=b.species, verdict=verdict,
            flags=sorted(set(flags)), alive_count=alive,
            survival_pct=((b.stocked_count - mortality) / b.stocked_count * 100.0
                          if b.stocked_count > 0 else None),
            latest_sample_g=latest_sample, biomass_kg=biomass, harvest_kg=harvest_kg,
            feed_kg=feed_kg, fcr=fcr, total_cost_tk=total_cost,
            break_even_tk_per_kg=break_even, margin_tk_per_kg=margin,
            projected_profit_tk=projected, sale_tk=sale,
            recent_feed_rate_pct=feed_rate, adg_g_per_day=adg,
            days_to_target=days_to_target, projected_target_on=projected_on,
            feed_days_left=feed_days,
        ))
    summary = {
        "as_of": as_of.isoformat(), "batches": len(results),
        "at_risk": sum(1 for r in results if r.verdict == "AT_RISK"),
        "harvest_ready": sum(1 for r in results if r.verdict == "HARVEST_READY"),
        "total_biomass_kg": round(sum(r.biomass_kg for r in results), 2),
        "total_feed_kg": round(sum(r.feed_kg for r in results), 2),
        "total_cost_tk": round(sum(r.total_cost_tk for r in results), 2),
        "global_flags": global_flags,
    }
    return {"summary": summary, "batches": [r.to_dict() for r in results]}
