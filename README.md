# openFDA Pathways Tracker

**Source code repository:** [github.com/aarushnarang02/aarushnarang02-openFDA-Pathways-Tracker](https://github.com/aarushnarang02/aarushnarang02-openFDA-Pathways-Tracker)

---

# Work sample: FDA regulatory data, cleaning, and a policy brief

This folder supports the RTW Institute Data Analyst application. It shows how you can pull **public FDA Drugs@FDA** records through **openFDA**, reduce them to **original approval actions**, chart **NDA, BLA, and ANDA** pathways, and write results for **non specialist readers**.

## What to attach

Submit the combined brief with charts (parent folder):

- `../Work_Sample_Policy_Brief.pdf`

Optionally also zip this whole folder if the posting allows a code appendix.

## Reproduce

```bash
cd Work_Sample_OpenFDA
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export MPLCONFIGDIR="$(pwd)/.mplconfig"
mkdir -p .mplconfig
python run_pipeline.py
```

The first run downloads up to 15,000 application records per pathway prefix (NDA, BLA, ANDA) from openFDA, then caches `data/cleaned_original_approvals.csv`. Later runs reuse the cache. To force a fresh download:

```bash
python run_pipeline.py --refresh-fetch
```

Rebuild the PDF (from this directory):

```bash
pandoc POLICY_BRIEF.md -o ../Work_Sample_Policy_Brief.pdf --resource-path=. -V geometry:margin=1in --pdf-engine=pdflatex
```

## Method in one minute

1. Request Drugs@FDA JSON from `https://api.fda.gov/drug/drugsfda.json` for each prefix.
2. Keep only the **ORIG** submission when status is **AP** or **TA**.
3. Parse `submission_status_date` to a calendar year; **one row per application**.
4. Plot counts by year and pathway; stack innovator (NDA+BLA) versus generic (ANDA).
5. Summarize in plain language, with an explicit **this is not CDER’s official annual report** disclaimer.

## Data snapshot

The checked in `data/cleaned_original_approvals.csv` is a frozen slice from openFDA at the time the sample was built. Refresh if you need numbers current for interview conversations.
