"""Energy-error, central H-1 and energy-per-hydrogen checks for the diagnostics-only replay.

Usage: python3 -I encheck.py BASELINE_RUN_DIR ENERGY_RUN_DIR [NORMALIZED_JSON]
"""
import os
import sys
def load(p):
    f=open(os.path.expanduser(p)).read().splitlines(); h=f[5].split(); return h,[dict(zip(h,l.split())) for l in f[6:] if l.strip()]
hb,b=load(sys.argv[1]+'/LOGS/history.data'); he,e=load(sys.argv[2]+'/LOGS/history.data')
print('rows',len(b),len(e),'shared cols',len(hb),'missing',[k for k in hb if k not in he],'diff',sum(b[i][k]!=e[i][k] for i in range(min(len(b),len(e))) for k in hb if k in he))
F=lambda x,k: float(x[k]); ls=3.828e33; yr=3.15576e7
for m in (1.2,2,5,8.6,10,16,20,30,40,42,43,50,60,80,100):
    x=next((x for x in e if F(x,'star_mass')>=m),e[-1]); dt=10**F(x,'log_dt')*yr
    print(f"M={F(x,'star_mass'):.2f} Eerr/(L dt)={F(x,'error_in_energy_conservation')/(F(x,'s05_L_intrinsic_lsun')*ls*dt):+.2e} maxsofar={F(x,'s05_max_rel_E_err_Ldt'):.2e} log_rel_run={F(x,'log_rel_run_E_err'):.2f} cumErr={F(x,'s05_run_E_err_erg'):+.3e}")
Lt=sum((F(e[i],'s05_L_intrinsic_lsun')+F(e[i-1],'s05_L_intrinsic_lsun'))/2*(F(e[i],'star_age')-F(e[i-1],'star_age'))*ls*yr for i in range(1,len(e)))
print('int L erg',f"{Lt:.4e}",'signed err/intL',F(e[-1],'s05_run_E_err_erg')/Lt,'MESA cumulative_energy_error/intL',F(e[-1],'cumulative_energy_error')/Lt)
for m in (10,20,30,40,42,43,45,50,60,80,100):
    x=next((x for x in e if F(x,'star_mass')>=m),e[-1])
    o=F(x,'s05_h1_central_msun')-F(x,'s05_h1_central_first_msun'); n=F(x,'s05_run_dh1_nuc_msun'); k=F(x,'s05_run_dh1_mix_msun')
    print(f"M={F(x,'star_mass'):.2f} obs={o:+.5e} nuc={n:+.5e} mix={k:+.5e} resid={o-n-k:+.2e} resid/|nuc|={(o-n-k)/abs(n) if n else 0:+.2e} transport={o-n:+.5e}")
prev=None
for x in e:
    v=F(x,'s05_max_rel_E_err_Ldt')
    if prev is not None and v>1.5*prev and v>1e-6: print('largest energy error/(L dt) so far',v,'reached by M',x['star_mass'][:8])
    prev=v
res=[(F(x,'s05_h1_central_msun')-F(x,'s05_h1_central_first_msun')-F(x,'s05_run_dh1_nuc_msun')-F(x,'s05_run_dh1_mix_msun'),F(x,'s05_run_dh1_nuc_msun')) for x in e]
print('worst |central H-1 residual| Msun',max(abs(a) for a,_ in res))
print('worst residual/|nuclear| where nuclear > 1e-9 Msun',max(abs(a/n) for a,n in res if abs(n)>1e-9))
print('first M with |mixing| > 1e-9 Msun',next(x['star_mass'] for x in e if abs(F(x,'s05_run_dh1_mix_msun'))>1e-9))
if len(sys.argv)>3:
    import json
    ms,mu,mev,q_cno=1.98841e33,1.66053906660e-24,1.602176634e-6,25.03
    for s in json.load(open(sys.argv[3]))['snapshots']:
        if round(s['mass_msun']) not in (40,42,45,56,72,96) or abs(s['mass_msun']-round(s['mass_msun']))>0.2: continue
        old=tot=0.0
        for sh in s['profile']:
            tot+=(sh['m_outer_msun']-old)*sh['dx_h1_dt_nuclear_per_yr']; old=sh['m_outer_msun']
        q=s['L_nuclear_net_lsun']*ls*yr/(-tot*ms/(4*1.00782503*mu))/mev
        x=min(b,key=lambda y:abs(F(y,'star_mass')-s['mass_msun'])); pp,cn=10**F(x,'pp'),10**F(x,'cno'); fr=pp/(pp+cn)
        print(f"M={s['mass_msun']:.1f} MeV per 4 H-1={q:.2f} pp energy share={fr:.3f} implied pp MeV={fr/(1/q-(1-fr)/q_cno):.2f}")
