"""Independent numerical oracles for finite sequence transformations.
No production arithmetic/weight/recurrence helpers are imported by the oracles.
Run in repo root: py -3 AUDIT_FORMULAS_V2.py --output formula_checks.csv
Comparison: mpmath 100 dps implementation vs 160 dps reference on the same inputs.
A PASS is evidence for tested inputs, not a proof for every input or backend.
"""
from __future__ import annotations
import argparse,csv,random,sys
from math import comb
from collections import Counter
from pathlib import Path
import mpmath
import arbacc.accelerators, arbacc.series
from arbacc.core import Context,AlgoState,get,list_registered
from arbacc.precision import get_backend
M=mpmath.mp.clone(); M.dps=160
C=Context(get_backend('mpmath'),100)
class Stream:
    def __init__(self, v, kind='sequence'):
        self.kind=kind; self.v=[C.number(M.nstr(x,150)) for x in v];self.used=[]
    def get(self,n):
        self.used.append(n);return self.v[n]
    def extend_to(self,n):self.get(n)
    def __len__(self):return max(self.used,default=-1)+1

def ratio(v,w):return M.fsum(x*y for x,y in zip(v,w))/M.fsum(w)
def differences(v,k=1):
    for _ in range(k):v=[y-x for x,y in zip(v,v[1:])]
    return v

def term(s,i):return s[i]-(s[i-1] if i else 0)
def invomega(s,i,p):
    beta=M.mpf(p.get('gamma',p.get('beta','1'))); mode=p.get('remainder','next')
    if mode=='u':return 1/((beta+i)*term(s,i))
    if mode=='t':return 1/term(s,i)
    if mode=='next':return 1/term(s,i+1)
    j=i+(mode=='v_shift');a=term(s,j);b=term(s,j+1);return (b-a)/(a*b)
def collocation(y,basis):return M.lu_solve(M.matrix([[1,*row] for row in basis]),M.matrix(y))[0]
def interp(s,x):return M.fsum(s[i]*M.fprod(-x[j]/(x[i]-x[j]) for j in range(len(x)) if i!=j) for i in range(len(x)))
def poly_product(a,b):return [M.fsum(a[i]*b[k-i] for i in range(len(a)) if 0<=k-i<len(b)) for k in range(len(a)+len(b)-1)]
def repeated(v,k,width,f):
    for l in range(k):v=[f(v[j:j+width+1],j,l) for j in range(len(v)-width)]
    return v[0]
def epsilon(v,fac):
    # Recursion indexed by column and row, independently evaluated as a dictionary.
    T={(-1,i):M.mpf(0) for i in range(len(v)+1)};T.update({(0,i):x for i,x in enumerate(v)})
    for j in range(1,len(v)):
        for i in range(len(v)-j):T[j,i]=T[j-2,i+1]+fac(j,i)/(T[j-1,i+1]-T[j-1,i])
    return T[len(v)-1,0]
def theta(v,x=None):
    k=(len(v)-1)//3; T={(-1,i):M.mpf(0) for i in range(len(v)+1)};T.update({(0,i):y for i,y in enumerate(v)})
    for l in range(k):
        j=2*l
        for i in range(len(v)-3*l-1):T[j+1,i]=T[j-1,i+1]+(1 if x is None else x[i+j+1]-x[i])/(T[j,i+1]-T[j,i])
        for i in range(len(v)-3*l-3):
            a=T[j+1,i+1]-T[j+1,i];b=T[j+1,i+2]-T[j+1,i+1];c=T[j,i+2]-T[j,i+1]
            T[j+2,i]=T[j,i+1]+c*b/(b-a) if x is None else T[j,i+1]-(x[i+j+2]-x[i])*c*b/((x[i+j+2]-x[i+1])*a-(x[i+j+1]-x[i])*b)
    return T[2*k,0]
# Primary-reference definitions grouped by mathematical family.
WEIGHTS={'levin','weniger','drummond','levin_sidi_s','levin_sidi_m','weniger_m','levin_l_ell','weniger_s_ell','weniger_m_ell','levin_strided','weniger_strided','ford_sidi','czs_g'}
HOME={'homeier_f','homeier_h','homeier_h_generalized','homeier_i','homeier_j','homeier_jd','homeier_k','homeier_pj','mosig_michalski'}

