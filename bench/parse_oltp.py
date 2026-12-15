#!/usr/bin/env python3
"""Parse pgbench logs (including 1-second time-series logs) into structured JSON."""

import argparse
import json
import re
import statistics
from pathlib import Path


def parse_summary(text: str) -> dict:
    tps_m = re.search(r"tps\s*=\s*([0-9.]+)\s*\(without initial connection time\)", text)
    if not tps_m:
        tps_m = re.search(r"tps\s*=\s*([0-9.]+)", text)
    lat_avg_m = re.search(r"latency average\s*=\s*([0-9.]+)\s*ms", text)
    lat_std_m = re.search(r"latency stddev\s*=\s*([0-9.]+)\s*ms", text)
    tx_m = re.search(r"number of transactions actually processed:\s*(\d+)", text)

    # Progress lines: progress: 1.0 s, 2450.2 tps, lat 25.123 ms stddev 12.456, 0 failed
    series = []
    for m in re.finditer(
        r"progress:\s*([0-9.]+)\s*s,\s*([0-9.]+)\s*tps,\s*lat\s*([0-9.]+)\s*ms\s*stddev\s*([0-9.]+)",
        text,
    ):
        series.append({
            "sec": float(m.group(1)),
            "tps": float(m.group(2)),
            "lat_ms": float(m.group(3)),
            "stddev_ms": float(m.group(4)),
        })

    tps_vals = [p["tps"] for p in series]
    tps_cv = None
    tps_min = None
    tps_p10 = None
    if len(tps_vals) >= 5:
        mean_v = statistics.mean(tps_vals)
        tps_cv = round(statistics.stdev(tps_vals) / mean_v, 4) if mean_v > 0 else None
        sorted_v = sorted(tps_vals)
        tps_min = round(sorted_v[0], 1)
        tps_p10 = round(sorted_v[int(0.10 * (len(sorted_v) - 1))], 1)

    return {
        "tps": round(float(tps_m.group(1)), 2) if tps_m else None,
        "latency_avg_ms": round(float(lat_avg_m.group(1)), 3) if lat_avg_m else None,
        "latency_stddev_ms": round(float(lat_std_m.group(1)), 3) if lat_std_m else None,
        "transactions": int(tx_m.group(1)) if tx_m else None,
        "series": series,
        "series_tps_cv": tps_cv,
        "series_tps_min": tps_min,
        "series_tps_p10": tps_p10,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--results-dir", default="results")
    args = parser.parse_args()

    base = Path(args.results_dir) / "oltp"
    summary = {}

    for target_dir in sorted(p for p in base.iterdir() if p.is_dir()):
        label = target_dir.name
        entry = {"rw": {}, "ro": {}, "write_stress": {}}
        for log_file in sorted(target_dir.glob("*.log")):
            text = log_file.read_text(encoding="utf-8", errors="replace")
            name = log_file.stem
            if name.startswith("rw_c"):
                clients = int(name.replace("rw_c", ""))
                entry["rw"][str(clients)] = parse_summary(text)
            elif name.startswith("ro_c"):
                clients = int(name.replace("ro_c", ""))
                entry["ro"][str(clients)] = parse_summary(text)
            elif name == "write_stress_150s":
                entry["write_stress"] = parse_summary(text)

        # Parse WAL and bgwriter deltas around write_stress if captured
        before_p = target_dir / "stats_before_write_stress.json"
        after_p = target_dir / "stats_after_write_stress.json"
        if before_p.exists() and after_p.exists():
            try:
                b = json.loads(before_p.read_text(encoding="utf-8"))
                a = json.loads(after_p.read_text(encoding="utf-8"))
                bw, aw = (b.get("wal") or {}), (a.get("wal") or {})
                bb, ab = (b.get("bgwriter") or {}), (a.get("bgwriter") or {})
                wal_delta = {}
                for k in ("wal_records", "wal_fpi", "wal_bytes", "wal_buffers_full"):
                    if k in bw and k in aw and bw[k] is not None and aw[k] is not None:
                        wal_delta[k] = int(aw[k]) - int(bw[k])
                tx_cnt = entry.get("write_stress", {}).get("transactions") or 0
                if tx_cnt > 0 and "wal_bytes" in wal_delta:
                    wal_delta["wal_bytes_per_tx"] = round(wal_delta["wal_bytes"] / tx_cnt, 1)
                bg_delta = {}
                for k in ("checkpoints_timed", "checkpoints_req", "buffers_checkpoint", "buffers_clean", "buffers_backend"):
                    if k in bb and k in ab and bb[k] is not None and ab[k] is not None:
                        bg_delta[k] = int(ab[k]) - int(bb[k])
                entry["write_stress_telemetry"] = {
                    "wal_delta": wal_delta,
                    "bgwriter_delta": bg_delta,
                    "settings": a.get("settings") or {},
                }
            except Exception as exc:
                entry["write_stress_telemetry"] = {"error": str(exc)}

        # Capture init.log elapsed seconds if available
        init_p = target_dir / "init.log"
        if init_p.exists():
            init_txt = init_p.read_text(encoding="utf-8", errors="replace")
            m = re.search(r"done in\s+([0-9.]+)\s+s", init_txt)
            if m:
                entry["init_sec"] = round(float(m.group(1)), 2)

        summary[label] = entry

    out_path = Path(args.results_dir) / "oltp_summary.json"
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
