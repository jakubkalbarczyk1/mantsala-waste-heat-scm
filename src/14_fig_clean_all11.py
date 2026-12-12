"""Step 14: main figure: clean-donor SCM (75 screened donors, src/donor_screen.py), all 11 pre-period prices.
Output: outputs/figures/scm_clean_all11.png (two panels),
        scm_clean_paths.png and scm_clean_gaps.png (the panels as separate paper figures, 16 cm wide)
"""
import sys, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
sys.argv=['x']; sys.path.insert(0,str(__import__('pathlib').Path(__file__).parent))
ns={'__name__':'m'}; exec(compile(open(__import__('pathlib').Path(__file__).with_name('12_scm_covariates.py'),encoding='utf-8').read(),'s12','exec'),ns)
fit,clean,TREATED,PRE,POST,S=ns['fit'],ns['clean'],ns['TREATED'],ns['PRE'],ns['POST'],ns['S']
# main-spec pool (2026-12-02): screened clean donors from src/donor_screen.py, not step 12's 81-donor pool
import donor_screen as ds
clean=ds.clean_pool(sorted(c for c in S.columns if c!=TREATED),0.10); assert len(clean)==75
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
all11=[('price',[y],'mean') for y in ns['PRE_LAGS']]
r=fit(TREATED,clean,[],all11,False,V=[1/11]*11)
syn=S[TREATED]-r['gaps']
pl=[]; ratios=[]
for c in clean:
    q=fit(c,[x for x in clean if x!=c]+[TREATED],[],all11,False,V=[1/11]*11)
    ratios.append((q['pre'],q['post']))
    if q['pre']<=5*r['pre']: pl.append(q['gaps'])
# placebo p-values on post-RMSPE (src/scm_scpi.py): placebos with pre-RMSPE <= 5x Mäntsälä, and all placebos
import scm_scpi as sc
ratios=np.array(ratios); p_5x,p_all,_=sc.placebo_p(r['post'],r['pre'],ratios[:,0],ratios[:,1])
x=S.index
fig,(a,b)=plt.subplots(1,2,figsize=(13,4.8),gridspec_kw=dict(width_ratios=[1.25,1]))
a.plot(x,S[TREATED],color='#111',lw=2.2,label='Mäntsälä')
a.plot(x,syn,color='#d62728',lw=2,ls='--',label=f'Synthetic Mäntsälä (pre-RMSPE {r["pre"]:.2f})')
a.axvline(2016,color='#666',ls=':',lw=1); a.text(2016.1,88.5,'waste heat\nintegration',fontsize=8,color='#555',va='bottom')
# no titles inside the image (2026-12-12): the paper's caption carries them
a.set_ylabel('Type III price, €/MWh incl. VAT'); a.grid(alpha=.25); a.legend(fontsize=8.5,frameon=False,loc='lower right')
for g in pl: b.plot(x,g,color='#bbb',lw=.7,alpha=.8)
b.plot(x,r['gaps'],color='#d62728',lw=2.2,label=f'Mäntsälä (ATT {r["att"]:+.2f} €/MWh)'.replace('-','−'))
b.plot([],[],color='#bbb',lw=1,label=f'{len(pl)} placebo donors (pre-RMSPE ≤ 5× Mäntsälä)')
b.axhline(0,color='#333',lw=.8); b.axvline(2016,color='#666',ls=':',lw=1)
b.set_ylabel('Gap, actual − synthetic (€/MWh)'); b.grid(alpha=.25); b.legend(fontsize=8.5,frameon=False,loc='upper left')
lim=max(abs(np.concatenate([g.values for g in pl]+[r['gaps'].values])).max(),5); b.set_ylim(-lim*1.05,lim*1.05)
for ax in (a,b):
    ax.spines[['top','right']].set_visible(False); ax.set_xlim(x.min(),x.max())
# no footer (2026-12-12): the paper's caption carries the spec and p-values
fig.tight_layout()
fig.savefig(str(__import__('config').FIGURES)+'/scm_clean_all11.png',dpi=170)

# Paper figures (2026-12-12): the two panels as separate images sized for a ~16 cm text width,
# no title, no footer (captions carry them). scm_clean_all11.png above is kept unchanged.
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
