# SPDX-License-Identifier: MIT
"""Text and CSV rendering for pond-fcr-guard (English and Bangla headings)."""
from __future__ import annotations

import csv
import io

LABELS = {
    "en": {"title": "Pond FCR Guard report", "as_of": "As of", "batch": "Batch",
           "verdict": "Verdict", "alive": "Alive", "survival": "Survival",
           "biomass": "Biomass kg", "feed": "Feed kg", "fcr": "FCR",
           "break_even": "Break-even Tk/kg", "margin": "Margin Tk/kg",
           "flags": "Flags", "none": "none", "summary": "Summary"},
    "bn": {"title": "পুকুর FCR গার্ড রিপোর্ট", "as_of": "তারিখ", "batch": "ব্যাচ",
           "verdict": "অবস্থা", "alive": "জীবিত", "survival": "বেঁচে থাকা",
           "biomass": "বায়োমাস কেজি", "feed": "খাদ্য কেজি", "fcr": "FCR",
           "break_even": "ব্রেক-ইভেন টাকা/কেজি", "margin": "মার্জিন টাকা/কেজি",
           "flags": "সতর্কতা", "none": "নেই", "summary": "সারসংক্ষেপ"},
}


def _fmt(v, suffix=""):
    return "-" if v is None else f"{v:,.2f}{suffix}"


def render_text(result: dict, lang: str = "en") -> str:
    t = LABELS.get(lang, LABELS["en"])
    s = result["summary"]
    lines = [f"{t['title']} ({t['as_of']}: {s['as_of']})", ""]
    for b in result["batches"]:
        lines.append(
            f"{t['batch']} {b['batch_id']} [{b['pond']}/{b['species']}] "
            f"{t['verdict']}: {b['verdict']}")
        lines.append(
            f"  {t['alive']}: {b['alive_count']:,.0f}  {t['survival']}: "
            f"{_fmt(b['survival_pct'], '%')}  {t['biomass']}: {b['biomass_kg']:,.2f}  "
            f"{t['feed']}: {b['feed_kg']:,.2f}  {t['fcr']}: {_fmt(b['fcr'])}")
        lines.append(
            f"  {t['break_even']}: {_fmt(b['break_even_tk_per_kg'])}  "
            f"{t['margin']}: {_fmt(b['margin_tk_per_kg'])}  "
            f"{t['flags']}: {', '.join(b['flags']) or t['none']}")
    lines += ["", f"{t['summary']}: batches={s['batches']} at_risk={s['at_risk']} "
              f"harvest_ready={s['harvest_ready']} biomass_kg={s['total_biomass_kg']:,.2f} "
              f"feed_kg={s['total_feed_kg']:,.2f} cost_tk={s['total_cost_tk']:,.2f}"]
    if s["global_flags"]:
        lines.append(f"{t['flags']}: {', '.join(s['global_flags'])}")
    return "\n".join(lines) + "\n"


def render_csv(result: dict) -> str:
    buf = io.StringIO()
    fields = ["batch_id", "pond", "species", "verdict", "alive_count", "survival_pct",
              "latest_sample_g", "biomass_kg", "harvest_kg", "feed_kg", "fcr",
              "total_cost_tk", "break_even_tk_per_kg", "margin_tk_per_kg",
              "projected_profit_tk", "sale_tk", "recent_feed_rate_pct",
              "adg_g_per_day", "days_to_target", "projected_target_on",
              "feed_days_left", "flags"]
    writer = csv.DictWriter(buf, fieldnames=fields)
    writer.writeheader()
    for b in result["batches"]:
        row = {k: b.get(k) for k in fields}
        row["flags"] = ";".join(b["flags"])
        writer.writerow(row)
    return buf.getvalue()
