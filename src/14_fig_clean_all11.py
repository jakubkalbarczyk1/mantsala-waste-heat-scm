"""Step 14: main fit and paper Figs 3-4: clean-donor SCM (75 screened donors, src/donor_screen.py), all 11
pre-period prices, equal V, scpi_pkg simplex weights (src/scm_helpers.py fit_lags).
Output: outputs/figures/scm_clean_paths.png (Fig 3) and scm_clean_gaps.png (Fig 4), 16 cm wide.
(Until 2026-12-12 this step ran step 12's code, which read step 11's output, and also drew a two-panel
version, scm_clean_all11.png; both reproduce at tag history-2026-12.)
"""
import numpy as np, warnings; warnings.filterwarnings('ignore')
import donor_screen as ds
import scm_helpers as h
import scm_scpi as sc
from config import TREATED, PRE_LAGS
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt

S, PRE, POST = h.load_short_panel()
clean = ds.clean_pool(sorted(c for c in S.columns if c != TREATED), 0.10); assert len(clean) == 75
V = [1 / 11] * 11
r = h.fit_lags(S, TREATED, clean, PRE_LAGS, PRE, POST, V=V)
syn = S[TREATED] - r['gaps']
pl = []; ratios = []
for c in clean:
    q = h.fit_lags(S, c, [x for x in clean if x != c] + [TREATED], PRE_LAGS, PRE, POST, V=V)
    ratios.append((q['pre'], q['post']))
    if q['pre'] <= 5 * r['pre']: pl.append(q['gaps'])
# placebo p-values on post-RMSPE (src/scm_scpi.py): placebos with pre-RMSPE <= 5x Mäntsälä, and all placebos
ratios = np.array(ratios); p_5x, p_all, _ = sc.placebo_p(r['post'], r['pre'], ratios[:, 0], ratios[:, 1])
x = S.index
lim = max(abs(np.concatenate([g.values for g in pl] + [r['gaps'].values])).max(), 5)

# Paper figures (2026-12-12): the two panels as separate images sized for a ~16 cm text width,
# no title, no footer (captions carry them).
W_IN, H_IN, FS = 16 / 2.54, 3.4, 9
FIG = str(__import__('config').FIGURES)
with plt.rc_context({'font.size': FS, 'axes.labelsize': FS, 'xtick.labelsize': FS - 0.5,
                     'ytick.labelsize': FS - 0.5, 'legend.fontsize': FS - 0.5}):
    f1, ax = plt.subplots(figsize=(W_IN, H_IN))
    ax.plot(x, S[TREATED], color='#111', lw=1.8, label='Mäntsälä')
    ax.plot(x, syn, color='#d62728', lw=1.6, ls='--', label=f'Synthetic Mäntsälä (pre-RMSPE {r["pre"]:.2f})')
    ax.axvline(2016, color='#666', ls=':', lw=1)
    ax.text(2016.1, 88.5, 'waste heat\nintegration', fontsize=FS - 1, color='#555', va='bottom')
    ax.set_ylabel('Type III price (€/MWh incl. VAT)'); ax.grid(alpha=.25)
    ax.legend(frameon=False, loc='lower right')
    ax.spines[['top', 'right']].set_visible(False); ax.set_xlim(x.min(), x.max())
    f1.tight_layout(); f1.savefig(FIG + '/scm_clean_paths.png', dpi=300); plt.close(f1)

    f2, ax = plt.subplots(figsize=(W_IN, H_IN))
    for g in pl: ax.plot(x, g, color='#bbb', lw=.6, alpha=.8)
    ax.plot(x, r['gaps'], color='#d62728', lw=1.8, label=f'Mäntsälä (ATT {r["att"]:+.2f} €/MWh)'.replace('-', '−'))
    ax.plot([], [], color='#bbb', lw=1, label=f"{len(pl)} placebos (pre-RMSPE ≤ 5× Mäntsälä's)")
    ax.axhline(0, color='#333', lw=.8); ax.axvline(2016, color='#666', ls=':', lw=1)
    ax.text(2016.1, -lim * 0.98, 'waste heat\nintegration', fontsize=FS - 1, color='#555', va='bottom')
    ax.set_ylabel('Gap, actual − synthetic (€/MWh)'); ax.grid(alpha=.25)
    ax.legend(frameon=True, framealpha=0.9, facecolor='white', edgecolor='none', loc='upper left')
    ax.set_ylim(-lim * 1.05, lim * 1.05)
    ax.spines[['top', 'right']].set_visible(False); ax.set_xlim(x.min(), x.max())
    f2.tight_layout(); f2.savefig(FIG + '/scm_clean_gaps.png', dpi=300); plt.close(f2)
print('ok',r['pre'],r['att'],len(pl),p_all,p_5x)
