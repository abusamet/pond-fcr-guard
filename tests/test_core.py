# SPDX-License-Identifier: MIT
import json
from datetime import date

from pond_fcr_guard import audit, parse_batches, parse_logs
from pond_fcr_guard.cli import main
from pond_fcr_guard.report import render_csv, render_text

BATCHES = """batch_id,pond,species,stocked_on,stocked_count,initial_avg_weight_g,fingerling_cost_tk,other_cost_tk,target_avg_weight_g,expected_price_tk_per_kg,feed_stock_kg,feed_expiry_on,target_feed_rate_min_pct,target_feed_rate_max_pct
B1,P1,Pangas,2026-09-01,10000,20,60000,40000,800,180,1200,2027-02-01,1.5,3.0
"""
LOGS = """batch_id,date,feed_kg,feed_cost_tk,mortality_count,sample_avg_weight_g,harvest_kg,harvest_count,sale_tk
B1,2026-12-01,4000,240000,50,600,0,0,0
B1,2026-12-28,100,6000,0,700,0,0,0
"""
AS_OF = date(2026, 12, 29)


def run(batches=BATCHES, logs=LOGS, **kw):
    return audit(parse_batches(batches), parse_logs(logs), as_of=AS_OF, **kw)


def test_alive_and_survival():
    b = run()["batches"][0]
    assert b["alive_count"] == 9950
    assert b["survival_pct"] == 99.5


def test_biomass_from_latest_sample():
    assert run()["batches"][0]["biomass_kg"] == 6965.0


def test_fcr():
    # gain = 6965 - 200 = 6765; feed 4100
    assert run()["batches"][0]["fcr"] == round(4100 / 6765, 3)


def test_break_even_and_margin():
    b = run()["batches"][0]
    total = 60000 + 40000 + 246000
    assert b["break_even_tk_per_kg"] == round(total / 6965, 3)
    assert b["margin_tk_per_kg"] > 0


def test_high_fcr_flag_and_at_risk():
    logs = LOGS.replace("4000,240000", "20000,240000")
    b = run(logs=logs)["batches"][0]
    assert "HIGH_FCR" in b["flags"] and b["verdict"] == "AT_RISK"


def test_max_fcr_is_configurable():
    assert "HIGH_FCR" in run(max_fcr=0.5)["batches"][0]["flags"]


def test_mortality_spike():
    logs = LOGS + "B1,2026-12-29,0,0,500,0,0,0,0\n"
    assert "MORTALITY_SPIKE_DAY" in run(logs=logs)["batches"][0]["flags"]


def test_target_reached_harvest_ready():
    logs = LOGS.replace(",700,", ",850,")
    b = run(logs=logs)["batches"][0]
    assert b["verdict"] == "HARVEST_READY" and b["days_to_target"] == 0


def test_adg_and_days_to_target():
    b = run()["batches"][0]
    assert b["adg_g_per_day"] > 0 and b["days_to_target"] > 0
    assert b["projected_target_on"] > "2026-12-29"


def test_feed_expired_flag():
    batches = BATCHES.replace("2027-02-01", "2026-12-01")
    assert "FEED_STOCK_EXPIRED" in run(batches=batches)["batches"][0]["flags"]


def test_loss_at_expected_price():
    batches = BATCHES.replace(",180,", ",10,")
    b = run(batches=batches)["batches"][0]
    assert "LOSS_AT_EXPECTED_PRICE" in b["flags"] and b["verdict"] == "AT_RISK"


def test_future_log_ignored():
    logs = LOGS + "B1,2027-06-01,9999,1,9000,0,0,0,0\n"
    b = run(logs=logs)["batches"][0]
    assert "FUTURE_LOG_IGNORED" in b["flags"] and b["alive_count"] == 9950


def test_unknown_batch_global_flag():
    logs = LOGS + "ZZ,2026-12-01,10,100,0,0,0,0,0\n"
    assert "UNKNOWN_BATCH_IN_LOGS" in run(logs=logs)["summary"]["global_flags"]


def test_harvest_counts_in_gain_and_sale():
    logs = LOGS + "B1,2026-12-29,0,0,0,0,500,800,90000\n"
    b = run(logs=logs)["batches"][0]
    assert b["harvest_kg"] == 500 and b["sale_tk"] == 90000
    assert b["alive_count"] == 9950 - 800


def test_harvest_without_sale_flag():
    logs = LOGS + "B1,2026-12-29,0,0,0,0,500,800,0\n"
    assert "HARVEST_WITHOUT_SALE_RECORD" in run(logs=logs)["batches"][0]["flags"]


def test_missing_feed_cost_flag():
    logs = LOGS.replace("4000,240000", "4000,0").replace("100,6000", "100,0")
    assert "MISSING_FEED_COST" in run(logs=logs)["batches"][0]["flags"]


def test_no_sample_flag():
    logs = "batch_id,date,feed_kg,feed_cost_tk,mortality_count,sample_avg_weight_g,harvest_kg,harvest_count,sale_tk\nB1,2026-12-01,100,6000,10,0,0,0,0\n"
    assert "NO_SAMPLE_WEIGHT" in run(logs=logs)["batches"][0]["flags"]


def test_duplicate_log_flag():
    logs = LOGS + "B1,2026-12-28,100,6000,0,700,0,0,0\n"
    assert "POSSIBLE_DUPLICATE_LOG" in run(logs=logs)["batches"][0]["flags"]


def test_feed_rate_above_target():
    logs = LOGS + "".join(
        f"B1,2026-12-{d},2000,1000,0,0,0,0,0\n" for d in range(23, 30))
    assert "FEED_RATE_ABOVE_TARGET" in run(logs=logs)["batches"][0]["flags"]


def test_empty_inputs():
    r = audit([], [], as_of=AS_OF)
    assert r["summary"]["batches"] == 0 and r["batches"] == []


def test_reports_render():
    r = run()
    assert "B1" in render_text(r) and "ব্যাচ" in render_text(r, lang="bn")
    assert render_csv(r).splitlines()[0].startswith("batch_id")
    json.dumps(r)


def test_cli_strict_exit(tmp_path, capsys):
    b = tmp_path / "b.csv"; b.write_text(BATCHES.replace(",180,", ",10,"))
    l = tmp_path / "l.csv"; l.write_text(LOGS)
    code = main([str(b), str(l), "--as-of", "2026-12-29", "--strict"])
    assert code == 2 and "AT_RISK" in capsys.readouterr().out


def test_cli_json(tmp_path, capsys):
    b = tmp_path / "b.csv"; b.write_text(BATCHES)
    l = tmp_path / "l.csv"; l.write_text(LOGS)
    assert main([str(b), str(l), "--as-of", "2026-12-29", "--format", "json"]) == 0
    assert json.loads(capsys.readouterr().out)["summary"]["batches"] == 1
