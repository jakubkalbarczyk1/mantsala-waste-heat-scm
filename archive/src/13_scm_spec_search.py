"""Step 13: specification search scored on pre-RMSPE only (blind to the ATT).
Lag sets (jan5, all11 = config.PRE_LAGS, jul6, premean, premean+3) x covariate subsets (up to 3 of 7) x weights (5/10/20%).
Usage: python src/13_scm_spec_search.py grid all11 jan5 ...   then   python src/13_scm_spec_search.py refine 0 4 80
"""
import sys, itertools, time, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
ARGS=sys.argv[1:]; sys.argv=['x']; sys.path.insert(0,str(__import__('pathlib').Path(__file__).parent))
ns={'__name__':'m'}; exec(compile(open(__import__('pathlib').Path(__file__).with_name('12_scm_covariates.py'),encoding='utf-8').read(),'s12','exec'),ns)
fit, clean, prod, TREATED, S, PRE = ns['fit'], ns['clean'], ns['prod'], ns['TREATED'], ns['S'], ns['PRE']
cov=ns['cov']
extra=prod[prod.year.between(2010,2015)].groupby('price_nid')[['chp','network_km','customers']].mean()
cov=cov.join(extra); ns['cov']=cov
CANDS=['log_supply','network_km','customers','density_mwh_m','chp','purch_share','sh_gas']
LAGSETS={
 'jan5':[('price',[y],'mean') for y in [2011.0,2012.0,2013.0,2014.0,2015.0]],
 'all11':[('price',[y],'mean') for y in ns['PRE_LAGS']],
 'jul6':[('price',[y],'mean') for y in PRE if y%1==0.5],
 'premean':[('price',PRE,'mean')],
 'premean+3':[('price',PRE,'mean')]+[('price',[y],'mean') for y in [2011.0,2013.0,2015.0]],
}
def pool_for(covs): return [d for d in clean if d in cov.index and cov.loc[d,covs].notna().all()] if covs else clean
def run(pool,covs,sp,th=None,V=None):
    k=len(sp)
    if V is None:
        V=[th/len(covs)]*len(covs)+[(1-th)/k]*k if covs else [1/k]*k
    r=fit(TREATED,pool,covs,sp,False,V=V); return r,V
import glob
OUT=str(__import__('config').ARCHIVE_RESULTS)+'/'
t0=time.time()
if ARGS[0]=='grid':
    rows=[]
    for ln in ARGS[1:]:
        sp=LAGSETS[ln]
        for pool_name in ['clean81','complete65']:
            pool=clean if pool_name=='clean81' else pool_for(['log_supply','density_mwh_m','purch_share','sh_gas'])
            r,_=run(pool,[],sp); rows.append(dict(lags=ln,covs='',w=0,n=len(pool),pre=r['pre'],att=r['att'],ratio=r['ratio']))
        for m in (1,2,3):
            for covs in itertools.combinations(CANDS,m):
                covs=list(covs); pool=pool_for(covs)
                for th in (0.05,0.1,0.2):
                    r,_=run(pool,covs,sp,th); rows.append(dict(lags=ln,covs='+'.join(covs),w=th,n=len(pool),pre=r['pre'],att=r['att'],ratio=r['ratio']))
        print(ln,'done',len(rows),round(time.time()-t0),'s',flush=True)
    pd.DataFrame(rows).to_csv(OUT+f"scm_spec_search_grid_{'_'.join(ARGS[1:])}.csv",index=False)
else:
    i,j=int(ARGS[1]),int(ARGS[2])
    G=pd.concat([pd.read_csv(f,keep_default_na=False) for f in glob.glob(OUT+'scm_spec_search_grid_*.csv')])
    G['pre']=G.pre.astype(float)
    top=G.sort_values('pre').drop_duplicates(['lags','covs','n']).head(8).iloc[i:j]
    rng=np.random.default_rng(0); ref=[]
    for _,t in top.iterrows():
        covs=t.covs.split('+') if t.covs else []; sp=LAGSETS[t.lags]
        pool=clean if (not covs and int(t.n)==len(clean)) else pool_for(covs if covs else ['log_supply','density_mwh_m','purch_share','sh_gas'])
        k=len(covs)+len(sp); best=None
        for V in [np.ones(k)/k]+list(rng.dirichlet(np.ones(k),size=int(ARGS[3]) if len(ARGS)>3 else 120)):
            r=fit(TREATED,pool,covs,sp,False,V=V)
            if best is None or r['pre']<best[0]['pre']: best=(r,V)
        r,V=best
        ref.append(dict(lags=t.lags,covs=t.covs,n=len(pool),grid_pre=round(float(t.pre),3),refined_pre=round(r['pre'],3),att=round(r['att'],2),ratio=round(r['ratio'],2),V=';'.join(f'{v:.3f}' for v in V)))
        print(ref[-1],flush=True)
    pd.DataFrame(ref).to_csv(OUT+f'scm_spec_search_refine_{i}_{j}.csv',index=False)
print('elapsed',round(time.time()-t0),'s')