def reference(name,s,n,k,p):
    beta=M.mpf(p.get('gamma',p.get('beta','1')));v=s[n:]; a=lambda i:term(s,i); ell=p.get('ell',0)
    if name=='osada_rho_automatic':
        N=n+3;v=[M.mpf(0)]+s[:N];aux=[M.mpf(0)]
        for i in range(1,N-1):
            a,b,c,d=v[i-1:i+3]
            aux.append(1/((d-c)/(d-2*c+b)-(c-b)/(c-2*b+a))+1)
        parity=N%2;col=N-2-parity
        estimated_alpha=epsilon(aux[parity:parity+col+1],lambda j,i:j+1)
        return epsilon(v[parity:parity+N-parity+1],lambda j,i:j-1-estimated_alpha)
    if name=='anderson':
        if n==0:return s[0]
        dx=[s[j+1]-s[j] for j in range(max(0,n-1-p['memory']),n-1)]
        df=[s[j+2]-2*s[j+1]+s[j] for j in range(max(0,n-1-p['memory']),n-1)]
        residual=s[n]-s[n-1];reg=M.mpf(p['regularization']);d=reg+M.fsum(x*x for x in df)
        return s[n-1]+beta*residual-(residual*M.fsum((x+beta*y)*y for x,y in zip(dx,df))/d if d else 0)
    if name=='cnct_prefix':
        # Finite-depth variant, NOT the infinite CNCT formula.
        t=[(-1)**j*M.fsum(2**r*s[(j+1)*2**r-1] for r in range(p['depth'])) for j in range(n+k+2)]
        partial=[M.fsum(t[:j+1]) for j in range(len(t))]
        return ratio(partial[n:n+k+1],[(-1)**j*comb(k,j)*M.rf(beta+n+j,k-1)/t[n+j+1] for j in range(k+1)])
    if name=='chang_wynn':
        # T0, T1 and theta_2 initial rows; recurrence (3.20).
        v=v[:2*k+2]; D=differences(v); DD=differences(D)
        T={(0,i):x for i,x in enumerate(v)};T.update({(1,i):1/x for i,x in enumerate(D)})
        f={}
        for i in range(len(v)-3):
            a,c,e=D[i:i+3];b,h=DD[i:i+2];den=e*b-a*h
            T[2,i]=v[i+1]-a*c*h/den;f[i]=b*h/den
        for j in range(2,2*k):
            for i in range(len(v)-j-2):T[j+1,i]=T[j-1,i+1]+(1-j+j*f[i])/(T[j,i+1]-T[j,i])
        return T[2*k,0]
    if name=='osada_rho_theta_estimated':
        # Local two-stage formula, not Osada's automatic triangle (6.1).
        tk=p['theta_order']
        def Q(i):return (s[i+1]-s[i])/(s[i+1]-2*s[i]+s[i-1])
        ts=[1+1/(Q(i+1)-Q(i)) for i in range(n+1,n+2*tk+2)]
        th=epsilon(ts,lambda j,i:j+1)
        return epsilon(v[:2*k+1],lambda j,i:j-1-th)
    if name in WEIGHTS:
        stride=p.get('stride',1); ids=[n+stride*j for j in range(k+1)]
        def w(i):
            x=beta+i
            if name in ('levin','levin_strided','levin_l_ell','ford_sidi'):return x**(k-ell-1)
            if name=='drummond':return 1
            if name in ('levin_sidi_m','weniger_m','weniger_m_ell'):return M.rf(-x+ell,k-ell-1)
            if name=='czs_g':return M.fprod(i+q for q in (list(map(M.mpf,p['q_values'].split(',')))[:k-1] if 'q_values' in p else [beta+M.mpf(p['q_step'])*j for j in range(k-1)]))
            return M.rf(x+ell,k-ell-1)
        return ratio([s[i] for i in ids],[(-1)**j*comb(k,j)*w(i)*invomega(s,i,p) for j,i in enumerate(ids)])
    if name in ('levin_power_remainder','weniger_fractional_factorial'):
        z=M.mpf(p.get('power_step',p.get('factorial_step','0.5')))
        return collocation(v[:k+1],[[ ( (beta+i)**(-r*z) if name.startswith('levin') else 1/M.rf(beta+i,r*z))/invomega(s,i,p) for r in range(k)] for i in range(n,n+k+1)])
    if name in ('aitken_delta2','aitken_backtracking','aitken_delta2_strict','iterated_aitken','iterated_rho2','bdg','weniger_lambda','weniger_sigma','weniger_mu'):
        def f(t,j,l):
            x=t[1]-t[0]; y=t[2]-t[1]
            if name in ('aitken_delta2','aitken_backtracking','aitken_delta2_strict','iterated_aitken'):return t[0]-x*x/(y-x)
            if name in ('bdg','iterated_rho2'):
                alpha=M.mpf(p.get('alpha','1'))+2*l; return t[1]-(alpha+1)/alpha*x*y/(y-x)
            shift=beta+n+j if name=='weniger_lambda' else M.mpf(p.get('alpha' if name=='weniger_sigma' else 'zeta','1'))+n+j+(l if name=='weniger_sigma' else -l)
            return t[1]-shift*x*y/((shift+1)*y-shift*x)
        return repeated(v[:2*k+1],k,2,f)
    if name in ('weniger_b','weniger_c','lubkin_w'):
        def f(t,j,l):
            x,y,z=differences(t); u=y-x;w=z-y
            if name=='weniger_b':return t[0]+x**3*w/(x*x*w-y*y*u)
            if name=='weniger_c':return t[2]+y*y*z*w/(y*y*w-z*z*u)
            return t[1]-x*y*w/(z*u-x*w)
        return repeated(v[:3*k+1],k,3,f)
    if name in ('shanks','wynn_epsilon','wynn_epsilon_fixed','wynn_epsilon_strict'):
        if name=='shanks':
            # DLMF determinant with forward differences, not production difference-from-base rows.
            if not k:return v[0]
            low=[differences(v,r)[:k+1] for r in range(1,k+1)]
            return M.det(M.matrix([v[:k+1],*low]))/M.det(M.matrix([[1]*(k+1),*low]))
        return epsilon(v[:2*k+1],lambda j,i:1)
    if name in ('osada_generalized_rho','osada_rho_safe','wynn_rho'):
        def factor(j,i):
            mode=p.get('numerator','classic')
            if name.startswith('osada') or mode=='generalized':return j-1-M.mpf(p.get('alpha',p.get('gamma','-1')))
            if mode=='gamma_rho':return M.mpf(j)/(2*M.mpf(p['rho']))-M.mpf(p['gamma'])+j%2
            z=M.mpf(p.get('grid_shift','1'))+n+i; power=p.get('grid_power',1);return (z+j)**power-z**power
        return epsilon(v[:2*k+1],factor)
    if name in ('theta_mesh','brezinski_theta'):
        x=None if name=='brezinski_theta' else [M.mpf(i) for i in p['nodes'].split(',')][n:n+3*k+1]
        return theta(v[:3*k+1],x)
    if name=='overholt':
        t=v[:k+1]
        for l in range(1,k+1):
            t=[(a(n+j+l)**l*t[j+1]-a(n+j+l+1)**l*t[j])/(a(n+j+l)**l-a(n+j+l+1)**l) for j in range(len(t)-1)]
        return t[0]
    if name in ('weniger_linear_f','weniger_linear_p'):
        x=M.mpf(p.get('alpha',p.get('zeta','1')))
        return M.fsum(((-1)**(k-j)*M.rf(x+n+j,k) if name.endswith('_f') else (-1)**j*M.rf(-x-n-j,k))*v[j]/(M.factorial(j)*M.factorial(k-j)) for j in range(k+1))
    if name in ('richardson','richardson_geometric','richardson_inverse_power'):
        if name=='richardson':return interp(s[:n+1],[M.mpf(4)**(-i) for i in range(n+1)])
        x=[M.mpf(p.get('ratio','0.25'))**i if name.endswith('geometric') else (beta+i)**(-M.mpf(p['power'])) for i in range(n,n+k+1)]
        return interp(v[:k+1],x)
    if name=='rational_extrapolation':
        q=p['q'];x=[1/M.mpf(n+j+1) for j in range(k+1)];y=v[:k+1]
        return collocation(y,[[z**r for r in range(1,k-q+1)]+[-t*z**r for r in range(1,q+1)] for z,t in zip(x,y)])
    if name=='germain_bonne':return interp(v[:k+1],[a(i+1) for i in range(n,n+k+1)])
    if name=='gray_g':
        x=list(map(M.mpf,p['auxiliary'].split(',')));return collocation(v[:k+1],[x[i:i+k] for i in range(n,n+k+1)])
    if name=='brezinski_e':
        def g(i,spec):
            mode,z=spec.split(':');z=M.mpf(z);x=beta+i
            return z**i if mode=='geom' else M.log(x)**(-z) if mode=='log' else (-1)**i*x**(-z) if mode=='altpow' else x**(-z)
        return collocation(v[:k+1],[[g(i,z) for z in p['basis'].split(',')] for i in range(n,n+k+1)])
    if name in ('sidi_d_m','sidi_dm_strided','sidi_d_m_e_recursive','ford_sidi_dm_wm'):
        m=p.get('m',2); h=p.get('stride',1) if name=='sidi_dm_strided' or p.get('grid')=='stride' else 1
        if name=='ford_sidi_dm_wm' and p.get('grid')=='geometric':
            seq=[0]
            while len(seq)<n+k+1:seq.append(int(M.floor(M.mpf(p['sigma'])*seq[-1]))+1)
            ids=[i+1 for i in seq[n:n+k+1]]
        else:ids=[1+h*(n+j) for j in range(k+1)]
        group=[int(x) for x in p['orders'].split(',')] if p.get('orders') else [k//m+(i<k%m) for i in range(m)]
        alpha=M.mpf(p.get('alpha','0')); A=[0,*s]
        cols=[(q,r) for q in range(1,m+1) for r in range(group[q-1])]
        return collocation([A[R] for R in ids],[[R**q*differences(A[R-1:R+q],q)[0]/(R+alpha)**r for q,r in cols] for R in ids])
    if name=='ford_sidi_wm':
        e=list(map(M.mpf,p['exponents'].split(',')));lp=list(map(M.mpf,p['log_powers'].split(',')));m=len(e)
        ts=[1/(M.mpf(p['shift'])+n+j) for j in range(k+1)]
        return collocation(v[:k+1],[[t**(e[r%m]+r//m)*(-M.log(t))**lp[r%m] for r in range(k)] for t in ts])
    if name in HOME:
        # The tests use explicit omega and independent definition for each auxiliary input.
        omega=lambda i:M.mpf(1)/((i+2)**2+M.mpf(1)/(i+3))
        if name=='homeier_f':
            # F exactness model in inverse rising factorials, equivalent to direct weights
            # from the divided difference of (x)_{k-1} times data.
            x=[M.mpf(4+i*i) for i in range(n,n+k+1)]
            return ratio(v[:k+1],[M.rf(z,k-1)/omega(n+j)/M.fprod(z-w for l,w in enumerate(x) if l!=j) for j,z in enumerate(x)])
        if name in ('homeier_h','homeier_h_generalized'):
            roots=[M.exp(1j*M.mpf(a)) for a in p['angles'].split(',')] if name.endswith('generalized') else [M.exp(1j*M.mpf(p['alpha']))]
            poly=[1]
            for z in roots:
                poly=poly_product(poly,[1,-2*M.re(z),1])
            if name.endswith('generalized'):
                for r in p.get('real_roots','').split(','):
                    if r:poly=poly_product(poly,[-M.mpf(r),1])
            weights=[1]
            for _ in range(k):weights=poly_product(weights,poly)
            return ratio(v[:len(weights)],[w*(n+j+beta)**(k-1)/omega(n+j) for j,w in enumerate(weights)])
        if name=='mosig_michalski':
            row=v[:k+1];x=lambda i:M.mpf(4+i*i)
            for l in range(k):
                new=[]
                for j in range(len(row)-1):
                    i=n+j;eta=-omega(i)/omega(i+1)*(x(i+1)/x(i))**(2*l);new.append((row[j]+eta*row[j+1])/(1+eta))
                row=new
            return row[0]
        if name in ('homeier_j','homeier_pj'):
            if name=='homeier_pj':delta=lambda i,l:1/M.rf(i+beta+(p['p']-1)*l,2)
            else:
                mode=p.get('delta_mode','constant');delta=lambda i,l: 1 if mode=='constant' else 1/M.rf(i+beta+M.mpf(p['delta_shift'])*l,2) if mode=='pochhammer' else 1/(i+beta+M.mpf(p['delta_shift'])*l)**p['delta_power']
            def transform(row):
                for l in range(k):row=[(y-x)/delta(n+j,l) for j,(x,y) in enumerate(zip(row,row[1:]))]
                return row[0]
            return transform([v[j]/omega(n+j) for j in range(k+1)])/transform([1/omega(n+j) for j in range(k+1)])
        # JD/I/K: apply explicit linear operators as matrices, not the production loop.
        def transform(row):
            for l in range(k):
                coeff=[]
                for j in range(len(row)-2):
                    i=n+j
                    if name=='homeier_jd':w=[1,-2,1]
                    elif name=='homeier_i':w=[1,-2*M.cos(M.mpf(p['alpha'])),1]
                    else:
                        # Explicit nonconstant zeta, indexed n+l in (36).
                        w=[i+l+2,-(i+l+3),M.mpf(2)]
                    coeff.append([M.mpf(0)]*j+[M.mpf(z)/(i+l+3) for z in w]+[M.mpf(0)]*(len(row)-j-3))
                row=list(M.matrix(coeff)*M.matrix(row))
            return row[0]
        return transform([v[j]/omega(n+j) for j in range(2*k+1)])/transform([1/omega(n+j) for j in range(2*k+1)])
    if name=='wimp_u':
        m=n+1;lam=M.mpf(p['lambda']);return ratio(s[:m],[(-1)**(r+1)*comb(m,r)*(lam+r)**(k+m) for r in range(1,m+1)])
    if name=='euler_alternating':return (s[n-1] if n else 0)+M.fsum(M.fsum(comb(l,j)*a(n+j) for j in range(l+1))/2**(l+1) for l in range(k))
    if name in ('cvz_chebyshev','cvz_2a','cvz_2b'):
        # CVZ polynomial definition, independent from code's integer recurrence:
        # exact interpolation of T_d(1-2x), then quotient coefficients.
        def Q(x):
            if name=='cvz_chebyshev':return M.chebyt(k,1-2*x)
            m=k-1 if name=='cvz_2a' else k//2
            return M.fsum((-1)**j*comb(m,j)*(k-2*j)**(m+1)*M.chebyt(abs(k-2*j),1-2*x) for j in range(m+1))
        d=Q(-1);xx=[M.mpf(j) for j in range(k)];ww=M.lu_solve(M.matrix([[x**r for r in range(k)] for x in xx]),M.matrix([(d-Q(x))/(1+x) for x in xx]))
        return (s[n-1] if n else 0)+M.fsum(ww[j]*(-1)**j*a(n+j) for j in range(k))/d
    raise NotImplementedError(name)

# Parametrized tests deliberately exercise nonzero start, different orders, and
# non-default parameter choices. Input sequences are arbitrary rational values,
# not only kernels where different transforms can accidentally give same limit.
def cases(name):
    if name in ('aitken_delta2','aitken_backtracking','aitken_delta2_strict'):return [(1,n,{}) for n in (0,3,6)]
    if name=='wynn_epsilon':return [(k,0,{}) for k in (1,2,3,4)]
    if name=='richardson':return [(0,n,{}) for n in (1,3,6)]
    if name=='wimp_u':return [(k,n,{'order':k,'lambda':l}) for k in (0,2,4) for n in (1,4) for l in ('0','-2.5','3')]
    if name=='wynn_epsilon_adaptive':return []
    if name=='osada_rho_automatic':return [(0,n,{}) for n in range(8)]
    if name=='anderson':return [(1,n,{'memory':m,'beta':b,'regularization':r}) for n in (1,3,7) for m in (1,3,10) for b in ('0.4','1') for r in ('0','0.1')]
    if name=='cnct_prefix':return [(k,n,{'order':k,'depth':d,'beta':'1.7'}) for k in (1,2,3,4) for n in (0,3) for d in (1,2,3)]
    if name=='osada_rho_theta_estimated':return [(k,n,{'order':k,'theta_order':t,'theta_min':'-1e20','theta_max':'1e20','pivot_tol':'0','on_invalid':'raise'}) for k in (1,2,3,4) for n in (0,3) for t in (0,1,2)]
    result=[]
    for k in (1,2,3,4):
        for n in (0,3):
            p={'order':k};variants=[{}]
            if name in WEIGHTS or name in ('levin_power_remainder','weniger_fractional_factorial'):
                variants=[{'beta':'2.7','remainder':r} for r in ('next','t','u','v','v_shift')]
                if name in ('levin_sidi_m','weniger_m','weniger_m_ell'):variants=[{'gamma':'10.3','remainder':r} for r in ('next','t','u','v','v_shift')]
                if name.endswith('_ell'):variants=[{**x,'ell':l} for x in variants for l in (0,1,k+1)]
                if name.endswith('strided'):variants=[{**x,'stride':h} for x in variants for h in (1,3)]
                if name=='levin_sidi_s':variants=[{**x,'evaluation':e} for x in variants for e in ('direct','finite_difference')]
                if name=='czs_g':variants=[{**x,'q_step':z} for x in variants for z in ('0','0.7','-0.3')]+[{**x,'q_values':'2.3,5.7,1.9,3.6'} for x in variants]
                if name in ('levin_power_remainder','weniger_fractional_factorial'):variants=[{**x,'power_step' if name.startswith('levin') else 'factorial_step':z,'pivot_tol':'0'} for x in variants for z in ('0.7','1.4')]
            elif name in HOME:
                variants=[{'beta':'2.3','omega_expression':'1/((n+2)**2+1/(n+3))'}]
                if name in ('homeier_f','mosig_michalski'):variants=[{**x,'grid_expression':'4+n*n'} for x in variants]
                if name=='homeier_h':variants=[{**x,'alpha':a} for x in variants for a in ('0.7','1.3')]
                if name=='homeier_h_generalized':variants=[{**x,'angles':'0.7,1.2','real_roots':'0.4'} for x in variants]
                if name=='homeier_j':variants=[{**x,'delta_mode':d,'delta_shift':'2.3','delta_power':3,'safeguard':'0'} for x in variants for d in ('constant','pochhammer','power')]
                if name=='homeier_pj':variants=[{**x,'p':j} for x in variants for j in (1,2,3,5)]
                if name in ('homeier_jd','homeier_i','homeier_k'):variants=[{**x,'delta_expression':'n+k+3'} for x in variants]
                if name=='homeier_i':variants=[{**x,'alpha':'0.73'} for x in variants]
                if name=='homeier_k':variants=[{**x,'basis_preset':'coefficients','zeta0_expression':'n+2','zeta1_expression':'-(n+3)','zeta2_expression':'2'} for x in variants]
            elif name in ('bdg','weniger_sigma'):variants=[{'alpha':x} for x in ('0.7','2.3')]
            elif name=='weniger_lambda':variants=[{'beta':'2.7'}]
            elif name=='weniger_mu':variants=[{'zeta':'11.7'}]
            elif name=='weniger_linear_f':variants=[{'alpha':'2.7'}]
            elif name=='weniger_linear_p':variants=[{'zeta':'2.7'}]
            elif name in ('osada_generalized_rho','osada_rho_safe'):variants=[{'alpha':a,'pivot_tol':'0','on_singular':'raise'} for a in ('-0.7','-2.3')]
            elif name=='wynn_rho':variants=[{'numerator':'classic','grid_power':i,'grid_shift':'2.3'} for i in (1,2,3)]+[{'numerator':'generalized','gamma':'-0.7'},{'numerator':'gamma_rho','gamma':'-1.4','rho':'0.7'}]
            elif name=='theta_mesh':variants=[{'nodes':','.join(str(i*i+2) for i in range(70))}]
            elif name=='richardson_geometric':variants=[{'ratio':x} for x in ('0.2','0.7')]
            elif name=='richardson_inverse_power':variants=[{'power':x,'beta':'2.3'} for x in ('0.7','2.1')]
            elif name=='rational_extrapolation':variants=[{'q':q,'solver':'gauss_jordan'} for q in range(k+1)]
            elif name=='gray_g':variants=[{'auxiliary':','.join(str(random.Random(i+123).randint(-100,100)) for i in range(70))}]
            elif name=='brezinski_e':variants=[{'basis':','.join(['pow:0.7','geom:0.83','altpow:1.1','log:1.2'][:k]),'beta':'3','pivot_rel_tol':'0'}]
            elif name.startswith('sidi_') or name=='ford_sidi_dm_wm':
                variants=[{'m':m,'alpha':'0.7','pivot_tol':'0','pivot_rel_tol':'0'} for m in (1,2,3)] if name!='ford_sidi_dm_wm' else [{'m':m,'grid':g,'stride':2,'sigma':'1.3','pivot_tol':'0'} for m in (1,2,3) for g in ('linear','stride','geometric')]
                if name=='sidi_dm_strided':variants=[{**x,'stride':h} for x in variants for h in (1,3)]
                if name!='ford_sidi_dm_wm':variants+=[{'m':3,'alpha':'1.2','orders':f'0,0,{k}','pivot_tol':'0','pivot_rel_tol':'0'}]
            elif name=='ford_sidi_wm':variants=[{'exponents':'0.7,1.4','log_powers':'0.3,0','shift':'3','pivot_tol':'0'}, {'exponents':'0.7','log_powers':'0','shift':'3','pivot_tol':'0'}]
            result.extend((k,n,{**p,**x}) for x in variants)
    return result

def run(output):
    names=sorted(list_registered('accelerators')['accelerators']); rows=[]
    for name in names:
        plans=cases(name)
        if not plans:rows.append(dict(method=name,order='',n='',params='',status='NOT_RUN',reference='',actual='',error='',note='local/adaptive or source-specific definition requires separate oracle'));continue
        for k,n,p in plans:
            # deterministic rational samples, avoid accidental singularity of simple polynomial inputs
            rng=random.Random(9231+k*31+n);s=[M.mpf(rng.randint(-999,999))/17+M.mpf(i)/13 for i in range(120)]
            if name=='cnct_prefix':s=[M.mpf(1)/(i+1)**M.mpf('1.7') for i in range(120)]
            a=get('accelerators',name)(p); src=Stream(s,'terms' if name=='cnct_prefix' else 'sequence'); st=AlgoState(iteration=n)
            if name=='wynn_epsilon':st=AlgoState()
            ref=got=err='';status='PASS';note=''
            try:r=reference(name,s,n,k,p);ref=M.nstr(r,30)
            except Exception as e:
                status='REFERENCE_UNDEFINED';note=type(e).__name__+': '+str(e)
            if status=='PASS':
                try:
                    if name=='wynn_epsilon':
                        for _ in range(k+1):st=a.step(src,st,C)
                    else:st=a.step(src,st,C)
                    g=M.mpf(C.backend.to_str(st.estimate,C.dps));got=M.nstr(g,30)
                    error=abs(g-r)/max(1,abs(r));err=M.nstr(error,8)
                    math_status=st.extra.get('math_status','unreported');note=math_status
                    required=a.required_input(AlgoState(iteration=k if name=='wynn_epsilon' else n))
                    if max(src.used,default=-1)>=required:status='INPUT_OVERRUN'
                    elif math_status not in ('full_order','identity_order_zero','unreported'):status='FALLBACK'
                    elif not M.isfinite(g) or error>M.mpf('1e-65'):status='MISMATCH'
                except Exception as e:status='CODE_ERROR';note=type(e).__name__+': '+str(e)
            rows.append(dict(method=name,order=k,n=n,params=repr(p),status=status,reference=ref,actual=got,error=err,note=note))
    with open(output,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter=';');w.writeheader();w.writerows(rows)
    for name in names:
        print(name,dict(Counter(x['status'] for x in rows if x['method']==name)))
    print('TOTAL',dict(Counter(x['status'] for x in rows)))
    return rows
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',default='formula_checks_v2.csv');args=ap.parse_args();run(args.output)
