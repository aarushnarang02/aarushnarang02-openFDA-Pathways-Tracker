# Policy style brief for a general audience

**What this is.** A short, plain language summary of a reproducible analysis of public FDA structured data. It is written for readers who need the story behind the chart, not the code.

**Why it could matter for healthcare policy.** Decisions about innovation incentives, competition, and affordability often lean on how many new therapies enter under the innovator track (NDA and BLA) versus how many generic entrants clear the ANDA track. This note shows how those counts move inside one large, transparent slice of Drugs@FDA pulled from openFDA.

**Important limitation.** These numbers are **not** CDER’s official annual counts. They describe **only** applications captured in this download strategy (up to 15000 records requested per pathway prefix, original approval action only). Use them to show transparent methods and judgment, not to quote as federal statistics.

---

## Executive summary

1. In this openFDA slice there are **12,487** original approval actions from **2000** through **2025** after cleaning to one row per application and keeping only the original submission when it is approved or tentatively approved.

2. From **2015** forward, biologic original approvals (BLA) make up about **19%** of innovator track actions (NDA plus BLA) in this slice. That share is a useful talking point for discussions of how much of recent innovator entry is biologic based in public data, with the same sampling caveat.

3. Generic track original actions (ANDA) in this slice total **9,505** over the full window, compared with **2,597** NDA and **385** BLA. The stacked figure makes the year by year balance visible for anyone briefing tradeoffs between new molecular entry and generic entry.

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
| NDA | 513 | 533 |
| BLA | 40 | 136 |
| ANDA | 1,539 | 2,587 |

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
