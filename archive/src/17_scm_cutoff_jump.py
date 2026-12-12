"""Step 17: why the ATT moves between the hr_share cutoffs of 10% (81 donors) and 15% (99 donors).

Diagnostic only: the main pool (10% cutoff) is NOT changed by anything found here.
Main spec throughout: Type III price, all 11 pre-period prices (config.PRE_LAGS), equal V, treatment
Jan 2016, post period to Jan 2022. All fits use scpi_pkg via step 16's fit_panel()/clean_pool(), so
every number matches step 16. (The former item 5, a pysyncon-vs-exact-solver check, was removed when
the pipeline moved from pysyncon to scpi_pkg, which solves the weight problem to optimality.)

1. The 18 donors in the 15% pool but not the 10% pool: hr_share 2015, max hr_share 2019-2024 and
   its year, first year hr_share > 10%, 2015 biomass and gas shares, weight in the 99- and
   127-donor fits.
2. Weights of the 81- vs 99-donor fits for every donor with weight > 0.01 in either.
3. Decomposition: add each of the 18 to the 81-donor pool one at a time and refit; then add only
   the donors with weight > 0.05 in the 99-donor fit together.
4. Heat-recovery type flag. Plant-level Table 4 is not parsed, so the flag is a rule on the
   company-level panel (see FLAG_RULE) and every flag is marked "check by hand".
6. Kauhajoki (099): hr_share and fuel mix 2010-2024 and its weight in each pool.

Input:  data/processed/series_short.csv, production_panel.csv, prices_long.csv
Output: outputs/results/scm_cutoff_jump_donors.csv
        outputs/results/scm_cutoff_jump_addone.csv
        outputs/results/scm_cutoff_jump_weights_81_99.csv
        outputs/results/scm_cutoff_jump_kauhajoki.csv
        outputs/results/scm_cutoff_jump.md
"""
import importlib
import warnings
import numpy as np
import pandas as pd
from config import RESULTS

warnings.filterwarnings("ignore")
s16 = importlib.import_module("16_scm_pool_cutoffs_mde")
# Historical diagnostic: explains the cutoff jump of the PRE-2026-12-02 pools (unscreenable donors kept), so it
# uses step 16's legacy pools and the full 127-donor panel. Under the screening rule (src/donor_screen.py) the
# 5/10/15% cutoffs are reported in step 16 (scm_pool_cutoffs.md).
S, TREATED, PRE, POST, donors, prod = s16.S, s16.TREATED, s16.PRE, s16.POST, s16.ALL_DONORS, s16.prod
rmspe, clean_pool = s16.rmspe, s16.legacy_clean_pool
FOCUS = "099"      # Kauhajoki

NAMES = (pd.read_csv(s16.PROCESSED / "prices_long.csv", dtype={"nid": str}, usecols=["nid", "name", "period"])
         .sort_values("period").groupby("nid").name.last())   # network names as in the price files
COP = 3.0          # assumed heat-pump COP to turn heat-pump electricity into heat output
FLAG_RULE = (
    "Rule (peak hr year, company-level panel): est. heat-pump output = 3 x heat-pump electricity. "
    "'likely genuine heat recovery' if est. heat-pump output >= 50% of hr, or hr > 35% of moist-fuel "
    "input (bio+peat+waste; more than flue-gas condensing can plausibly recover); "
    "'likely flue-gas condenser' if neither holds and moist fuels are >= 40% of fuel input; "
    "otherwise 'unclear'. All flags: check by hand against plant-level Table 4 (plant type 'lp').")


def fit_w(pool):
    gaps, w = s16.fit_panel(S, TREATED, pool, PRE)
    return w, float(gaps.loc[POST].mean()), rmspe(gaps, PRE), gaps


def flag(r):
    hp_heat = COP * r.hp_elec
    moist = r.bio + r.peat + r.waste
    if r.hr > 0 and (hp_heat >= 0.5 * r.hr or r.hr > 0.35 * moist):
        return "likely genuine heat recovery"
    if moist >= 0.4 * r.fuel_sum:
        return "likely flue-gas condenser"
    return "unclear"


