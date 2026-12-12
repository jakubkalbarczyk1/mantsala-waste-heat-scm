"""Step 12b: each covariate alone (5%/20% of V) vs lags only on the same pool, with placebo p-values.
Usage: python src/12b_scm_single_covariates.py log_supply sh_gas ... [--lags all11|jan5]
all11 (default) = config.PRE_LAGS; jan5 = the old January-only lags, for comparison.
"""
import sys, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
sys.path.insert(0,str(__import__('pathlib').Path(__file__).parent))
src=open(__import__('pathlib').Path(__file__).with_name('12_scm_covariates.py'),encoding='utf-8').read(); ARGV=sys.argv[1:]; sys.argv=['x']
LAGTAG='all11'
if '--lags' in ARGV:
    i=ARGV.index('--lags'); LAGTAG=ARGV[i+1]; ARGV=ARGV[:i]+ARGV[i+2:]
ARGS=ARGV
ns={'__name__':'m'}; exec(compile(src,'s12','exec'),ns)
fit, lag_sp, LAGS5, clean, prod, TREATED, S = ns['fit'], ns['lag_sp'], ns['LAGS5'], ns['clean'], ns['prod'], ns['TREATED'], ns['S']
pre_prod=prod[prod.year.between(2010,2015)]
cov=ns['cov'].copy()
sp={'jan5':lag_sp(LAGS5),'all11':lag_sp(ns['PRE_LAGS'])}[LAGTAG]
for c in ARGS:
    if c not in cov.columns:
        cov[c]=pre_prod.groupby('price_nid')[c].mean()
ns['cov']=cov

def run(pool,covs,th,placebo=True):
    k=len(sp); V=[th/len(covs)]*len(covs)+[(1-th)/k]*k if covs else [1/k]*k
    r=fit(TREATED,pool,covs,sp,False,V=V)
    p=None
    if placebo:
        p,_=ns['placebo_p'](pool,covs,sp,False,r,V=V)   # post-RMSPE, 5x pre-fit filter
    return r,p
rows=[]
for c in ARGS:
    pool=[d for d in clean if d in cov.index and pd.notna(cov.loc[d,c])]
    r0,p0=run(pool,[],0)
    rows.append(dict(cov=c,weight='0 (lags only)',n=len(pool),att=round(r0['att'],2),pre=round(r0['pre'],2),p=round(p0,3),synth=None,mantsala=round(cov.loc[TREATED,c],2)))
    for th in [0.05,0.2]:
        r,p=run(pool,[c],th)
        sv=float(cov.reindex(pool)[c].fillna(0).values@r['w'].values)
        rows.append(dict(cov=c,weight=th,n=len(pool),att=round(r['att'],2),pre=round(r['pre'],2),p=round(p,3),synth=round(sv,2),mantsala=round(cov.loc[TREATED,c],2)))
    print(pd.DataFrame(rows[-3:]).to_string(index=False,header=len(rows)==3),flush=True)
pd.DataFrame(rows).to_csv(str(__import__('config').ARCHIVE_RESULTS)+'/scm_covariates_single_'+LAGTAG+'_'+'_'.join(ARGS)+'.csv',index=False)
