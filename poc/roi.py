def case(name, vol, routed, resolve, cost_h, cost_ai, capex=3.5e9, opex=1.2e9, ramp=(0.5,1,1), r=0.10):
    contained = vol*routed*resolve
    gross = contained*cost_h
    ai = vol*routed*cost_ai
    m = gross-ai
    yr = m*12
    nets=[yr*k-opex for k in ramp]
    npv=-capex+sum(n/(1+r)**(i+1) for i,n in enumerate(nets))
    cum=-capex; pay=None
    for i,n in enumerate(nets):
        if cum+n>=0 and pay is None:
            pay=i*12+(-cum)/(n/12)
        cum+=n
    roi=(sum(nets)-capex)/capex
    print(f"{name}: contained/mo={contained:,.0f} ({routed*resolve:.0%}) net/mo=Rp{m/1e6:,.0f}M annual=Rp{yr/1e9:.2f}B nets={[round(n/1e9,2) for n in nets]} NPV=Rp{npv/1e9:.2f}B ROI3y={roi:.0%} payback={'%.1f mo'%pay if pay else 'none in 3y'}")
case("Base", 100_000, 0.5, 0.6, 25_000, 1_500)
case("Pessimistic", 100_000, 0.4, 0.4, 15_000, 2_500)
case("Optimistic", 100_000, 0.6, 0.7, 35_000, 1_000)
# breakeven containment for base cost assumptions (NPV=0)
import numpy as np
for c in np.arange(0.10,0.31,0.01):
    pass
lo,hi=0.0,0.5
for _ in range(60):
    mid=(lo+hi)/2
    vol=100_000; routed=0.5; resolve=mid/routed
    m=vol*mid*25_000-vol*routed*1_500; yr=m*12
    nets=[yr*k-1.2e9 for k in (0.5,1,1)]
    npv=-3.5e9+sum(n/1.1**(i+1) for i,n in enumerate(nets))
    lo,hi=(mid,hi) if npv<0 else (lo,mid)
print("breakeven containment (share of all in-scope contacts) =", round(mid*100,1),"%")
