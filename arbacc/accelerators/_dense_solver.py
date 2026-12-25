"""Dense square solve for the direct Sidi transform."""

SOLVERS = [
    "gauss_jordan",
    "auto",
    "qr",
    "svd",
    "arb_lu",
    "arb_precond",
    "scaled_qr",
    "scaled_svd",
    "tsvd",
    "scaled_tsvd",
]
SOLVER_PARAM = {"type": "enum", "values": SOLVERS, "default": "gauss_jordan", "short": "solver"}


def solve_first(matrix, rhs, ctx, solver):
    """Первая компонента решения квадратной системы matrix·x=rhs. Числа задаются контекстом
    ctx. solver — один из SOLVERS[1:], gauss_jordan вызывается отдельно. auto использует
    предобусловливание в Arb и QR в точечной арифметике.
    """
    n = len(rhs)
    name = ctx.backend.name
    ctx.extra.pop("dense", None)
    if solver not in SOLVERS[1:]:
        raise ValueError(f"unsupported dense solver {solver}")
    if solver == "auto":
        solver = "arb_precond" if name == "arb" else "qr"
    if name == "arb":
        if solver.startswith("scaled_") or solver == "tsvd":
            raise ValueError("point solver only")
        from flint import arb, arb_mat, ctx as precision

        with precision.workprec(ctx.backend._bits(ctx.dps)):
            A, B = arb_mat(matrix), arb_mat([[v] for v in rhs])
            if solver in ("qr", "svd"):
                # Factor only midpoints to construct a left preconditioner.
                # The final solve uses the original interval matrix and RHS.
                import mpmath

                mp = mpmath.mp.clone()
                mp.prec = precision.prec

                def midpoint(v):
                    mantissa, exponent = v.mid().man_exp()
                    return mp.ldexp(mp.mpf(int(mantissa)), int(exponent))

                n = len(rhs)
                mid = mp.matrix([[midpoint(A[i, j]) for j in range(n)] for i in range(n)])
                if solver == "qr":
                    q, r = mp.qr(mid)
                    inverse = r**-1 * q.T
                else:
                    u, s, v = mp.svd_r(mid)
                    if s[n - 1] <= n * mp.eps * s[0]:
                        raise ArithmeticError("arb.svd.midpoint_rank")
                    inverse = v.T * mp.diag([1 / x for x in s]) * u.T
                left = arb_mat(
                    [
                        [arb(mp.nstr(inverse[i, j], ctx.dps + 8)).mid() for j in range(n)]
                        for i in range(n)
                    ]
                )
                solution = (left * A).solve(left * B, algorithm="lu")
            else:
                solution = A.solve(B, algorithm=solver[4:])
            answer = solution[0, 0]
            if not answer.is_finite():
                raise ArithmeticError("interval solve returned nonfinite enclosure")
            ctx.extra["dense"] = {
                "rank": n,
                "size": n,
                "solver": solver,
                "scaled": False,
                "kind": "interval_solve",
                "truncated": 0,
                "cut_fraction": 0,
            }
            return answer
    if solver.startswith("arb_"):
        raise ValueError(f"{solver} requires Arb")
    # Row and column equilibration: (D_r^-1 A D_c^-1)y=D_r^-1 b.
    n = len(rhs)
    if not n or len(matrix) != n or any(len(row) != n for row in matrix):
        raise ValueError("square matrix required")
    op = solver.removeprefix("scaled_")
    scaled = op != solver
    diagnose = ctx.extra.get("check_residual", False)
    rank = n
    if name in ("binary32", "float64"):
        import numpy as np
        import scipy.linalg as la

        t = np.float32 if name == "binary32" else np.float64
        a, b = np.asarray(matrix, dtype=t), np.asarray(rhs, dtype=t)
        scale = t(1)
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            if not (np.isfinite(a).all() and np.isfinite(b).all()):
                raise ArithmeticError("nonfinite system")
            if scaled:
                rows = np.max(abs(a), axis=1)
                rows[rows == 0] = 1
                a, b = a / rows[:, None], b / rows
                cols = np.max(abs(a), axis=0)
                cols[cols == 0] = 1
                a, scale = a / cols, cols[0]
            tol = t(n) * np.finfo(t).eps
            try:
                if op == "qr":
                    q, r, p = la.qr(a, pivoting=True)
                    if min(abs(r.diagonal())) <= tol * abs(r[0, 0]):
                        raise ArithmeticError("sidi.qr.rank")
                    x = la.solve_triangular(r, q.T @ b)[np.argsort(p)]
                else:
                    u, s, vh = la.svd(a, lapack_driver="gesvd")
                    rank = int(np.count_nonzero(s > tol * s[0]))
                    if not rank or (rank < n and op != "tsvd"):
                        raise ArithmeticError("sidi.svd.rank")
                    x = vh[:rank].T @ ((u[:, :rank].T @ b) / s[:rank])
            except np.linalg.LinAlgError as e:
                raise ArithmeticError("factorization failed") from e
            if x.dtype != t:
                raise RuntimeError("dtype mismatch")
            answer = t(x[0] / scale)
            if diagnose:
                solution = x / cols if scaled else x
            if name == "float64":
                answer = float(answer)
    elif name in ("mpmath", "mpmath100_fast", "mpfr"):
        import mpmath

        mp = mpmath.mp
        work = mp.workdps(ctx.dps)
        if name == "mpfr":
            # Гибридный режим QR/SVD. Сохраняем разрядность и порог ранга.
            from arbacc.precision.mpfr_backend import bits

            work = mp.workprec(bits(ctx.dps))
        with work:
            if name == "mpfr":
                def convert(x):
                    num, den = x.as_integer_ratio()
                    return mp.mpf(int(num)) / int(den)

                matrix_mp = [[convert(x) for x in row] for row in matrix]
                rhs_mp = [convert(x) for x in rhs]
            else:
                matrix_mp, rhs_mp = matrix, rhs
            a = [list(map(mp.mpf, row)) for row in matrix_mp]
            b = list(map(mp.mpf, rhs_mp))
            scale = mp.one
            if scaled:
                for i, row in enumerate(a):
                    z = max(map(abs, row)) or mp.one
                    a[i] = [x / z for x in row]
                    b[i] /= z
                col = [max(map(abs, c)) or mp.one for c in zip(*a)]
                a = [[x / z for x, z in zip(row, col)] for row in a]
                scale = col[0]
            if op == "qr":
                values = _householder(a, b, mp)
                answer = values[0] / scale
                if diagnose:
                    solution = [v / z for v, z in zip(values, col)] if scaled else values
            else:
                u, s, vh = _svd(mp.prec, tuple(map(tuple, a)))
                rank = sum(v > n * mp.eps * s[0] for v in s)
                if not rank or (rank < n and op != "tsvd"):
                    raise ArithmeticError("sidi.svd.rank")
                answer = (
                    sum(
                        vh[j, 0] * (sum(u[i, j] * b[i] for i in range(n)) / s[j])
                        for j in range(rank)
                    )
                    / scale
                )
                if diagnose:
                    weights = [sum(u[i, j] * b[i] for i in range(n)) / s[j] for j in range(rank)]
                    solution = [
                        sum(vh[j, h] * weights[j] for j in range(rank))
                        / (col[h] if scaled else mp.one)
                        for h in range(n)
                    ]
            if name == "mpfr":
                # Передаём двоичную мантиссу точно, без double и десятичной строки.
                from mpmath.libmp import to_rational
                from fractions import Fraction

                def restore(x):
                    num, den = to_rational(x._mpf_)
                    return ctx.number(Fraction(int(num), int(den)))

                answer = restore(answer)
                if diagnose:
                    solution = [restore(x) for x in solution]
    else:
        raise ValueError(f"unsupported backend {name}")
    if not ctx.backend.is_finite(answer, ctx.dps):
        raise ArithmeticError("nonfinite solution")
    ctx.extra["dense"] = {"rank": rank, "size": n, "solver": solver}
    info = ctx.extra["dense"]
    if name == "mpfr":
        info["factorization"] = "mpmath"
    info.update(scaled=scaled, truncated=n - int(rank), cut_fraction=(n - int(rank)) / n)
    if op in ("svd", "tsvd"):
        info.update(
            sigma_min_over_max=str(s[n - 1] / s[0]), sigma_kept_over_max=str(s[rank - 1] / s[0])
        )
    if diagnose:
        # Componentwise relative backward residual in original coordinates.
        zero = ctx.number(0)
        eta = zero
        for row, y in zip(matrix, rhs):
            terms = [u * v for u, v in zip(row, solution)]
            den = abs(y) + sum(map(abs, terms), zero)
            num = abs(y - sum(terms, zero))
            if not all(ctx.backend.is_finite(z, ctx.dps) for z in (num, den)):
                raise ArithmeticError("nonfinite residual")
            if den:
                eta = max(eta, num / den)
        ctx.extra["dense"]["eta"] = eta
    return answer


