<p align="center">
  <img src="assets/logo.png" alt="BuildMinAI logo" width="140">
</p>

<h1 align="center">BuildMinAI</h1>

<p align="center">
  Estimating, billing, site control, materials, QA/QC and design tools for civil engineers, in one web app.<br>
  Every calculation prints as an A4 report with signature blocks.
</p>

<p align="center">
  <a href="https://buildmin.streamlit.app"><img src="https://static.streamlit.io/badges/streamlit_badge_black_white.svg" alt="Open in Streamlit"></a>
</p>

---

## What it does

BuildMinAI follows the construction chain from the tender to the final bill. It currently has **30 working tools**, grouped by stage:

**Estimate and tender**
- Rate analysis builder: labour, material, equipment, overheads, profit and VAT
- Bid comparison: rate-wise comparison, ranking and missing rates

**Billing and cost control**
- BOQ reconciliation: BOQ quantities against executed site work
- IPC / running bill: payment certificate with retention, advance and tax
- Measurement book: L x B x D entries with deductions and abstracts
- Variation orders: additions and omissions against the contract limit
- BOQ version comparison: differences in quantity, rate and value
- Price adjustment: index-based escalation for each billing period

**Site control**
- Daily progress report: work done, labour, plant and materials
- S-curve and look-ahead: planned against actual progress and SPI
- CPM scheduler: critical path, float and Gantt chart
- Site registers: RFI, submittal, NCR and inspection requests
- Delay and EOT: concurrent delay and extension of time
- Photo log: GPS and date read from photos, printable sheet

**Materials and store**
- Cement and steel reconciliation: theoretical against actual consumption
- Material approval register: submittals with overdue alerts
- Material price tracker: landed rates, spikes and escalation
- Equipment hire rates: dry and wet hourly cost, breakeven and standby

**Quality (QA/QC)**
- Concrete cube strength: IS 456 acceptance and early-age check
- Field density and compaction: sand replacement and core cutter tests

**Structural design**
- RCC beam, slab, column and footing: IS 456 limit state design
- Bar bending schedule: from an uploaded file or read from a drawing with AI
- Concrete mix design: IS 10262 proportioning and moisture correction
- Retaining wall: overturning, sliding, bearing and stem steel
- Seismic base shear: IS 1893 and NBC 105 storey forces
- Culvert hydraulics: rational method and Manning sizing

**Road and survey**
- Road curve and chainage: curve elements, PC/PT, deflection angles
- Vertical curve and superelevation: parabolic curves, sight distance and runoff
- Earthwork volume: cut and fill by average end area

**Data and templates**
- Template store: formula-ready Excel and printable packs

**Coming next:** coordinate conversion (WGS84, UTM, Nepal MUTM), CSV to DXF/KML, BIM execution plan, IFC viewer, BOQ OCR, and a financial manager for cashflow, subcontractor payments, retention and budget.

## Try it online

Open the live app: **https://buildmind.streamlit.app/**

No installation is needed. Without an account the app runs in guest mode: every tool works, but saving projects is switched off.

## Run it on your own computer

You need Python 3.10 or newer.

```bash
git clone https://github.com/bbk-lab/buildmin.git
cd buildmin

python -m venv venv
# Windows:        venv\Scripts\activate
# macOS / Linux:  source venv/bin/activate

pip install -r requirements.txt
streamlit run Home.py
```

The app opens in your browser at `http://localhost:8501`.

## Optional settings

### Login and saving (Supabase)

To let users sign in and save their work to projects, create a free [Supabase](https://supabase.com) project with `projects` and `saved_items` tables, then create the file `.streamlit/secrets.toml`:

```toml
SUPABASE_URL = "https://your-project.supabase.co"
SUPABASE_KEY = "your-supabase-anon-key"
```

This file holds private keys, so it is listed in `.gitignore` and must never be pushed to GitHub. On Streamlit Community Cloud, paste the same lines into the app's **Settings → Secrets** box instead.

### AI drawing reader

The Bar Bending Schedule page can read a plan drawing (PDF or image) with Claude and draft a schedule from it. Each user enters their own Anthropic API key on that page.

## Project structure

```
Home.py            entry point and home page
pages/             one file per tool; Streamlit builds the sidebar from these
core/              shared code: calculations, UI and branding, login, saving
  registry.py      list of every stage and tool shown on the home page
assets/            logo and favicon
tests/             tests for the calculators and templates (run with pytest)
tools/             developer scripts for styling and debugging
requirements.txt   Python packages the app needs
```

### Adding a new tool

1. Add the tool to `core/registry.py` with its page path, for example `pages/34_My_Tool.py`.
2. Create that file under `pages/`. The tool switches from "Soon" to live automatically once the file exists.

The file name must match the registry **exactly, including capital letters**. Windows and macOS ignore letter case, but the Linux servers that host the app do not.

## Built with

[Streamlit](https://streamlit.io) · pandas · openpyxl · python-docx · pdfplumber · pyproj · ezdxf · Supabase · Anthropic API

## Disclaimer

BuildMinAI is an aid for engineers. Check every result against the relevant codes and the project specification, and have calculations reviewed by a qualified engineer before they are used for construction.

## Author

Built by [bbk-lab](https://github.com/bbk-lab). Suggestions and bug reports are welcome through [Issues](https://github.com/bbk-lab/buildmin/issues).
