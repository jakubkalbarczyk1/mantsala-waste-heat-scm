"""Step 13b: placebo p-values for lag-set specs (all11_81, jan5_81, jul6_81, all11_65km).
Usage: python src/13b_scm_lagset_placebos.py all11_81 jan5_81
"""
import sys, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
ARGS=sys.argv[1:]; sys.argv=['x']; sys.path.insert(0,str(__import__('pathlib').Path(__file__).parent))
ns={'__name__':'m'}; exec(compile(open(__import__('pathlib').Path(__file__).with_name('12_scm_covariates.py'),encoding='utf-8').read(),'s12','exec'),ns)
fit,clean,TREATED,PRE,S,prod=ns['fit'],ns['clean'],ns['TREATED'],ns['PRE'],ns['S'],ns['prod']
cov=ns['cov']
km=prod[prod.year.between(2010,2015)].groupby('price_nid').network_km.mean(); cov['network_km']=km
L={'jan5':[('price',[y],'mean') for y in [2011.0,2012.0,2013.0,2014.0,2015.0]],'all11':[('price',[y],'mean') for y in ns['PRE_LAGS']],'jul6':[('price',[y],'mean') for y in PRE if y%1==0.5]}
specs={'all11_81':(clean,[],'all11',None),'jul6_81':(clean,[],'jul6',None),'jan5_81':(clean,[],'jan5',None),
       'all11_65km':([d for d in clean if d in km.index and pd.notna(km[d])],['network_km'],'all11',0.1)}
rows=[]
for name in ARGS:
    pool,covs,ln,th=specs[name]; sp=L[ln]; k=len(sp)
    V=[th/len(covs)]*len(covs)+[(1-th)/k]*k if covs else [1/k]*k
    r=fit(TREATED,pool,covs,sp,False,V=V)
    pl=[]
    for c in pool:
        q=fit(c,[x for x in pool if x!=c]+[TREATED],covs,sp,False,V=V); pl.append((q['pre'],q['post'],q['ratio']))
    pl=np.array(pl)
    import scm_scpi as sc
    # main statistic (2026-11-09): post-RMSPE among placebos with pre-RMSPE <= 5x treated; the ratio p-values
    # are kept for comparison but are degenerate when placebos fit the pre-period perfectly
    p_post_5,p_post,n_keep=sc.placebo_p(r['post'],r['pre'],pl[:,0],pl[:,1]); keep=sc.placebo_keep(r['pre'],pl[:,0])
    p_ratio=(1+(pl[:,2]>=r['ratio']).sum())/(1+len(pl))
    p_ratio_5=(1+(pl[keep,2]>=r['ratio']).sum())/(1+keep.sum())
    w=pd.Series(r['w'],index=pool).sort_values(ascending=False)
    rows.append(dict(spec=name,n=len(pool),att=round(r['att'],2),pre=round(r['pre'],3),post=round(r['post'],3),ratio=round(r['ratio'],2),
        p_post_rmspe_5x=round(p_post_5,3),n_kept_5x=n_keep,p_post_rmspe=round(p_post,3),p_ratio=round(p_ratio,3),p_ratio_5x=round(p_ratio_5,3),n_perfect_pre=int((pl[:,0]<sc.PRE_TOL).sum()),
        n_donors_w01=int((w>0.01).sum()),top=w.head(4).round(3).to_dict(),median_placebo_pre=round(float(np.median(pl[:,0])),3)))
    print(rows[-1],flush=True)
pd.DataFrame(rows).to_csv(str(__import__('config').ARCHIVE_RESULTS)+f"/scm_lagset_placebo_{'_'.join(ARGS)}.csv",index=False)