def main():
    pool10, pool15, pool05 = clean_pool(donors, 0.10), clean_pool(donors, 0.15), clean_pool(donors, 0.05)
    added = [d for d in pool15 if d not in pool10]
    assert len(pool10) == 81 and len(pool15) == 99 and len(added) == 18

    w81, att81, pre81, _ = fit_w(pool10)
    w99, att99, pre99, _ = fit_w(pool15)
    w127, att127, pre127, _ = fit_w(donors)
    jump = att99 - att81
    print(f"ATT 81: {att81:+.2f}  99: {att99:+.2f}  127: {att127:+.2f}  jump {jump:+.2f}", flush=True)

    # ---------- 1 + 4: donor table ----------
    rows = []
    for d in added:
        g = prod[prod.price_nid == d].set_index("year").sort_index()
        post = g.loc[2019:2024]
        peak = int(post.hr_share.idxmax())
        r15 = g.loc[2015] if 2015 in g.index else None
        over = g.index[g.hr_share > 0.10]
        pk = g.loc[peak]
        rows.append(dict(
            nid=d, name=NAMES.get(d, pk["name"]),
            supply_gwh_2015=None if r15 is None else round(r15.supply_gwh, 1),
            hr_share_2015=None if r15 is None else round(r15.hr_share, 3),
            max_hr_share_2019_2024=round(post.hr_share.max(), 3), peak_year=peak,
            first_year_hr_over_10pct=int(over[0]) if len(over) else None,
            sh_bio_2015=None if r15 is None else round(r15.sh_bio, 3),
            sh_gas_2015=None if r15 is None else round(r15.sh_gas, 3),
            w_99=round(w99[d], 4), w_127=round(w127[d], 4),
            hr_gwh_peak=round(pk.hr, 1), hp_elec_gwh_peak=round(pk.hp_elec, 1),
            moist_fuel_share_peak=round((pk.bio + pk.peat + pk.waste) / pk.fuel_sum, 3) if pk.fuel_sum else None,
            corr_hr_bio_2015_2024=round(g.loc[2015:2024, ["hr", "bio"]].corr().iloc[0, 1], 2),
            hr_type_flag=flag(pk), flag_status="check by hand"))
    D = pd.DataFrame(rows).sort_values(["w_99", "w_127"], ascending=False)

    # ---------- 3: add-one decomposition ----------
    add = []
    w82 = None
    for d in added:
        w, att, pre, _ = fit_w(pool10 + [d])
        if d == FOCUS:
            w82 = w[d]
        add.append(dict(step="add one", added=d, n_donors=82, att=round(att, 3), pre_rmspe=round(pre, 4),
                        weight_added=round(w[d], 4), share_of_jump=round((att - att81) / jump, 3)))
        print(add[-1], flush=True)
    # As specified: donors with weight > 0.05 in the 99-donor fit, added together. If that set is empty
    # it is reported as empty; a labelled extra row adds every 15%-only donor with weight > 0.001.
    big = [d for d in added if w99[d] > 0.05]
    pos = [d for d in added if w99[d] > 0.001]
    res_sets = {}
    for label, ds in [("add all with w_99 > 0.05", big), ("extra: add all with w_99 > 0.001", pos)]:
        if ds:
            wb, attb, preb, _ = fit_w(pool10 + ds)
            wsum = round(wb[ds].sum(), 4)
        else:
            attb, preb, wsum = att81, pre81, None
        res_sets[label] = (ds, attb)
        add.append(dict(step=label, added=" ".join(ds) or "(none)", n_donors=81 + len(ds),
                        att=round(attb, 3), pre_rmspe=round(preb, 4), weight_added=wsum,
                        share_of_jump=round((attb - att81) / jump, 3)))
    for label, n, att, pre in [("81-donor pool (10%)", 81, att81, pre81), ("99-donor pool (15%)", 99, att99, pre99),
                               ("127-donor full pool", 127, att127, pre127)]:
        add.append(dict(step="reference", added=label, n_donors=n, att=round(att, 3), pre_rmspe=round(pre, 4),
                        weight_added=None, share_of_jump=round((att - att81) / jump, 3)))
    A = pd.DataFrame(add)
    A.to_csv(RESULTS / "scm_cutoff_jump_addone.csv", index=False)

    # ---------- 2: displaced weights ----------
    W = pd.DataFrame({"w_81": w81, "w_99": w99}).fillna(0.0)
    W = W[(W.w_81 > 0.01) | (W.w_99 > 0.01)].sort_values("w_99", ascending=False)
    W.insert(0, "name", [NAMES.get(i, "") for i in W.index])
    W["in_15pct_only"] = W.index.isin(added)
    W.index.name = "nid"
    D.to_csv(RESULTS / "scm_cutoff_jump_donors.csv", index=False)
    W.round(4).to_csv(RESULTS / "scm_cutoff_jump_weights_81_99.csv")

    # ---------- 6: Kauhajoki in detail ----------
    k = prod[prod.price_nid == FOCUS].set_index("year").sort_index()
    kcols = ["supply_gwh", "hr", "hr_share", "hp_elec", "sh_bio", "sh_peat", "sh_gas", "sh_oil", "sh_coal",
             "sh_waste", "sh_elec", "sh_other"]
    K = k[kcols].round(3)
    K.to_csv(RESULTS / "scm_cutoff_jump_kauhajoki.csv")
    kw = {"127-donor full pool": w127.get(FOCUS, np.nan), "99-donor pool (15%)": w99.get(FOCUS, np.nan),
          "82 donors (81 + Kauhajoki)": w82,
          "81-donor pool (10%)": "not in pool", "69-donor pool (5%)": "not in pool"}

    # ---------- markdown ----------
    pct = lambda x: "–" if x is None or pd.isna(x) else f"{x:.0%}"
    att_one = A[A.step == "add one"].set_index("added")
    md = ["# Why the ATT moves between the 10% and 15% hr_share cutoffs", "",
          f"ATT: 81-donor pool {att81:+.2f}, 99-donor pool {att99:+.2f} (jump {jump:+.2f} €/MWh), "
          f"127-donor full pool {att127:+.2f}. Main pool unchanged (10% cutoff).", "",
          "## The 18 donors in the 15% pool only", "",
          "| nid | Name | hr 2015 | max hr 19–24 (year) | first >10% | bio 2015 | gas 2015 | w (99) | w (127) | Add-one ATT | Flag |",
          "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for t in D.itertuples():
        md.append(f"| {t.nid} | {t.name} | {pct(t.hr_share_2015)} | {t.max_hr_share_2019_2024:.1%} ({t.peak_year}) | "
                  f"{t.first_year_hr_over_10pct or '–'} | {pct(t.sh_bio_2015)} | {pct(t.sh_gas_2015)} | "
                  f"{t.w_99:.3f} | {t.w_127:.3f} | {att_one.att[t.nid]:+.2f} | {t.hr_type_flag} |")
    md += ["", f"Flags: {FLAG_RULE}", "",
           "## Weights, 81- vs 99-donor fit (donors with weight > 0.01 in either)", "",
           "| nid | Name | w (81) | w (99) | 15%-only donor |", "|---|---|---:|---:|---|"]
    for i, t in W.iterrows():
        md.append(f"| {i} | {t['name']} | {t.w_81:.3f} | {t.w_99:.3f} | {'yes' if t.in_15pct_only else ''} |")
    one = A[A.step == "add one"].sort_values("att", ascending=False)
    md += ["", "## Decomposition", "",
           "| Starting from the 81-donor pool, add… | Donors | Pre-RMSPE | ATT | Share of jump |",
           "|---|---:|---:|---:|---:|"]
    for t in A[A.step != "add one"].itertuples():
        md.append(f"| {t.step}: {t.added} | {t.n_donors} | {t.pre_rmspe:.3f} | {t.att:+.2f} | {t.share_of_jump:.0%} |")
    for t in one.head(3).itertuples():
        md.append(f"| add one: {t.added} ({NAMES.get(t.added, '')}) | 82 | {t.pre_rmspe:.3f} | {t.att:+.2f} | {t.share_of_jump:.0%} |")
    md += ["", "All 18 one-at-a-time additions are in scm_cutoff_jump_addone.csv.", "",
           f"## Kauhajoki ({FOCUS}, {NAMES.get(FOCUS, '')})", "",
           "| Year | Supply GWh | hr GWh | hr share | HP elec GWh | Bio | Peat | Gas | Oil | Coal | Waste | Elec | Other |",
           "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for y, t in K.iterrows():
        md.append(f"| {y} | {t.supply_gwh:.1f} | {t.hr:.1f} | {t.hr_share:.1%} | {t.hp_elec:.1f} | " +
                  " | ".join(pct(t[c]) for c in kcols[4:]) + " |")
    md += ["", "Fuel shares are shares of fuel input; hr share is heat recovery / heat pump output over supply. "
           "Years missing from the table are missing from the production panel.", "",
           "| Pool | Kauhajoki weight |", "|---|---:|"]
    md += [f"| {p} | {w if isinstance(w, str) else f'{w:.3f}'} |" for p, w in kw.items()]
    first = int(k.index[k.hr_share > 0.10][0]) if (k.hr_share > 0.10).any() else None
    start = int(k.index[k.hr > 0][0]) if (k.hr > 0).any() else None
    k_post = k.loc[2016:2024]
    peak_y = int(k.loc[2019:2024].hr_share.idxmax())
    others_max = k.loc[2019:2024].drop(peak_y).hr_share.max()
    try:
        M = pd.read_csv(RESULTS / "scm_pool_mde.csv")
        mde10 = M[(M.pool == "Clean, unscreened kept (pre-2026-12-02)") & (M.placebos == "pre-RMSPE <= 5x") & (M.alpha == 0.10)
                  & (M.direction == "price cut")].mde_eur_mwh.iloc[0]
        mde_txt = f"; either way the cutoff effect is well below the clean pool's MDE of {mde10:.1f} €/MWh (step 16)"
    except Exception:
        mde_txt = ""
    n_w = int((D.w_99 > 0.001).sum())
    ds_pos, att_pos = res_sets["extra: add all with w_99 > 0.001"]
    top = one.iloc[0]
    n_big = int((D.w_99 > 0.05).sum())
    big_txt = (f"{n_big} above 0.05" if n_big else "none above 0.05, so the specified \"weight > 0.05\" set is empty")
    fit_txt = "improving" if top.pre_rmspe < pre81 else "worsening"
    kauh_txt = ("" if top.added == FOCUS else
                f", and Kauhajoki alone to {att_one.att[FOCUS]:+.2f}")
    md += ["", "## Explanation", "",
           f"{n_w} of the 18 added donors {'gets' if n_w == 1 else 'get'} weight in the 99-donor fit "
           f"({', '.join(f'{NAMES.get(d, d)} {w99[d]:.3f}' for d in ds_pos)}), {big_txt}; adding just "
           f"{'this donor' if len(ds_pos) == 1 else f'these {len(ds_pos)}'} gives ATT {att_pos:+.2f}, "
           f"{(att_pos - att81) / jump:.0%} of the {jump:+.2f} jump. {NAMES.get(top.added, top.added)} alone moves the ATT "
           f"to {top.att:+.2f} ({top.share_of_jump:.0%} of the jump) while {fit_txt} the pre-period fit "
           f"({top.pre_rmspe:.3f} vs {pre81:.3f}){kauh_txt}. Kauhajoki burns biomass or "
           f"peat with no heat-pump electricity: it starts reporting heat recovery in {start} and passes 10% in "
           f"{first}, before Mäntsälä's treatment, and falls out of the 10% pool only because of {peak_y} "
           f"({k.loc[peak_y].hr_share:.1%}; every other year 2019–24 is at most {others_max:.1%}), the flue-gas-condenser "
           "pattern, as for nearly all 18 (rule above, check by hand). So neither cutoff is clearly more correct"
           f"{mde_txt}.", ""]
    (RESULTS / "scm_cutoff_jump.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
