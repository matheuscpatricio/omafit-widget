import argparse
import json
import statistics
import time
from pathlib import Path

import requests


def _format_markdown_report(results: list[dict]) -> str:
    lines = [
        "| # | Categoria | Steps | Status | Person Hit | Garment Hit | Peak VRAM (MB) | Inference (s) | Total (s) | Wall (s) | Output |",
        "|---|-----------|-------|--------|------------|-------------|----------------|---------------|-----------|----------|--------|",
    ]
    completed_inf = []
    completed_tot = []
    peak_vrams = []
    for idx, row in enumerate(results, start=1):
        timings = row.get("timings") or {}
        inf = timings.get("inference_seconds")
        tot = timings.get("total_seconds")
        vram = timings.get("peak_vram_mb")
        steps = timings.get("num_timesteps") or row.get("input", {}).get("num_timesteps") or "-"
        if row.get("status") == "completed":
            if isinstance(inf, (int, float)):
                completed_inf.append(float(inf))
            if isinstance(tot, (int, float)):
                completed_tot.append(float(tot))
            if isinstance(vram, (int, float)):
                peak_vrams.append(float(vram))
        lines.append(
            f"| {idx} | {row.get('input', {}).get('category', '-')} | {steps} | {row.get('status')} | "
            f"{bool(timings.get('person_prep_cache_hit'))} | {bool(timings.get('garment_prep_cache_hit'))} | "
            f"{vram if vram is not None else '-'} | "
            f"{inf if inf is not None else '-'} | {tot if tot is not None else '-'} | "
            f"{row.get('elapsed_seconds', '-')} | {row.get('result_url') or '-'} |"
        )
    if completed_inf:
        summary = (
            f"**Média inference:** {statistics.mean(completed_inf):.3f}s | "
            f"**Média total worker:** {statistics.mean(completed_tot):.3f}s"
        )
        if peak_vrams:
            summary += f" | **Pico VRAM máx:** {max(peak_vrams):.1f} MB"
        lines.append("")
        lines.append(summary)
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark da API self-hosted do Omafit (antes/depois + QA visual).")
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--token", required=True)
    parser.add_argument("--pairs", required=True, help="JSON com lista de pares para teste.")
    parser.add_argument("--repeat", type=int, default=1, help="Repetições por par (ex.: 2 para medir person/garment prep cache hit).")
    parser.add_argument("--timesteps", default="", help="Lista separada por vírgula para calibrar num_timesteps (ex.: 15,12,10).")
    parser.add_argument("--markdown-out", default="", help="Arquivo opcional para salvar tabela markdown.")
    args = parser.parse_args()

    pairs_path = Path(args.pairs)
    pairs = json.loads(pairs_path.read_text(encoding="utf-8"))
    headers = {"Authorization": f"Bearer {args.token}"}
    step_values = [int(x.strip()) for x in args.timesteps.split(",") if x.strip()] or [None]

    results = []
    for step_override in step_values:
        for _ in range(max(1, args.repeat)):
            for pair in pairs:
                req_payload = dict(pair)
                if step_override is not None:
                    req_payload["num_timesteps"] = step_override
                submit = requests.post(
                    f"{args.base_url.rstrip('/')}/jobs",
                    headers={**headers, "Content-Type": "application/json"},
                    json=req_payload,
                    timeout=60,
                )
                submit.raise_for_status()
                job_id = submit.json()["job_id"]
                started_at = time.time()

                while True:
                    status = requests.get(f"{args.base_url.rstrip('/')}/jobs/{job_id}", headers=headers, timeout=60)
                    status.raise_for_status()
                    payload = status.json()
                    if payload["status"] in {"completed", "failed"}:
                        break
                    time.sleep(2)

                results.append(
                    {
                        "job_id": job_id,
                        "input": req_payload,
                        "status": payload["status"],
                        "result_url": payload.get("result_url"),
                        "timings": payload.get("timings"),
                        "elapsed_seconds": round(time.time() - started_at, 3),
                        "error": payload.get("error"),
                    }
                )

    if args.markdown_out:
        Path(args.markdown_out).write_text(_format_markdown_report(results), encoding="utf-8")

    print(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
