"""Dense square solve for the direct Sidi transform."""
SOLVERS = ["gauss_jordan", "auto", "qr", "svd", "arb_lu", "arb_precond"]
SOLVER_PARAM = {"type":"enum", "values":SOLVERS, "default":"gauss_jordan", "short":"solver"}

def solve_first(matrix, rhs, ctx, solver):
    name = ctx.backend.name
    if solver not in SOLVERS[1:]:
        raise ValueError(f"unsupported dense solver {solver}")
    if solver == "auto":
        solver = "arb_precond" if name == "arb" else "qr"
    if name == "arb":
        from flint import arb, arb_mat, ctx as precision
        with precision.workprec(ctx.backend._bits(ctx.dps)):
            A, B = arb_mat(matrix), arb_mat([[v] for v in rhs])
            if solver in ("qr","svd"):
                # Factor only midpoints to construct a left preconditioner.
                # The final solve uses the original interval matrix and RHS.
                import mpmath
                mp = mpmath.mp.clone()
                mp.prec = precision.prec
                def midpoint(v):
                    mantissa, exponent = v.mid().man_exp()
                    return mp.ldexp(mp.mpf(int(mantissa)),int(exponent))
                n = len(rhs)
                mid = mp.matrix([[midpoint(A[i,j]) for j in range(n)] for i in range(n)])
                if solver == "qr":
                    q,r = mp.qr(mid)
                    inverse = r**-1 * q.T
                else:
                    u,s,v = mp.svd_r(mid)
                    if s[n-1] <= n * mp.eps * s[0]:
                        raise ArithmeticError("arb.svd.midpoint_rank")
                    inverse = v.T * mp.diag([1/x for x in s]) * u.T
                left = arb_mat([[arb(mp.nstr(inverse[i,j],ctx.dps+8)).mid() for j in range(n)] for i in range(n)])
                solution = (left*A).solve(left*B,algorithm="lu")
            else:
                solution = A.solve(B,algorithm=solver[4:])
            answer = solution[0,0]
            if not answer.is_finite():
                raise ArithmeticError("interval solve returned nonfinite enclosure")
            return answer
    if solver.startswith("arb_"):
        raise ValueError(f"{solver} requires Arb")
    if name in ("binary32", "float64"):
        import numpy as np
        dtype = np.float32 if name == "binary32" else np.float64
        a, b = np.asarray(matrix, dtype=dtype), np.asarray(rhs, dtype=dtype)
        try:
            if solver == "qr":
                q, r = np.linalg.qr(a)
                if np.linalg.matrix_rank(r) < len(rhs):
                    raise ArithmeticError("sidi.qr.rank")
                x = np.linalg.solve(r, q.T @ b)
            else:
                u, s, vh = np.linalg.svd(a, full_matrices=False)
                if s[-1] <= len(rhs) * np.finfo(dtype).eps * s[0]:
                    raise ArithmeticError("sidi.svd.rank")
                x = vh.T @ ((u.T @ b) / s)
        except np.linalg.LinAlgError as exc:
            raise ArithmeticError(f"sidi.{solver}.factorization") from exc
        answer = x[0]
    elif name in ("mpmath", "mpmath100_fast"):
        import mpmath
        mp = mpmath.mp.clone()
        mp.dps = ctx.dps
        a, b = mp.matrix(matrix), mp.matrix(rhs)
        if solver == "qr":
            x, _ = mp.qr_solve(a, b)
        else:
            u, s, vh = mp.svd_r(a)
            if s[len(rhs)-1] <= len(rhs) * mp.eps * s[0]:
                raise ArithmeticError("sidi.svd.rank")
            y = u.T * b
            x = vh.T * mp.matrix([y[i]/s[i] for i in range(len(rhs))])
        answer = ctx.number(x[0])
    else:
        raise ValueError(f"Sidi {solver} unsupported on {name}")
    if not ctx.backend.is_finite(answer, ctx.dps):
        raise ArithmeticError(f"sidi.{solver}.nonfinite")
    return answer
