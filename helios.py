"""
Helios: a utility-scale PV performance and O&M analytics engine.

What a solar Performance Engineer builds to operate a plant against its contract: an expected-energy
model (the P50 the asset is judged against), the production metrics an owner and lender track
(Performance Ratio, specific yield, capacity factor, availability), an energy-loss waterfall that
accounts for where the sunlight went (temperature, soiling and DC losses, clipping, inverter,
downtime), a capacity / acceptance test that compares measured energy to the model and isolates
excusable losses, and a fleet view that flags the plants drifting below guarantee.

Method follows the NREL PVWatts performance model and the IEC 61724-1 monitoring conventions for
Performance Ratio; the capacity test follows the ASTM E2848 expected-vs-measured framework. The plant
is illustrative, calibrated to a representative ~100 MWdc single-axis-tracker plant in the US
Southwest; real plants run off metered SCADA, a site-specific TMY, and the as-built equipment list.
What is real is the method: the loss accounting, the PR math, the capacity test, and the fleet flags.

Run:  python helios.py   (requires numpy)
"""
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
# Plane-of-array irradiance for a single-axis tracker, US Southwest (kWh/m2/month); ~2,475/yr.
POA = np.array([165, 175, 215, 235, 250, 245, 230, 225, 220, 200, 165, 150.0])
# Monthly average ambient temperature, US Southwest desert (degrees C).
TAMB = np.array([12, 14, 17, 22, 27, 32, 35, 34, 31, 24, 16, 11.0])

A = {
    "name":          "Mesa Verde Solar",  # illustrative
    "dc_mw":         100.0,    # nameplate DC capacity
    "dc_ac_ratio":   1.30,     # inverter loading ratio
    "gamma":         -0.0034,  # power temperature coefficient, /degC (modern mono-PERC)
    "cell_rise":     22.0,     # energy-weighted cell-temp rise over ambient during generation, degC
    "dc_losses":     0.10,     # soiling + mismatch + wiring + LID + nameplate + shading + snow (combined)
    "clip_loss":     0.013,    # inverter clipping at 1.30 ILR (annual energy basis)
    "inv_eff":       0.985,    # inverter conversion efficiency
    "availability":  0.992,    # plant uptime (year-1 modeled)
    "degradation":   0.005,    # annual performance degradation, /yr
    "pr_guarantee":  0.78,     # contractual Performance Ratio guarantee (haircut below P50 model)
    "avail_guar":    0.98,     # contractual availability guarantee
}

# Year-1 measured field results, for the capacity / acceptance test (illustrative SCADA readback).
MEAS = {
    "underperf":   0.018,   # measured energy shortfall vs P50 model (all causes)
    "curtailment": 0.011,   # grid curtailment hours (excusable lost energy, added back)
    "force_maj":   0.003,   # weather/force-majeure outage (excusable)
    "meas_avail":  0.985,   # measured plant availability
}

# Fleet: five sibling plants and their year-to-date performance (illustrative).
FLEET = [
    {"site": "Mesa Verde",  "mw": 100, "pr": None, "avail": 99.2},   # pr filled from the model below
    {"site": "Coral Wash",  "mw": 80,  "pr": 0.812, "avail": 99.4},
    {"site": "Dry Lake",    "mw": 120, "pr": 0.742, "avail": 97.6},
    {"site": "Ocotillo",    "mw": 60,  "pr": 0.781, "avail": 98.9},
    {"site": "Saguaro Flat", "mw": 150, "pr": 0.768, "avail": 99.0},
]


