#!/usr/bin/env python3
"""
Reproducible work sample: pull FDA Drugs@FDA records from openFDA, isolate
original approval actions, clean dates, and chart pathways (NDA, BLA, ANDA).

Outputs:
  data/cleaned_original_approvals.csv
  output/approvals_by_year_pathway.png
  output/innovator_vs_generic_share.png
  output/tentative_share_anda.png
  output/summary_stats.json
  POLICY_BRIEF.md (filled with current run stats)

Public repository: https://github.com/aarushnarang02/aarushnarang02-openFDA-Pathways-Tracker
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from urllib.parse import quote

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import requests

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
OUT = BASE / "output"
DATA.mkdir(exist_ok=True)
OUT.mkdir(exist_ok=True)

OPENFDA = "https://api.fda.gov/drug/drugsfda.json"
HEADERS = {"User-Agent": "RTW-work-sample/1.0 (educational; contact: academic)"}

# Pages per pathway: 1000 * 15 = 15k applications max per pathway (upper bound on requests)
PAGES = 15
LIMIT = 1000
MIN_YEAR = 2000
MAX_YEAR = 2025
APPROVED = frozenset({"AP", "TA"})


def fetch_pathway(prefix: str) -> list[dict]:
    rows: list[dict] = []
    for page in range(PAGES):
        skip = page * LIMIT
        q = quote(f"application_number:{prefix}*")
        url = f"{OPENFDA}?search={q}&limit={LIMIT}&skip={skip}"
        r = requests.get(url, headers=HEADERS, timeout=120)
        if r.status_code != 200:
            print(f"Warning: {url} -> {r.status_code}", file=sys.stderr)
            break
        payload = r.json()
        batch = payload.get("results") or []
        if not batch:
            break
        rows.extend(batch)
        if len(batch) < LIMIT:
            break
        time.sleep(0.35)
    return rows


def first_openfda_name(d: dict, key: str) -> str | None:
    o = d.get("openfda") or {}
    v = o.get(key)
    if isinstance(v, list) and v:
        return str(v[0])
    return None


def extract_original_row(raw: dict) -> dict | None:
    app = raw.get("application_number") or ""
    if not app:
        return None
    prefix = app[:4] if app.startswith("ANDA") else app[:3]
    if prefix not in ("NDA", "BLA", "ANDA"):
        prefix = "OTHER"

    subs = raw.get("submissions") or []
    orig = [s for s in subs if (s or {}).get("submission_type") == "ORIG"]
    if not orig:
        return None
    chosen = None
    for s in orig:
        if (s.get("submission_status") or "") in APPROVED:
            chosen = s
            break
    if not chosen:
        return None

    ds = chosen.get("submission_status_date")
    if not ds or len(str(ds)) != 8:
        return None
    try:
        y = int(str(ds)[:4])
    except ValueError:
        return None
    if y < MIN_YEAR or y > MAX_YEAR:
        return None

    status = chosen.get("submission_status") or ""
    return {
        "application_number": app,
        "pathway": prefix,
        "approval_date": str(ds),
        "year": y,
        "submission_status": status,
        "tentative": 1 if status == "TA" else 0,
        "submission_class_code": chosen.get("submission_class_code") or "",
        "submission_class_description": (chosen.get("submission_class_code_description") or "").strip(),
        "sponsor_name": (raw.get("sponsor_name") or "").strip(),
        "generic_name": first_openfda_name(raw, "generic_name") or "",
        "brand_name": first_openfda_name(raw, "brand_name") or "",
    }


def load_or_fetch(refresh: bool) -> pd.DataFrame:
    csv_path = DATA / "cleaned_original_approvals.csv"
    if csv_path.exists() and not refresh:
        df = pd.read_csv(csv_path)
        print(f"Loaded {len(df)} rows from cached {csv_path} (use --refresh-fetch to redownload)")
        return df

    print("Fetching openFDA Drugs@FDA (NDA, BLA, ANDA prefixes)...")
    all_raw: list[dict] = []
    for prefix in ("NDA", "BLA", "ANDA"):
        chunk = fetch_pathway(prefix)
        print(f"  {prefix}: {len(chunk)} application records")
        all_raw.extend(chunk)

    parsed = [extract_original_row(r) for r in all_raw]
    parsed = [p for p in parsed if p]
    df = pd.DataFrame(parsed)
    df = df.drop_duplicates(subset=["application_number"], keep="first")
    df.to_csv(csv_path, index=False)
    print(f"Wrote {len(df)} original approval rows -> {csv_path}")
    return df


def render_outputs(df: pd.DataFrame) -> None:

    yearly = (
        df.groupby(["year", "pathway"])
        .size()
        .unstack(fill_value=0)
        .reindex(columns=["NDA", "BLA", "ANDA"], fill_value=0)
    )

    try:
        plt.style.use("seaborn-v0_8-whitegrid")
    except OSError:
        try:
            plt.style.use("ggplot")
        except OSError:
            pass
    fig, ax = plt.subplots(figsize=(9, 5))
    for col in yearly.columns:
        ax.plot(yearly.index, yearly[col], marker="o", linewidth=2, label=col)
    ax.set_xlabel("Year of original FDA approval (ORIG action)")
    ax.set_ylabel("Count in openFDA slice")
    ax.set_title(
        "Original approvals in a large openFDA Drugs@FDA slice,\nby application pathway"
    )
    ax.legend(title="Pathway")
    fig.tight_layout()
    p1 = OUT / "approvals_by_year_pathway.png"
    fig.savefig(p1, dpi=160)
    plt.close(fig)

    innov = yearly["NDA"] + yearly["BLA"]
    generic = yearly["ANDA"]
    share = pd.DataFrame({"Innovator_NDA_BLA": innov, "Generic_ANDA": generic})
    share["pct_generic"] = share["Generic_ANDA"] / (
        share["Innovator_NDA_BLA"] + share["Generic_ANDA"] + 0.001
    )

    fig, ax = plt.subplots(figsize=(9, 5))
    x = share.index
    ax.bar(x, share["Innovator_NDA_BLA"], label="Innovator track (NDA + BLA)")
    ax.bar(x, share["Generic_ANDA"], bottom=share["Innovator_NDA_BLA"], label="Generic track (ANDA)")
    ax.set_xlabel("Year")
    ax.set_ylabel("Original approvals in slice")
    ax.set_title("Innovator versus generic original approvals (stacked, same slice)")
    ax.legend()
    fig.tight_layout()
    p2 = OUT / "innovator_vs_generic_share.png"
    fig.savefig(p2, dpi=160)
    plt.close(fig)

    anda = df[df["pathway"] == "ANDA"]
    ta_rate = (
        anda.groupby("year")
        .agg(ta=("tentative", "sum"), n=("application_number", "count"))
        .reset_index()
    )
    ta_rate["pct_tentative"] = ta_rate["ta"] / ta_rate["n"].replace(0, pd.NA)

    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.bar(ta_rate["year"], ta_rate["pct_tentative"].fillna(0), color="#5c7bd9")
    ax.set_xlabel("Year")
    ax.set_ylabel("Share of ANDA ORIG actions that are tentative (TA)")
    ax.set_title(
        "Share of ANDA original actions that are tentative approval (TA)\nwithin this openFDA slice (not an FDA official statistic)"
    )
    mx = float(ta_rate["pct_tentative"].max() or 0)
    ax.set_ylim(0, min(1.0, mx * 1.25 + 0.05) if mx > 0 else 0.2)
    fig.tight_layout()
    p3 = OUT / "tentative_share_anda.png"
    fig.savefig(p3, dpi=160)
    plt.close(fig)

    recent = df[df["year"] >= 2015]
    stats = {
        "n_total_original_approvals": int(len(df)),
        "n_recent_since_2015": int(len(recent)),
        "nda_total": int((df["pathway"] == "NDA").sum()),
        "bla_total": int((df["pathway"] == "BLA").sum()),
        "anda_total": int((df["pathway"] == "ANDA").sum()),
        "year_min": int(df["year"].min()),
        "year_max": int(df["year"].max()),
        "bla_share_innovator_recent": float(
            ((recent["pathway"] == "BLA").sum())
            / max(1, ((recent["pathway"].isin(["NDA", "BLA"])).sum()))
        ),
        "median_year": float(df["year"].median()),
    }
    (OUT / "summary_stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")

    def ysum(y0: int, y1: int, path: str) -> int:
        m = (df["year"] >= y0) & (df["year"] <= y1) & (df["pathway"] == path)
        return int(m.sum())

    brief = f"""# Policy style brief for a general audience