def _householder(a, b, mp):
    """Column pivoted QR with explicit working-precision arithmetic."""
    n = len(b)
    p = list(range(n))
    for k in range(n):
        norm, j = max((mp.sqrt(sum(a[i][j] ** 2 for i in range(k, n))), j) for j in range(k, n))
        if k == 0:
            cutoff = n * mp.eps * norm
        if norm <= cutoff:
            raise ArithmeticError("sidi.qr.rank")
        for row in a:
            row[k], row[j] = row[j], row[k]
        p[k], p[j] = p[j], p[k]
        v = [a[i][k] for i in range(k, n)]
        v[0] += norm if v[0] >= 0 else -norm
        factor = 2 / sum(z * z for z in v)
        for j in range(k, n):
            c = factor * sum(z * a[i][j] for i, z in enumerate(v, k))
            for i, z in enumerate(v, k):
                a[i][j] -= c * z
        c = factor * sum(z * b[i] for i, z in enumerate(v, k))
        for i, z in enumerate(v, k):
            b[i] -= c * z
    for i in reversed(range(n)):
        b[i] = (b[i] - sum(a[i][j] * b[j] for j in range(i + 1, n))) / a[i][i]
    return [b[p.index(i)] for i in range(n)]


from functools import lru_cache


@lru_cache(maxsize=256)
def _svd(bits, rows):
    # Read-only factors. Precision is part of the key.
    from mpmath import mp

    return mp.svd_r(mp.matrix(rows))