def model(a):
    p_dc = a["dc_mw"] * 1000.0          # kWdc
    p_ac = p_dc / a["dc_ac_ratio"]      # kWac
    tcell = TAMB + a["cell_rise"]
    f_temp = 1 + a["gamma"] * (tcell - 25)

    e_ideal = p_dc * POA                # kWh/month at STC, lossless
    e_temp = e_ideal * f_temp           # after temperature derate
    e_dc = e_temp * (1 - a["dc_losses"])    # after DC-side losses
    e_clip = e_dc * (1 - a["clip_loss"])    # after inverter clipping
    e_inv = e_clip * a["inv_eff"]           # after inverter conversion
    e_ac = e_inv * a["availability"]        # after availability -> delivered AC

    ideal, after_temp = e_ideal.sum(), e_temp.sum()
    after_dc, after_clip = e_dc.sum(), e_clip.sum()
    after_inv, ac = e_inv.sum(), e_ac.sum()

    Yr = POA.sum()                      # reference yield (kWh/m2 over 1 kW/m2 -> equivalent sun-hours)
    Yf = ac / p_dc                      # final yield (kWh/kWp) = specific yield
    pr = Yf / Yr                        # Performance Ratio (IEC 61724-1)
    cf_ac = ac / (p_ac * 8760)          # AC capacity factor

    # Loss waterfall, each step as a fraction of ideal energy
    waterfall = [
        ("Ideal (STC x POA)", ideal, 0.0),
        ("Temperature",       after_temp, (ideal - after_temp) / ideal),
        ("Soiling + DC",      after_dc,   (after_temp - after_dc) / ideal),
        ("Clipping",          after_clip, (after_dc - after_clip) / ideal),
        ("Inverter",          after_inv,  (after_clip - after_inv) / ideal),
        ("Availability",      ac,         (after_inv - ac) / ideal),
    ]

    return dict(p_dc=p_dc, p_ac=p_ac, e_ideal=e_ideal, e_ac=e_ac, monthly_ac=e_ac,
                ideal=ideal, ac=ac, Yr=Yr, Yf=Yf, pr=pr, cf_ac=cf_ac,
                spec_yield=Yf, waterfall=waterfall, f_temp=f_temp)


def capacity_test(a, m, meas):
    """ASTM E2848-style: compare measured energy to the model, isolate excusable losses, test PR."""
    expected = m["ac"]                                  # P50 modeled annual energy
    measured = expected * (1 - meas["underperf"])       # raw measured
    measured_pr = m["pr"] * (measured / expected)
    excusable = meas["curtailment"] + meas["force_maj"]  # grid curtailment + force majeure
    adj_measured = measured / (1 - excusable)           # add back excusable lost energy
    adj_pr = m["pr"] * (adj_measured / expected)
    return dict(expected=expected, measured=measured, measured_pr=measured_pr,
                excusable=excusable, adj_measured=adj_measured, adj_pr=adj_pr,
                pr_pass=adj_pr >= a["pr_guarantee"],
                avail_pass=meas["meas_avail"] >= a["avail_guar"])


def flag(pr, avail):
    if pr is None:
        return "OK"
    if pr < 0.75 or avail < 98.0:
        return "INVESTIGATE"
    if pr < 0.785:
        return "WATCH"
    return "OK"


def fleet_view(a, m, fleet):
    out = []
    for s in fleet:
        pr = m["pr"] if s["pr"] is None else s["pr"]
        out.append(dict(site=s["site"], mw=s["mw"], pr=pr, avail=s["avail"],
                        status=flag(pr, s["avail"])))
    return out


def degradation_curve(a, m, years=5):
    return [(t + 1, m["pr"] * (1 - a["degradation"]) ** t,
             m["ac"] * (1 - a["degradation"]) ** t) for t in range(years)]


if __name__ == "__main__":
    M = model(A)
    CT = capacity_test(A, M, MEAS)
    FV = fleet_view(A, M, FLEET)
    print("== Helios: utility-scale PV performance ==")
    print(f"Plant {A['name']} | {A['dc_mw']:.0f} MWdc / {M['p_ac']/1000:.1f} MWac (ILR {A['dc_ac_ratio']:.2f})")
    print(f"Annual energy {M['ac']/1e6:.1f} GWh | Specific yield {M['spec_yield']:.0f} kWh/kWp")
    print(f"Performance Ratio {M['pr']:.3f} | AC capacity factor {M['cf_ac']:.1%} | Ref yield {M['Yr']:.0f} kWh/m2")
    print("Loss waterfall (% of ideal):")
    for name, energy, loss in M["waterfall"]:
        print(f"  {name:<20} {energy/1e6:7.1f} GWh   -{loss:5.1%}")
    print(f"Capacity test: measured PR {CT['measured_pr']:.3f}, excusable {CT['excusable']:.1%}, "
          f"adjusted PR {CT['adj_pr']:.3f} vs {A['pr_guarantee']:.2f} guarantee -> "
          f"{'PASS' if CT['pr_pass'] else 'FAIL'}")
    print("Fleet:")
    for s in FV:
        print(f"  {s['site']:<14} {s['mw']:>4} MW  PR {s['pr']:.3f}  avail {s['avail']:.1f}%  -> {s['status']}")
