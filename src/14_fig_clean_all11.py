"""Step 14: main figure: clean-donor SCM (73 screened donors, src/donor_screen.py), all 11 pre-period prices.
Output: outputs/figures/scm_clean_all11.png
"""
import sys, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
sys.argv=['x']; sys.path.insert(0,str(__import__('pathlib').Path(__file__).parent))
ns={'__name__':'m'}; exec(compile(open(__import__('pathlib').Path(__file__).with_name('12_scm_covariates.py'),encoding='utf-8').read(),'s12','exec'),ns)
fit,clean,TREATED,PRE,POST,S=ns['fit'],ns['clean'],ns['TREATED'],ns['PRE'],ns['POST'],ns['S']
# main-spec pool (2026-12-02): screened clean donors from src/donor_screen.py, not step 12's 81-donor pool
import donor_screen as ds
clean=ds.clean_pool(sorted(c for c in S.columns if c!=TREATED),0.10); assert len(clean)==73
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
all11=[('price',[y],'mean') for y in ns['PRE_LAGS']]; jan5=[('price',[y],'mean') for y in [2011.0,2012.0,2013.0,2014.0,2015.0]]
r=fit(TREATED,clean,[],all11,False,V=[1/11]*11); r5=fit(TREATED,clean,[],jan5,False,V=[0.2]*5)
syn=S[TREATED]-r['gaps']; syn5=S[TREATED]-r5['gaps']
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
a.plot(x,syn,color='#d62728',lw=2,ls='--',label=f'Synthetic, all 11 pre-periods (pre-RMSPE {r["pre"]:.2f})')
a.plot(x,syn5,color='#999',lw=1.3,ls=':',label=f'Synthetic, 5 January lags (pre-RMSPE {r5["pre"]:.2f})')
a.axvline(2016,color='#666',ls=':',lw=1); a.text(2016.1,88.5,'waste heat\nintegration',fontsize=8,color='#555',va='bottom')
a.set_title(f'Type III DH price, Mäntsälä vs synthetic ({len(clean)} screened clean donors)',fontsize=11,loc='left')
a.set_ylabel('€/MWh incl. VAT'); a.grid(alpha=.25); a.legend(fontsize=8.5,frameon=False,loc='lower right')
for g in pl: b.plot(x,g,color='#bbb',lw=.7,alpha=.8)
b.plot(x,r['gaps'],color='#d62728',lw=2.2,label=f'Mäntsälä (ATT {r["att"]:+.2f} €/MWh)')
b.plot([],[],color='#bbb',lw=1,label=f'{len(pl)} placebo donors (pre-RMSPE ≤ 5× Mäntsälä)')
b.axhline(0,color='#333',lw=.8); b.axvline(2016,color='#666',ls=':',lw=1)
b.set_title('Gap: actual − synthetic, with in-space placebos',fontsize=11,loc='left')
b.set_ylabel('€/MWh'); b.grid(alpha=.25); b.legend(fontsize=8.5,frameon=False,loc='upper left')
lim=max(abs(np.concatenate([g.values for g in pl]+[r['gaps'].values])).max(),5); b.set_ylim(-lim*1.05,lim*1.05)
for ax in (a,b):
    ax.spines[['top','right']].set_visible(False); ax.set_xlim(x.min(),x.max())
fig.text(0.01,0.005,f'Predictors: all 11 semiannual prices Jul 2010 – Jul 2015, equal V, scpi_pkg weights. Post period Jan 2016 – Jan 2022. Placebo p on post-RMSPE = {p_5x:.2f} (placebos with pre-RMSPE ≤ 5× Mäntsälä), {p_all:.2f} (all placebos).',fontsize=8,color='#555')
fig.tight_layout(rect=(0,0.03,1,1))
fig.savefig(str(__import__('config').FIGURES)+'/scm_clean_all11.png',dpi=170)
print('ok',r['pre'],r['att'],len(pl),p_all,p_5x)
