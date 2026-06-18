# Helios — utility-scale PV performance & O&M analytics

A solar **Performance Engineer's** working toolkit, from first principles: model a plant's expected
energy, measure delivered energy against it, account for every lost megawatt-hour, test the plant
against its contractual guarantee, and flag the plants in a fleet that are drifting.

Built to mirror the day-to-day of a utility-scale solar O&M performance role (e.g. SOLV Energy's
Performance Engineer): expected-vs-measured energy, Performance Ratio, loss accounting, acceptance
testing, and fleetwide issue tracking.

## What it computes

- **Expected-energy model** — an NREL **PVWatts**-method model for a ~100 MWdc single-axis-tracker
  plant: plane-of-array irradiance, a cell-temperature derate on the power temperature coefficient,
  a combined DC-loss stack, inverter clipping at the loading ratio, conversion, and availability.
- **Production metrics** — **Performance Ratio** (IEC 61724-1), **specific yield** (kWh/kWp),
  **AC capacity factor**, and **availability**.
- **Energy-loss waterfall** — ideal energy stepped down through temperature, soiling/DC, clipping,
  inverter, and availability losses to delivered AC, each attributed as a share of ideal.
- **Capacity / acceptance test** — an **ASTM E2848**-style measured-vs-model comparison that isolates
  **excusable losses** (grid curtailment, force majeure) and tests the adjusted PR against guarantee.
- **Fleet view** — ranks sibling plants on PR and availability and flags `OK` / `WATCH` /
  `INVESTIGATE` for triage.

## Run

```bash
pip install -r requirements.txt
python helios.py                 # prints the performance summary, loss waterfall, capacity test, fleet
python generate_helios_brief.py  # renders the 3-page performance report to ../assets/briefs/ (needs Edge)
```

`helios.py` prints the model; `generate_helios_brief.py` renders the house-style brief to PDF via
headless Edge.

## Method

Energy follows the **NREL PVWatts** performance model (Dobos, NREL/TP-6A20-62641, 2014). Performance
Ratio and yield follow the **IEC 61724-1** monitoring conventions; the capacity test follows the
**ASTM E2848** expected-versus-measured framework. The open-source **pvlib** library implements the
same model family and is the reference for production work.

## Limitations

- The plant, irradiance profile, and field results are **illustrative**, calibrated to a
  representative US-Southwest single-axis-tracker plant. They are not a specific real asset.
- The model is **monthly and energy-based**, not an hourly time-series simulation; clipping,
  curtailment, and temperature losses are calibrated annual factors, not computed sub-hourly.
- A live plant runs off **metered SCADA**, a **site-specific TMY**, and the **as-built equipment
  list** (module, inverter, tracker, transformer datasheets), none of which this model ingests.
- Degradation is a single annual rate, not a measured module-level curve.

## References

- Dobos, A. *PVWatts Version 5 Manual.* NREL/TP-6A20-62641 (2014).
- IEC 61724-1:2021, *Photovoltaic system performance — Part 1: Monitoring.*
- ASTM E2848-13, *Standard Test Method for Reporting Photovoltaic Non-Concentrator System Performance.*
- Holmgren, Hansen & Mikofski. *pvlib python.* Journal of Open Source Software (2018).
- NREL *System Advisor Model (SAM)* and *National Solar Radiation Database (NSRDB)*, 2025.
- Jordan & Kurtz. *Photovoltaic Degradation Rates — An Analytical Review.* Progress in Photovoltaics (2013).
