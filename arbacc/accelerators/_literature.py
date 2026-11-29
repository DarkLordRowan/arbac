"""Common window, backend arithmetic and collocation for literature variants."""
from math import comb, factorial
from .direct import _FixedOrder, _partials, Levin
from .additional_transforms import LevinSidiM
from ._generalized_models import model_estimate
from ._dense_solver import SOLVER_PARAM
from ._audit import instrument


class Arithmetic:
    def __init__(self, ctx):
        self.num = ctx.number
        def bind(operation):
            def evaluate(*args):
                return operation(*args, ctx.dps)
            return evaluate

        for name in ("add", "sub", "mul", "pow", "sign", "div"):
            setattr(self, name, bind(getattr(ctx.backend, name)))

    def quotient(self, x, y, site):
        if self.sign(y) == 0:
            raise ArithmeticError(site + ": zero or unresolved divisor")
        return self.div(x,y)


class Window(_FixedOrder):
    width = 1
    def required_input(self,state):
        return state.iteration + self.width*self.order + 1

    @instrument
    def step(self,source,state,ctx):
        stop = self.required_input(state)
        s = _partials(source,state,ctx,stop)
        value = self.evaluate(s[state.iteration:stop],state.iteration,ctx,Arithmetic(ctx))
        if not ctx.backend.is_finite(value,ctx.dps):
            raise ArithmeticError(self.name + ": nonfinite result")
        out = state.with_estimate(value)
        out.extra.update(partials=s,math_status="full_order" if self.order else "identity_order_zero")
        return out


class Recursive(Window):
    def evaluate(self,row,n,ctx,a):
        for level in range(self.order):
            row = [self.cell(row[j:j+self.width+1], n+j, level,a)
                   for j in range(len(row)-self.width)]
        return row[0]


class BC(Recursive):
    width = 3
    def cell(self,v,n,level,a):
        x,y,z = [a.sub(right,left) for left,right in zip(v,v[1:])]
        u,t = a.sub(y,x),a.sub(z,y)
        if self.name == "weniger_b":
            base,first,second,factor = v[0],x,y,x
        else:
            base,first,second,factor = v[2],y,z,z
        left = a.mul(a.mul(first,first),t)
        right = a.mul(a.mul(second,second),u)
        return a.add(base,a.quotient(a.mul(factor,left),a.sub(left,right),self.name))


class WeightedTriple(Recursive):
    width = 2
    def cell(self,v,n,level,a):
        x,y = a.sub(v[1],v[0]),a.sub(v[2],v[1])
        shift = a.num(self.params.get(self.parameter,"1"))
        if self.name == "bdg":
            t = a.add(shift,a.num(2*level))
            factor = a.quotient(a.add(t,a.num(1)),t,"bdg.exponent")
            correction = a.quotient(a.mul(factor,a.mul(x,y)),a.sub(y,x),"bdg.difference")
        else:
            t = a.add(shift,a.num(n+self.level_shift*level))
            denominator = a.sub(a.mul(a.add(t,a.num(1)),y),a.mul(t,x))
            correction = a.quotient(a.mul(t,a.mul(x,y)),denominator,self.name)
        return a.sub(v[1],correction)


def poch(x,k,a):
    product = a.num(1)
    for j in range(abs(k)):
        product = a.mul(product,a.add(x,a.num(j if k>=0 else -1-j)))
    return product if k>=0 else a.quotient(a.num(1),product,"negative_pochhammer")


class EllWeight:
    def __init__(self,params=None):
        super().__init__(params)
        ell=self.params.get("ell",0)
        if type(ell) is not int or ell<0:
            raise ValueError("ell must be a nonnegative integer (Weniger 1989)")

    def weight(self,index,ctx):
        a = Arithmetic(ctx)
        ell = self.params.get("ell",0)
        if type(ell) != int or ell<0:
            raise ValueError("ell must be nonnegative integer")
        degree = self.order-ell-1
        x = a.add(self.beta(ctx),a.num(index))
        if self.name == "levin_l_ell":
            return a.pow(x,a.num(degree))
        if self.name == "weniger_m_ell":
            x = a.sub(a.num(0),x)
        return poch(a.add(x,a.num(ell)),degree,a)


class LinearFactorial(Window):
    def evaluate(self,v,n,ctx,a):
        k = self.order
        result = a.num(0)
        for j,value in enumerate(v):
            t = a.add(a.num(self.params.get(self.parameter,"1")),a.num(n+j))
            if self.parameter == "zeta":
                t = a.sub(a.num(0),t)
            sign = (-1)**(j if self.parameter=="zeta" else k-j)
            w = a.mul(a.num(sign*comb(k,j)),poch(t,k,a))
            result = a.add(result,a.mul(w,value))
        return a.quotient(result,a.num(factorial(k)),self.name)


class Model(Window):
    PARAM_SPEC = {**Window.PARAM_SPEC,"solver":SOLVER_PARAM}
    def evaluate(self,v,n,ctx,a):
        if self.order == 0:
            return v[0]
        matrix,rhs = self.system(v,n,a)
        return model_estimate(matrix,rhs,ctx,self.params)