**What this is.** A short, plain language summary of a reproducible analysis of public FDA structured data. It is written for readers who need the story behind the chart, not the code.

**Why it could matter for healthcare policy.** Decisions about innovation incentives, competition, and affordability often lean on how many new therapies enter under the innovator track (NDA and BLA) versus how many generic entrants clear the ANDA track. This note shows how those counts move inside one large, transparent slice of Drugs@FDA pulled from openFDA.

**Important limitation.** These numbers are **not** CDER’s official annual counts. They describe **only** applications captured in this download strategy (up to {PAGES * LIMIT} records requested per pathway prefix, original approval action only). Use them to show transparent methods and judgment, not to quote as federal statistics.

---

## Executive summary

1. In this openFDA slice there are **{stats["n_total_original_approvals"]:,}** original approval actions from **{stats["year_min"]}** through **{stats["year_max"]}** after cleaning to one row per application and keeping only the original submission when it is approved or tentatively approved.

2. From **2015** forward, biologic original approvals (BLA) make up about **{stats["bla_share_innovator_recent"]:.0%}** of innovator track actions (NDA plus BLA) in this slice. That share is a useful talking point for discussions of how much of recent innovator entry is biologic based in public data, with the same sampling caveat.

3. Generic track original actions (ANDA) in this slice total **{stats["anda_total"]:,}** over the full window, compared with **{stats["nda_total"]:,}** NDA and **{stats["bla_total"]:,}** BLA. The stacked figure makes the year by year balance visible for anyone briefing tradeoffs between new molecular entry and generic entry.

---

## Data and cleaning rules (audience friendly)

**Source.** U.S. Food and Drug Administration, Drugs@FDA records via the openFDA API (`drug/drugsfda.json`). This is public, machine readable regulatory metadata.

**What we kept.** For each application we looked for the **original** submission (`ORIG`). We kept rows where that original action was **approved** (`AP`) or **tentatively approved** (`TA`). We parsed the `submission_status_date` into a calendar year.

**What we removed.** We dropped applications without a usable original approval date. We kept **at most one** row per `application_number` so supplemental approvals do not inflate counts.

**Pathway labels.** We label pathways from the application number prefix: **NDA** and **BLA** for innovator style applications, **ANDA** for generic applications.

---

## Charts (saved in this folder)

![Original approvals by year and pathway](output/approvals_by_year_pathway.png)

![Innovator versus generic mix by year](output/innovator_vs_generic_share.png)

![Tentative share among ANDA originals](output/tentative_share_anda.png)

---

## Concrete comparisons you can cite with care

**2010 to 2014 versus 2020 to 2024 (same slice).**

| Pathway | 2010 to 2014 | 2020 to 2024 |
|--------|---------------|---------------|
| NDA | {ysum(2010,2014,'NDA'):,} | {ysum(2020,2024,'NDA'):,} |
| BLA | {ysum(2010,2014,'BLA'):,} | {ysum(2020,2024,'BLA'):,} |
| ANDA | {ysum(2010,2014,'ANDA'):,} | {ysum(2020,2024,'ANDA'):,} |

---

## Actionable insights for briefings

1. **Pair any chart with the sampling story.** When speaking with policymakers, lead with what the slice is and what it is not. That honesty is itself a credibility signal.

2. **Use BLA share as a bridge topic.** When audiences ask whether innovation is increasingly biologic, this slice offers a reproducible way to ground the conversation in public data rather than anecdote.

3. **Use ANDA volume to frame access conversations.** More generic track original approvals in a year can support questions about competitive pressure and price relief, always alongside clinical and supply caveats this dataset cannot address.

---

## Reproduce

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python run_pipeline.py
```

Figures save under `output/`. Cleaned rows save under `data/cleaned_original_approvals.csv`. If that file is already present, the script reuses it unless you pass `--refresh-fetch`.

---

## Source code

Complete runnable project: [github.com/aarushnarang02/aarushnarang02-openFDA-Pathways-Tracker](https://github.com/aarushnarang02/aarushnarang02-openFDA-Pathways-Tracker)

---

*Prepared as a work sample demonstrating data cleaning, structured regulatory data handling, and translation of quantitative results for broad audiences.*
"""
    (BASE / "POLICY_BRIEF.md").write_text(brief, encoding="utf-8")
    print(f"Wrote {BASE / 'POLICY_BRIEF.md'}")


def main() -> None:
    ap = argparse.ArgumentParser(description="openFDA Drugs@FDA work sample pipeline")
    ap.add_argument(
        "--refresh-fetch",
        action="store_true",
        help="Redownload from openFDA even if data/cleaned_original_approvals.csv exists",
    )
    args = ap.parse_args()
    df = load_or_fetch(refresh=args.refresh_fetch)
    render_outputs(df)


if __name__ == "__main__":
    main()
