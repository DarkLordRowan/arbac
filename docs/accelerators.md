# Ускорители сходимости

[Обозначения и правила чтения](README.md) · [Код](../arbacc/accelerators/README.md)

## `aitken_backtracking`

[AitkenBacktracking](../arbacc/accelerators/history_transforms.py)

Эйткен с поиском пригодной тройки. Для Tₙ=sₙ−(Δsₙ)²/Δ²sₙ при нулевом знаменателе проверяются более ранние точки.

[NIST Digital Library of Mathematical Functions](https://dlmf.nist.gov/3.9.E7), §3.9(iii), (3.9.7).

`local_variant` · Local backtracking to locate a nonsingular triple; not a named historical algorithm.

Настраиваемых параметров нет.

## `aitken_delta2`

[AitkenDelta2](../arbacc/accelerators/aitken.py)

Δ² Эйткена. Tₙ = sₙ − (Δsₙ)²/Δ²sₙ. Один шаг использует три соседние точки.

[NIST Digital Library of Mathematical Functions](https://dlmf.nist.gov/3.9.E7), §3.9(iii), (3.9.7).

`literature_family` · Aitken Delta^2 expression; exact triple window.

Настраиваемых параметров нет.

## `aitken_delta2_strict`

[AitkenStrict](../arbacc/accelerators/strict_classics.py)

Δ² Эйткена. Tₙ = sₙ − (Δsₙ)²/Δ²sₙ. Один шаг использует три соседние точки.

[Chang et al. (2019), Eq. (1.8); Aitken delta squared](https://doi.org/10.1007/s11075-019-00695-w), (1.8).

`literature_family` · Current triple only; undefined denominator raises.

Настраиваемых параметров нет.

## `aitken_guarded`

[AitkenGuarded](../arbacc/accelerators/aitken_guarded.py)

Итерация Эйткена T=x−u²/(v−u), u=y−x, v=z−y. При |v−u|≤pivot_rtol·(|u|+|v|) отбрасываем тройку. Возвращаем последний допустимый уровень с тем же правым концом.

[NIST Digital Library of Mathematical Functions](https://dlmf.nist.gov/3.9.E7), §3.9(iii), (3.9.7).

`experimental_variant` · Right-aligned retries and relative pivot criterion added in ARBAC.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `4` | ≥1, ≤32 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `pivot_rtol` | str | `"auto"` | см. описание | Относительный допуск для второй разности, auto или число ≥0. |

## `anderson`

[Anderson](../arbacc/accelerators/history_transforms.py)

Скалярное смешивание Андерсона по парам (sᵢ,sᵢ₊₁). Невязка fᵢ=sᵢ₊₁−sᵢ. Коэффициенты выбираются по наименьшим квадратам с регуляризацией.

[Walker & Ni, Anderson Acceleration for Fixed-Point Iterations, SIAM J. Numer. Anal. 49 (2011)](https://doi.org/10.1137/10078356X), pp. 1715–1735, sections 1 and 4; scalar observed-pair variant here.

`local_variant` · Scalar observed-pair extrapolation, not a full fixed-point function Anderson solver.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `memory` | int | `50` | ≥1 | Число недавних пар, участвующих в смешивании. |
| `beta` | str | `"1"` | см. описание | Параметр смешивания, 0<β≤1. |
| `regularization` | str | `"1e-12"` | см. описание | Неотрицательный коэффициент квадратичного штрафа. |

## `bdg`

[Bdg](../arbacc/accelerators/bdg.py)

Итерация BDG. Для x=Δs₀, y=Δs₁ и t=α+2j на уровне j берём s₁−(1+1/t)xy/(y−x). Требуется α>0.

[Bjorstad, Dahlquist, Grosse (1981), BIT 21, 56–65](https://doi.org/10.1007/BF01934071), Eq. (2.4), p.57 and zero difference rule.

`literature_family` · Positive exponent; published zero difference rule or legacy strict refusal.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `alpha` | str | `"1"` | см. описание | Положительный показатель убывания ошибки. |
| `on_zero` | enum | `"raise"` | `raise`, `published` | При точном нуле второй разности прервать расчёт либо применить правило авторов. |

## `brezinski_e`

[BrezinskiE](../arbacc/accelerators/brezinski_e_general.py)

E-алгоритм. Устраняем столбец g по правилу E′=E−g·ΔE/Δg. То же исключение применяем к оставшимся базисным функциям.

[Fdil, Some results on convergence acceleration for the E-algorithm, Applicationes Mathematicae 24(4) (1997)](https://matwbn.icm.edu.pl/ksiazki/zm/zm24/zm2443.pdf), §1, с. 393–413.

`model_assisted` · Requires explicit auxiliary/error basis; compare separately from black-box methods.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥1 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `basis` | str | `"pow:1,pow:2"` | см. описание | Семейство исключаемых базисных функций. |
| `beta` | str | `"2"` | см. описание | Положительный сдвиг β в весах или узлах. |
| `pivot_rel_tol` | str | `"auto"` | см. описание | Относительный порог проверки ведущего элемента, число ≥0 либо предусмотренный схемой автоматический режим. |

## `brezinski_theta`

[BrezinskiTheta](../arbacc/accelerators/rho_theta.py)

θ Брезинского. В классическом варианте нечётный столбец использует 1/Δθ₂ⱼ. Поправка к θ₂ⱼ(n+1) равна Δθ₂ⱼ(n+1)·Δθ₂ⱼ₊₁(n+1)/Δ²θ₂ⱼ₊₁(n).

[E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371](https://arxiv.org/pdf/math/0306302#page=78), (10.1-10a–c), PDF с. 78.

`literature_family` · Theta recurrence; current lower-order fallback is implementation policy.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |

## `chang_wynn`

[ChangWynn](../arbacc/accelerators/final_catalogue.py)

Таблица Chang–Wynn. Приращение в столбце j+1 равно (1−j+jFₙ)/ΔT[j,n]. Множитель Fₙ определяется первыми тремя разностями.

[Chang, He, Hu, Sun & Weniger, Construction of New Generalizations of Wynn's Epsilon and Rho Algorithm (2019)](https://arxiv.org/pdf/1903.10198#page=17), Eq. (3.20), PDF с. 17.

`literature_family` · Chang et al. generalization; different input budget from ordinary Wynn epsilon.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |

## `cnct_prefix`

[CNCTPrefix](../arbacc/accelerators/cnct_prefix.py)

Конденсация Aⱼ=Σᵣ 2ʳ a[2ʳ(j+1)−1] с ограничением глубины. К суммам (−1)ʲAⱼ применяется δ-преобразование Венигера. Нужны неотрицательные члены ряда.

[Jentschura et al., combined nonlinear-condensation transformation](https://arxiv.org/pdf/math/9809111#page=4), (2.2)–(2.4), (3.14), PDF с. 4, 6.

`local_variant` · Explicit finite condensation depth.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `beta` | str | `"1"` | см. описание | Положительный сдвиг β в весах или узлах. |
| `depth` | int | `3` | ≥1, ≤32 | Число уровней конденсации. Расход входа растёт как 2^(depth−1). |

## `cvz_2a`

[CVZ2A](../arbacc/accelerators/cvz_2000.py)

CVZ для знакопеременного хвоста. m=N−1. Веса берутся из (Q(−1)−Q(x))/((1+x)Q(−1)), N=order.

[Cohen, Rodriguez Villegas & Zagier, Convergence Acceleration of Alternating Series, Experimental Mathematics 9 (2000), 3-12](https://doi.org/10.1080/10586458.2000.10504632), Algorithm 2A, (7)–(9), с. 7.

`literature_family` · CVZ alternating-series transformation.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `8` | ≥1 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |

## `cvz_2b`

[CVZ2B](../arbacc/accelerators/cvz_2000.py)

CVZ для знакопеременного хвоста. m=⌊N/2⌋. Веса берутся из (Q(−1)−Q(x))/((1+x)Q(−1)), N=order.

[Cohen, Rodriguez Villegas & Zagier, Convergence Acceleration of Alternating Series, Experimental Mathematics 9 (2000), 3-12](https://doi.org/10.1080/10586458.2000.10504632), Algorithm 2B, (7)–(9), с. 7.

`literature_family` · CVZ alternating-series transformation.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `8` | ≥1 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |

## `cvz_chebyshev`

[CVZChebyshev](../arbacc/accelerators/cvz_2000.py)

CVZ для знакопеременного хвоста. Q(x)=T_N(1−2x). Веса берутся из (Q(−1)−Q(x))/((1+x)Q(−1)), N=order.

[Cohen, Rodriguez Villegas & Zagier, Convergence Acceleration of Alternating Series, Experimental Mathematics 9 (2000), 3-12](https://doi.org/10.1080/10586458.2000.10504632), Algorithm 1, с. 3–4.

`literature_family` · CVZ accelerated alternating-series transformation.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `8` | ≥1 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |

## `czs_g`

[CZS](../arbacc/accelerators/czs.py)

G Чижека, Замастила и Скалы. В частном Δᵏ(Ps/ω)/Δᵏ(P/ω) используем P(n)=∏ᵣ(n+qᵣ) с k−1 множителями.

[Weniger, Mathematical Properties of a New Levin-Type Sequence Transformation Introduced by Cizek, Zamastil, and Skala. I. Algebraic Theory (2003)](https://arxiv.org/pdf/math-ph/0306063#page=4), Eq. (1.1), Sec. 2, PDF с. 4.

`literature_family` · Direct weight quotient. q_m indexed from 1 in the paper, zero-based in CSV and expressions here; arithmetic progression specializes to Levin/S/M.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `beta` | str | `"1"` | см. описание | Положительный сдвиг β в весах или узлах. |
| `remainder` | enum | `"next"` | `next`, `t`, `u`, `v`, `v_shift` | Модель остатка ω. В местах деления ω должна быть ненулевой. |
| `omega_expression` | str | `""` | см. описание | Выражение для остатка ω от индекса, начиная с нуля. |
| `omega_values` | str | `""` | см. описание | Значения остатка ω через запятую без пропусков. |
| `omega_csv` | file | `""` | см. описание | Путь к CSV для остатка ω. |
| `omega_column` | str | `""` | см. описание | Заголовок столбца остатка ω. Пусто — первый столбец без заголовка. |
| `q_step` | str | `"1"` | см. описание | Приращение q между соседними множителями, если нет внешнего ввода. |
| `q_expression` | str | `""` | см. описание | Выражение для последовательности Q или множителей q от индекса, начиная с нуля. |
| `q_values` | str | `""` | см. описание | Значения последовательности Q или множителей q через запятую без пропусков. |
| `q_csv` | file | `""` | см. описание | Путь к CSV для последовательности Q или множителей q. |
| `q_column` | str | `""` | см. описание | Заголовок столбца последовательности Q или множителей q. Пусто — первый столбец без заголовка. |

## `drummond`

[Drummond](../arbacc/accelerators/direct.py)

Преобразование Драммонда. T=Δᵏ(s/ω)/Δᵏ(1/ω), ω — оценка остатка.

[E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371](https://arxiv.org/pdf/math/0306302#page=74), section 9.5 (Drummond transformation), PDF с. 74–75.

`literature_family` · Difference-quotient scheme with configurable remainder choice.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `beta` | str | `"1"` | см. описание | Положительный сдвиг β в весах или узлах. |
| `remainder` | enum | `"next"` | `next`, `t`, `u`, `v`, `v_shift` | Модель остатка ω. В местах деления ω должна быть ненулевой. |

## `euler_alternating`

[EulerAlternating](../arbacc/accelerators/euler_alternating.py)

Эйлер для Σ(−1)ⁿaₙ. Преобразованный ряд имеет члены (−1)ʲΔʲa₀/2^(j+1) при Δaₙ=aₙ₊₁−aₙ.

[NIST Digital Library of Mathematical Functions](https://dlmf.nist.gov/3.9.E2), (3.9.2)–(3.9.4).

`literature_family` · Alternating-series Euler transformation; restricted regularity assumptions.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `8` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |

## `family_median`

[FamilyMedian](../arbacc/accelerators/family_median.py)

Ансамбль ARBAC. T=median(T₁,…,Tᵣ) по доступным оценкам на одном бюджете. Разброс служит диагностикой согласия.

[E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371](https://arxiv.org/abs/math/0306302), Sections 5 and 6 for component transforms.

`experimental_variant` · Same-budget ARBAC ensemble. See Sidi (2003) Eq. 6.2.3 for d^(m). No independence assumption.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `4` | ≥1, ≤16 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `minimum` | int | `3` | ≥3, ≤4 | Минимальное число пригодных оценок для медианы. |
| `split_factor` | int | `8` | ≥0 | Порог разделения оценок на группы в единицах характерного разброса. |

## `ford_sidi`

[FordSidi](../arbacc/accelerators/history_transforms.py)

Исключение по схеме Форда и Сиди с базисом gᵣ(i)=ωᵢ(β+i)^(−r), 0≤r<k.

[Ford & Sidi, An algorithm for a generalization of the Richardson extrapolation process, SIAM J. Numer. Anal. 24 (1987), 1212-1232](https://doi.org/10.1137/0724080), W^(m) recursion and generalized Richardson-type elimination.

`local_variant` · Generalized elimination using a Levin error basis; verify exact column-basis mapping per example.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `beta` | str | `"1"` | см. описание | Положительный сдвиг β в весах или узлах. |
| `remainder` | enum | `"next"` | `next`, `t`, `u`, `v`, `v_shift` | Модель остатка ω. В местах деления ω должна быть ненулевой. |

## `ford_sidi_dm_wm`

[FordSidiDMWM](../arbacc/accelerators/ford_sidi_wm_1987.py)

Преобразование d⁽ᵐ⁾ Сиди. A_R=d+Σⱼ RʲΔʲA[R−1] Σᵢ bⱼᵢ/(R+α)ⁱ, j=1…m. Искомая оценка — свободный коэффициент d.

[Ford & Sidi, An algorithm for a generalization of the Richardson extrapolation process, SIAM J. Numer. Anal. 24 (1987), 1212-1232](https://doi.org/10.1137/0724080), appendix B.

`literature_family` · Ford-Sidi d example via W^(m) recursion.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `3` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `m` | int | `2` | ≥1 | Число разностей, от 1 до 8. |
| `grid` | enum | `"linear"` | `linear`, `stride`, `geometric` | Закон расположения индексов выборки. |
| `stride` | int | `2` | ≥1 | Положительный целочисленный шаг выборки в исходных индексах. |
| `sigma` | str | `"1.3"` | см. описание | Отношение геометрической сетки, σ>1. |
| `pivot_tol` | str | `"auto"` | см. описание | Допуск для ведущего элемента или знаменателя, auto или конечное число ≥0. |

## `ford_sidi_wm`

[FordSidiWM](../arbacc/accelerators/ford_sidi_wm_1987.py)

Рекурсия W⁽ᵐ⁾ для sᵢ=S+Σcⱼgⱼ(i). Базис определяется степенями и логарифмическими множителями.

[Ford & Sidi, An algorithm for a generalization of the Richardson extrapolation process, SIAM J. Numer. Anal. 24 (1987), 1212-1232](https://doi.org/10.1137/0724080), section 4 and appendix B.

`literature_family` · Ford-Sidi W^(m) recurrence, generalized basis.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `3` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `exponents` | str | `"0.5,1.3"` | см. описание | От 1 до 12 показателей степенного базиса через запятую. |
| `log_powers` | str | `"0,0"` | см. описание | Показатели логарифмов через запятую, по одному на элемент exponents. |
| `shift` | str | `"2"` | см. описание | Положительный сдвиг индекса при построении узлов. |
| `pivot_tol` | str | `"auto"` | см. описание | Допуск для ведущего элемента или знаменателя, auto или конечное число ≥0. |

## `geometric_elimination`

[GeometricElimination](../arbacc/accelerators/geometric_elimination.py)

Геометрическая модель. На уровне r применяем (sₙ₊₁−hʳsₙ)/(1−hʳ), исключая ошибку h^(rn). Нулевые знаменатели недопустимы.

[A. Fdil, Some results on convergence acceleration for the E-algorithm, 1997](https://matwbn.icm.edu.pl/ksiazki/zm/zm24/zm2443.pdf), §1, с. 393–413.

`local_variant` · Factored geometric error basis with reciprocal scaling for growing powers.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥1, ≤20 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `ratio` | str | `"2"` | см. описание | Конечное h≠0. Для каждого уровня j нужно hʲ≠1. |

## `geometric_local`

[GeometricLocal](../arbacc/accelerators/geometric_local.py)

Оцениваем h=(s₂−s₁)/(s₁−s₀) на первых трёх точках. На следующих точках исключаем степени h по формуле (sₙ₊₁−hʳsₙ)/(1−hʳ). Требуются ненулевые знаменатели.

[A. Fdil, Some results on convergence acceleration for the E-algorithm, 1997](https://matwbn.icm.edu.pl/ksiazki/zm/zm24/zm2443.pdf), §1, с. 393–413.

`experimental_variant` · The disjoint three-sample ratio estimator is an ARBAC extension.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥1, ≤20 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |

## `germain_bonne`

[GermainBonne](../arbacc/accelerators/germain_bonne.py)

Коллокация по разностям. Решаем sᵢ=S+Σⱼcⱼ(Δsᵢ)ʲ для j=1…k. Идентификатор исторический, ссылка относится к интерполяции.

[NIST DLMF. Interpolation](https://dlmf.nist.gov/3.3), §3.3(i), модель интерполяции по узлам Δs реализована в ARBAC.

`literature_family` · Collocation in powers of the first forward difference.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `solver` | enum | `"gauss_jordan"` | `gauss_jordan`, `auto`, `qr`, `svd`, `arb_lu`, `arb_precond`, `scaled_qr`, `scaled_svd`, `tsvd`, `scaled_tsvd` | Алгоритм решения системы. Доступность зависит от числового типа и поддержки интервальной арифметики. |

## `gray_g`

[GrayG](../arbacc/accelerators/gray_g.py)

G-преобразование. В системе sᵢ=S+Σⱼcⱼxᵢ₊ⱼ используются сдвиги вспомогательной последовательности x, 0≤j<k.

[H. L. Gray, T. A. Atchison, G. V. McWilliams. Higher Order G-Transformation. SIAM J. Numer. Anal. 8 (1971)](https://doi.org/10.1137/0708037), с. 365–381.

`literature_family` · G transformation with user-supplied auxiliary sequence.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `solver` | enum | `"gauss_jordan"` | `gauss_jordan`, `auto`, `qr`, `svd`, `arb_lu`, `arb_precond`, `scaled_qr`, `scaled_svd`, `tsvd`, `scaled_tsvd` | Алгоритм решения системы. Доступность зависит от числового типа и поддержки интервальной арифметики. |
| `auxiliary` | str | `""` | см. описание | Вспомогательные числа через запятую. Нужно не меньше n+2·order значений. |

## `homeier_f`

[HomeierF](../arbacc/accelerators/homeier.py)

F-преобразование. Начальные строки s/ω и 1/ω делятся на xᵢ−1. На уровне r≥1 обновляем vᵢ ← ((xᵢ₊ᵣ+r−2)vᵢ₊₁−(xᵢ+r−2)vᵢ)/(xᵢ₊ᵣ−xᵢ). Берём отношение результатов.

[H. H. H. Homeier. Scalar Levin-Type Sequence Transformations. J. Comput. Appl. Math. 122 (2000), 81–147](https://arxiv.org/pdf/math/0005209#page=22), Eqs. (140), (194)-(198), PDF с. 22, 29–30.

`literature_family` · F construction per the cited Homeier formulas.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `beta` | str | `"1"` | см. описание | Положительный сдвиг β в весах или узлах. |
| `remainder` | enum | `"next"` | `next`, `t`, `u`, `v`, `v_shift` | Модель остатка ω. В местах деления ω должна быть ненулевой. |
| `omega_expression` | str | `""` | см. описание | Выражение для остатка ω от индекса, начиная с нуля. |
| `omega_values` | str | `""` | см. описание | Значения остатка ω через запятую без пропусков. |
| `omega_csv` | file | `""` | см. описание | Путь к CSV для остатка ω. |
| `omega_column` | str | `""` | см. описание | Заголовок столбца остатка ω. Пусто — первый столбец без заголовка. |
| `grid_shift` | str | `"4"` | см. описание | Сдвиг аргумента узлов. Для F требуется >1, для классического ρ положительный. |
| `grid_scale` | str | `"1"` | см. описание | Положительный масштаб сетки. Требуются строго возрастающие узлы. |
| `grid_power` | int | `1` | ≥1 | Положительная целая степень в формуле узлов. |
| `grid_expression` | str | `""` | см. описание | Выражение для узлов сетки от индекса, начиная с нуля. |
| `grid_values` | str | `""` | см. описание | Значения узлов сетки через запятую без пропусков. |
| `grid_csv` | file | `""` | см. описание | Путь к CSV для узлов сетки. |
| `grid_column` | str | `""` | см. описание | Заголовок столбца узлов сетки. Пусто — первый столбец без заголовка. |

## `homeier_h`

[HomeierH](../arbacc/accelerators/homeier.py)

H-преобразование. Строки s/ω и 1/ω делятся на t=i+β. На уровне r≥1 новая ячейка равна t·vᵢ−2cos(α)(t+r)vᵢ₊₁+(t+2r)vᵢ₊₂. Итог — отношение преобразованных строк.

[H. H. H. Homeier. Scalar Levin-Type Sequence Transformations. J. Comput. Appl. Math. 122 (2000), 81–147](https://arxiv.org/pdf/math/0005209#page=24), Eqs. (155)-(158), PDF с. 24.

`literature_family` · H construction per the cited Homeier formulas.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `beta` | str | `"1"` | см. описание | Положительный сдвиг β в весах или узлах. |
| `remainder` | enum | `"next"` | `next`, `t`, `u`, `v`, `v_shift` | Модель остатка ω. В местах деления ω должна быть ненулевой. |
| `omega_expression` | str | `""` | см. описание | Выражение для остатка ω от индекса, начиная с нуля. |
| `omega_values` | str | `""` | см. описание | Значения остатка ω через запятую без пропусков. |
| `omega_csv` | file | `""` | см. описание | Путь к CSV для остатка ω. |
| `omega_column` | str | `""` | см. описание | Заголовок столбца остатка ω. Пусто — первый столбец без заголовка. |
| `alpha` | str | `"pi/4"` | см. описание | Угол в радианах, cos α≠±1. Поддерживается строка pi/4. |

## `homeier_h_generalized`

[HomeierGeneralH](../arbacc/accelerators/homeier_extended.py)

Обобщённое H. Для оператора сдвига E строим P(E)=∏(E−r)∏(E²−2cos(θ)E+1). К строкам s/ω и 1/ω после умножения на (i+β)^(k−1) применяем P(E)ᵏ и делим результаты. Нужен хотя бы один корень или угол.

[H. H. H. Homeier. Scalar Levin-Type Sequence Transformations. J. Comput. Appl. Math. 122 (2000), 81–147](https://arxiv.org/pdf/math/0005209#page=24), Eqs. (160)–(163), PDF с. 24–25.

`literature_family` · Real roots and conjugate unit-circle pairs; direct polynomial formula (161).

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `beta` | str | `"1"` | см. описание | Положительный сдвиг β в весах или узлах. |
| `remainder` | enum | `"next"` | `next`, `t`, `u`, `v`, `v_shift` | Модель остатка ω. В местах деления ω должна быть ненулевой. |
| `omega_expression` | str | `""` | см. описание | Выражение для остатка ω от индекса, начиная с нуля. |
| `omega_values` | str | `""` | см. описание | Значения остатка ω через запятую без пропусков. |
| `omega_csv` | file | `""` | см. описание | Путь к CSV для остатка ω. |
| `omega_column` | str | `""` | см. описание | Заголовок столбца остатка ω. Пусто — первый столбец без заголовка. |
| `real_roots` | str | `""` | см. описание | Вещественные корни полинома через запятую. |
| `angles` | str | `"0.7"` | см. описание | Углы сопряжённых корней в радианах через запятую. |

## `homeier_i`

[HomeierI](../arbacc/accelerators/homeier_extended.py)

I-преобразование. К строкам s/ω и 1/ω применяем vᵢ ← (vᵢ−2cos(α)vᵢ₊₁+vᵢ₊₂)/δᵢ. Результат — отношение преобразованных строк.

[H. H. H. Homeier. Scalar Levin-Type Sequence Transformations. J. Comput. Appl. Math. 122 (2000), 81–147](https://arxiv.org/pdf/math/0005209#page=8), Eqs. (35), (164)–(166), PDF с. 8, 25.

`literature_family` · Generalized second difference with fixed cosine frequency.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `beta` | str | `"1"` | см. описание | Положительный сдвиг β в весах или узлах. |
| `remainder` | enum | `"next"` | `next`, `t`, `u`, `v`, `v_shift` | Модель остатка ω. В местах деления ω должна быть ненулевой. |
| `omega_expression` | str | `""` | см. описание | Выражение для остатка ω от индекса, начиная с нуля. |
| `omega_values` | str | `""` | см. описание | Значения остатка ω через запятую без пропусков. |
| `omega_csv` | file | `""` | см. описание | Путь к CSV для остатка ω. |
| `omega_column` | str | `""` | см. описание | Заголовок столбца остатка ω. Пусто — первый столбец без заголовка. |
| `delta_expression` | str | `""` | см. описание | Выражение для делителя δ от индекса, начиная с нуля. |
| `delta_values` | str | `""` | см. описание | Значения делителя δ через запятую без пропусков. |
| `delta_csv` | file | `""` | см. описание | Путь к CSV для делителя δ. |
| `delta_column` | str | `""` | см. описание | Заголовок столбца делителя δ. Пусто — первый столбец без заголовка. |
| `alpha` | str | `"0.7"` | см. описание | Угол в радианах в коэффициенте −2cos α. |

## `homeier_j`

[HomeierJ](../arbacc/accelerators/final_catalogue.py)

J-преобразование. Начальные строки s/ω и 1/ω обрабатываются одинаково. Один шаг заменяет vᵢ на (vᵢ₊₁−vᵢ)/δᵢ. Итог — частное первых элементов.

[H. H. H. Homeier. Scalar Levin-Type Sequence Transformations. J. Comput. Appl. Math. 122 (2000), 81–147](https://arxiv.org/pdf/math/0005209#page=8), Eqs. (33), (94), PDF с. 8, 15.

`literature_family` · Generalized J difference construction.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `beta` | str | `"1"` | см. описание | Положительный сдвиг β в весах или узлах. |
| `remainder` | enum | `"next"` | `next`, `t`, `u`, `v`, `v_shift` | Модель остатка ω. В местах деления ω должна быть ненулевой. |
| `omega_expression` | str | `""` | см. описание | Выражение для остатка ω от индекса, начиная с нуля. |
| `omega_values` | str | `""` | см. описание | Значения остатка ω через запятую без пропусков. |
| `omega_csv` | file | `""` | см. описание | Путь к CSV для остатка ω. |
| `omega_column` | str | `""` | см. описание | Заголовок столбца остатка ω. Пусто — первый столбец без заголовка. |
| `max_order` | int | `30` | ≥1 | Верхнее ограничение вычисляемого порядка, не ниже order. |
| `safeguard` | str | `"1e-12"` | см. описание | Относительный порог защиты делителя, 0≤safeguard<1. |
| `delta_mode` | enum | `"constant"` | `constant`, `pochhammer`, `power` | Закон построения делителя δ разностного оператора. |
| `delta_shift` | str | `"2"` | см. описание | Сдвиг аргумента δ, конечное число ≥0. Значения δ должны допускать деление. |
| `delta_power` | int | `2` | ≥1 | Целая степень в степенной модели δ. |
| `delta_expression` | str | `""` | см. описание | Выражение для делителя δ от индекса, начиная с нуля. |
| `delta_values` | str | `""` | см. описание | Значения делителя δ через запятую без пропусков. |
| `delta_csv` | file | `""` | см. описание | Путь к CSV для делителя δ. |
| `delta_column` | str | `""` | см. описание | Заголовок столбца делителя δ. Пусто — первый столбец без заголовка. |

## `homeier_jd`

[HomeierJD](../arbacc/accelerators/homeier_extended.py)

J с разностью второго порядка. К строкам s/ω и 1/ω применяем vᵢ ← (vᵢ−2vᵢ₊₁+vᵢ₊₂)/δᵢ. При δ=1 получается Драммонд порядка 2k.

[H. H. H. Homeier. Scalar Levin-Type Sequence Transformations. J. Comput. Appl. Math. 122 (2000), 81–147](https://arxiv.org/pdf/math/0005209#page=8), Eqs. (34), (150)–(152), PDF с. 8, 23.

`literature_family` · Second generalized differences; delta=1 reduces to Drummond order 2k.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `beta` | str | `"1"` | см. описание | Положительный сдвиг β в весах или узлах. |
| `remainder` | enum | `"next"` | `next`, `t`, `u`, `v`, `v_shift` | Модель остатка ω. В местах деления ω должна быть ненулевой. |
| `omega_expression` | str | `""` | см. описание | Выражение для остатка ω от индекса, начиная с нуля. |
| `omega_values` | str | `""` | см. описание | Значения остатка ω через запятую без пропусков. |
| `omega_csv` | file | `""` | см. описание | Путь к CSV для остатка ω. |
| `omega_column` | str | `""` | см. описание | Заголовок столбца остатка ω. Пусто — первый столбец без заголовка. |
| `delta_expression` | str | `""` | см. описание | Выражение для делителя δ от индекса, начиная с нуля. |
| `delta_values` | str | `""` | см. описание | Значения делителя δ через запятую без пропусков. |
| `delta_csv` | file | `""` | см. описание | Путь к CSV для делителя δ. |
| `delta_column` | str | `""` | см. описание | Заголовок столбца делителя δ. Пусто — первый столбец без заголовка. |

## `homeier_k`

[HomeierK](../arbacc/accelerators/homeier_extended.py)

K-преобразование. Обе строки s/ω и 1/ω сворачиваются по формуле (ζ₀vᵢ+ζ₁vᵢ₊₁+ζ₂vᵢ₊₂)/δᵢ. Коэффициенты задают явно или получают векторным произведением троек P и Q.

[H. H. H. Homeier. Scalar Levin-Type Sequence Transformations. J. Comput. Appl. Math. 122 (2000), 81–147](https://arxiv.org/pdf/math/0005209#page=8), Eqs. (36), (171)–(175), PDF с. 8, 26.

`literature_family` · Cross product supplies a three-term recurrence; explicit coefficients preserve user normalization.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `beta` | str | `"1"` | см. описание | Положительный сдвиг β в весах или узлах. |
| `remainder` | enum | `"next"` | `next`, `t`, `u`, `v`, `v_shift` | Модель остатка ω. В местах деления ω должна быть ненулевой. |
| `omega_expression` | str | `""` | см. описание | Выражение для остатка ω от индекса, начиная с нуля. |
| `omega_values` | str | `""` | см. описание | Значения остатка ω через запятую без пропусков. |
| `omega_csv` | file | `""` | см. описание | Путь к CSV для остатка ω. |
| `omega_column` | str | `""` | см. описание | Заголовок столбца остатка ω. Пусто — первый столбец без заголовка. |
| `delta_expression` | str | `""` | см. описание | Выражение для делителя δ от индекса, начиная с нуля. |
| `delta_values` | str | `""` | см. описание | Значения делителя δ через запятую без пропусков. |
| `delta_csv` | file | `""` | см. описание | Путь к CSV для делителя δ. |
| `delta_column` | str | `""` | см. описание | Заголовок столбца делителя δ. Пусто — первый столбец без заголовка. |
| `basis_preset` | enum | `"sin_cos"` | `sin_cos`, `power_pair`, `exponential_pair`, `custom`, `coefficients` | Готовая пара функций либо режим пользовательских данных. |
| `alpha` | str | `"0.7"` | см. описание | Угловая частота готового базиса sin_cos, радиан на шаг. |
| `p_expression` | str | `""` | см. описание | Выражение для базиса P от индекса, начиная с нуля. |
| `p_values` | str | `""` | см. описание | Значения базиса P через запятую без пропусков. |
| `p_csv` | file | `""` | см. описание | Путь к CSV для базиса P. |
| `p_column` | str | `""` | см. описание | Заголовок столбца базиса P. Пусто — первый столбец без заголовка. |
| `q_expression` | str | `""` | см. описание | Выражение для последовательности Q или множителей q от индекса, начиная с нуля. |
| `q_values` | str | `""` | см. описание | Значения последовательности Q или множителей q через запятую без пропусков. |
| `q_csv` | file | `""` | см. описание | Путь к CSV для последовательности Q или множителей q. |
| `q_column` | str | `""` | см. описание | Заголовок столбца последовательности Q или множителей q. Пусто — первый столбец без заголовка. |
| `zeta0_expression` | str | `""` | см. описание | Выражение для коэффициента ζ₀ от индекса, начиная с нуля. |
| `zeta0_values` | str | `""` | см. описание | Значения коэффициента ζ₀ через запятую без пропусков. |
| `zeta0_csv` | file | `""` | см. описание | Путь к CSV для коэффициента ζ₀. |
| `zeta0_column` | str | `""` | см. описание | Заголовок столбца коэффициента ζ₀. Пусто — первый столбец без заголовка. |
| `zeta1_expression` | str | `""` | см. описание | Выражение для коэффициента ζ₁ от индекса, начиная с нуля. |
| `zeta1_values` | str | `""` | см. описание | Значения коэффициента ζ₁ через запятую без пропусков. |
| `zeta1_csv` | file | `""` | см. описание | Путь к CSV для коэффициента ζ₁. |
| `zeta1_column` | str | `""` | см. описание | Заголовок столбца коэффициента ζ₁. Пусто — первый столбец без заголовка. |
| `zeta2_expression` | str | `""` | см. описание | Выражение для коэффициента ζ₂ от индекса, начиная с нуля. |
| `zeta2_values` | str | `""` | см. описание | Значения коэффициента ζ₂ через запятую без пропусков. |
| `zeta2_csv` | file | `""` | см. описание | Путь к CSV для коэффициента ζ₂. |
| `zeta2_column` | str | `""` | см. описание | Заголовок столбца коэффициента ζ₂. Пусто — первый столбец без заголовка. |

## `homeier_pj`

[HomeierPJ](../arbacc/accelerators/homeier.py)

pJ. На уровне r с нуля заменяем vᵢ на vᵢ₊₁−ψvᵢ для строк s/ω и 1/ω. Здесь ψ=∏ⱼ tⱼ/(tⱼ+2), tⱼ=i+r−1+β+(p−2)j, 0≤j<r. Пустое произведение равно 1.

[H. H. H. Homeier. Scalar Levin-Type Sequence Transformations. J. Comput. Appl. Math. 122 (2000), 81–147](https://arxiv.org/pdf/math/0005209#page=15), Eqs. (94), (105)-(108), PDF с. 15, 18.

`literature_family` · pJ variant; special p=2 numerical pathway.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `beta` | str | `"1"` | см. описание | Положительный сдвиг β в весах или узлах. |
| `remainder` | enum | `"next"` | `next`, `t`, `u`, `v`, `v_shift` | Модель остатка ω. В местах деления ω должна быть ненулевой. |
| `omega_expression` | str | `""` | см. описание | Выражение для остатка ω от индекса, начиная с нуля. |
| `omega_values` | str | `""` | см. описание | Значения остатка ω через запятую без пропусков. |
| `omega_csv` | file | `""` | см. описание | Путь к CSV для остатка ω. |
| `omega_column` | str | `""` | см. описание | Заголовок столбца остатка ω. Пусто — первый столбец без заголовка. |
| `p` | int | `2` | ≥1 | Положительный целочисленный параметр рекурсии pJ. |

## `iterated_aitken`

[IteratedAitken](../arbacc/accelerators/additional_transforms.py)

Итерации Эйткена. На каждом уровне применяем vᵢ ← vᵢ−(Δvᵢ)²/Δ²vᵢ ко всем соседним тройкам. Каждый уровень уменьшает длину строки на два.

[E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371](https://arxiv.org/pdf/math/0306302#page=32), (5.1-15a,b), PDF с. 32–33.

`literature_family` · Repeated Delta^2 transform; not identical to Shanks of the same order.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |

## `iterated_rho2`

[IteratedRho2](../arbacc/accelerators/iterated_rho2.py)

Итерация ρ₂. На уровне j≥1 берём T=s₁−2jxy/((2j−1)(y−x)), x=s₁−s₀, y=s₂−s₁.

[E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371](https://arxiv.org/pdf/math/0306302#page=41), (6.3-6b), PDF с. 41.

`literature_family` · Repeated rho_2 with a sliding triple.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |

## `levin`

[Levin](../arbacc/accelerators/direct.py)

Частное Левина Δᵏ(Ps/ω)/Δᵏ(P/ω), P(n)=(n+β)^(k−1). ω — оценка остатка.

[NIST Digital Library of Mathematical Functions](https://dlmf.nist.gov/3.9.E13), (3.9.13)–(3.9.14).

`literature_family` · Current implementation has configurable remainder estimates and beta.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `beta` | str | `"1"` | см. описание | Положительный сдвиг β в весах или узлах. |
| `remainder` | enum | `"next"` | `next`, `t`, `u`, `v`, `v_shift` | Модель остатка ω. В местах деления ω должна быть ненулевой. |

## `levin_l_ell`

[LevinLEll](../arbacc/accelerators/levin_l_ell.py)

Частное Левина Δᵏ(Ps/ω)/Δᵏ(P/ω), P(n)=(n+β)^(k−ℓ−1). ω — оценка остатка.

[E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371](https://arxiv.org/pdf/math/0306302#page=44), Eqs. (7.1-8), (7.1-9), PDF с. 44–45.

`literature_family` · Generalized remainder quotient with integer ell.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `beta` | str | `"1"` | см. описание | Положительный сдвиг β в весах или узлах. |
| `remainder` | enum | `"next"` | `next`, `t`, `u`, `v`, `v_shift` | Модель остатка ω. В местах деления ω должна быть ненулевой. |
| `ell` | int | `0` | ≥0 | Целый параметр ℓ≥0. При отрицательной длине факториала проверяйте отсутствие полюсов. |

## `levin_power_remainder`

[LevinPowerRemainder](../arbacc/accelerators/levin_power_remainder.py)

Степенная модель ARBAC. sₙ=S+ωₙΣⱼcⱼ(n+β)^(−jδ), δ=power_step.

[Levin, Development of non-linear transformations for improving convergence of sequences, Int. J. Comput. Math. 3 (1973)](https://doi.org/10.1080/00207167308803075), Levin family; remainder estimates.

`local_extension` · Independent power-model collocation with variable exponent; do not attribute generalized formula to Levin.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `beta` | str | `"1"` | см. описание | Положительный сдвиг β в весах или узлах. |
| `remainder` | enum | `"next"` | `next`, `t`, `u`, `v`, `v_shift` | Модель остатка ω. В местах деления ω должна быть ненулевой. |
| `power_step` | str | `"0.5"` | см. описание | Положительное приращение показателя обратных степеней. |
| `solver` | enum | `"gauss_jordan"` | `gauss_jordan`, `auto`, `qr`, `svd`, `arb_lu`, `arb_precond`, `scaled_qr`, `scaled_svd`, `tsvd`, `scaled_tsvd` | Алгоритм решения системы. Доступность зависит от числового типа и поддержки интервальной арифметики. |
| `pivot_tol` | str | `"auto"` | см. описание | Допуск для ведущего элемента или знаменателя, auto или конечное число ≥0. |

## `levin_sidi_m`

[LevinSidiM](../arbacc/accelerators/additional_transforms.py)

Взвешенное частное Δᵏ(Ps/ω)/Δᵏ(P/ω), P(n)=(−n−γ)_{k−1}. ω — оценка остатка. Индекс в фигурных скобках обозначает растущий факториал.

[E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371](https://arxiv.org/abs/math/0306302), (9.2-5), (9.2-6), PDF с. 68–69.

`legacy_name` · Historical C++ identifier; factorial Weniger M formula, not an independent Sidi algorithm.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `gamma` | str | `"100.5"` | см. описание | Сдвиг γ, конечный, положительный и не меньше order−1. |
| `remainder` | enum | `"next"` | `next`, `t`, `u`, `v`, `v_shift` | Модель остатка ω. В местах деления ω должна быть ненулевой. |

## `levin_sidi_s`

[LevinSidiS](../arbacc/accelerators/levin_sidi_s.py)

Взвешенное частное Δᵏ(Ps/ω)/Δᵏ(P/ω), P(n)=(n+β)_{k−1}. ω — оценка остатка. Индекс в фигурных скобках обозначает растущий факториал.

[E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371](https://arxiv.org/pdf/math/0306302#page=61), Eq. (8.2-7); Sec. 7.3 remainder estimates, PDF с. 61.

`legacy_name` · Weniger S factorial quotient, direct and finite difference evaluations. Legacy ID preserved; no attribution to Sidi Ch. 19.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `beta` | str | `"1"` | см. описание | Положительный сдвиг β в весах или узлах. |
| `remainder` | enum | `"u"` | `u`, `t`, `next`, `v`, `v_shift` | Модель остатка ω. В местах деления ω должна быть ненулевой. |
| `evaluation` | enum | `"direct"` | `direct`, `finite_difference` | Вычислительная схема одной и той же формулы. |

## `levin_strided`

[LevinStrided](../arbacc/accelerators/levin_strided.py)

Левин с шагом h=stride. T=Δₕᵏ(Ps/ω)/Δₕᵏ(P/ω), P(n)=(n+β)^(k−1). Оценки ω строятся из соседних исходных членов.

[NIST Digital Library of Mathematical Functions](https://dlmf.nist.gov/3.9.E13), (3.9.13)–(3.9.14).

`local_extension` · Step-h differences; consecutive original terms for omega.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `beta` | str | `"1"` | см. описание | Положительный сдвиг β в весах или узлах. |
| `remainder` | enum | `"next"` | `next`, `t`, `u`, `v`, `v_shift` | Модель остатка ω. В местах деления ω должна быть ненулевой. |
| `stride` | int | `2` | ≥1 | Положительный целочисленный шаг выборки в исходных индексах. |

## `lubkin_w`

[LubkinW](../arbacc/accelerators/iterated_transforms.py)

Итерация W Любкина на четвёрках. При x,y,z=Δs₀,Δs₁,Δs₂ оценка θ₂ равна s₁−xy(z−y)/(z(y−x)−x(z−y)).

[E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371](https://arxiv.org/pdf/math/0306302#page=83), section 10.3 (Lubkin W / theta_2 context), PDF с. 83.

`literature_family` · W transform; equivalent theta_2 rational expression in this implementation.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |

## `mobius_window`

[MobiusWindow](../arbacc/accelerators/mobius_window.py)

Модель Мёбиуса. Если sₙ₊₁=(a sₙ+b)/(c sₙ+d), то предел удовлетворяет cL²+(d−a)L−b=0.

[A. Einav, Complex Analysis II, Michaelmas Term](https://www.maths.dur.ac.uk/users/amit.einav/CA2/Lectures/CA2_michaelmas.pdf), Möbius transformations, Three points theorem and fixed points.

`experimental_variant` · The four-point fit, constrained three-point fit and branch choice are ARBAC extensions.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `branch` | enum | `"attracting"` | `attracting`, `repelling` | Правило выбора вещественной неподвижной точки. |
| `model` | enum | `"free"` | `free`, `reciprocal` | Тип дробно-линейной зависимости. |

## `mosig_michalski`

[MosigMichalski](../arbacc/accelerators/homeier_extended.py)

Взвешивание Мозига — Михальского. При r≥0 берём (vᵢ+ηvᵢ₊₁)/(1+η), где η=−(ωᵢ/ωᵢ₊₁)(xᵢ₊₁/xᵢ)^(2r). Сетка возрастает, xᵢ>1.

[H. H. H. Homeier. Scalar Levin-Type Sequence Transformations. J. Comput. Appl. Math. 122 (2000), 81–147](https://arxiv.org/pdf/math/0005209#page=21), Eqs. (137)–(139), PDF с. 21–22.

`literature_family` · Weighted averages with auxiliary grid >1, increasing, tending to infinity; special case of J.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `beta` | str | `"1"` | см. описание | Положительный сдвиг β в весах или узлах. |
| `remainder` | enum | `"next"` | `next`, `t`, `u`, `v`, `v_shift` | Модель остатка ω. В местах деления ω должна быть ненулевой. |
| `omega_expression` | str | `""` | см. описание | Выражение для остатка ω от индекса, начиная с нуля. |
| `omega_values` | str | `""` | см. описание | Значения остатка ω через запятую без пропусков. |
| `omega_csv` | file | `""` | см. описание | Путь к CSV для остатка ω. |
| `omega_column` | str | `""` | см. описание | Заголовок столбца остатка ω. Пусто — первый столбец без заголовка. |
| `grid_shift` | str | `"4"` | см. описание | Сдвиг аргумента узлов. Для F требуется >1, для классического ρ положительный. |
| `grid_scale` | str | `"1"` | см. описание | Положительный масштаб сетки. Требуются строго возрастающие узлы. |
| `grid_power` | int | `1` | ≥1 | Положительная целая степень в формуле узлов. |
| `grid_expression` | str | `""` | см. описание | Выражение для узлов сетки от индекса, начиная с нуля. |
| `grid_values` | str | `""` | см. описание | Значения узлов сетки через запятую без пропусков. |
| `grid_csv` | file | `""` | см. описание | Путь к CSV для узлов сетки. |
| `grid_column` | str | `""` | см. описание | Заголовок столбца узлов сетки. Пусто — первый столбец без заголовка. |

## `osada_generalized_rho`

[OsadaGeneralizedRho](../arbacc/accelerators/osada_rho.py)

Обобщённый ρ Осады. ρ[j,n]=ρ[j−2,n+1]+(j−1−α)/Δρ[j−1,n]. При α=−1 получаем равномерную сетку Винна.

[Osada, A convergence acceleration method for some logarithmically convergent sequences, SIAM J. Numer. Anal. 27 (1990), 178-189](https://doi.org/10.1137/0727012), Eq. (3.1).

`literature_family` · Generalized rho, including parameter specialization to classical rho.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `alpha` | str | `"-1"` | см. описание | Конечный параметр числителя ρ, −1 даёт классическую рекурсию. |

## `osada_rho_automatic`

[OsadaRhoAutomatic](../arbacc/accelerators/strict_classics.py)

Автоматический ρ Осады. В таблице с S₀=0 показатель θ уточняется по префиксу, числитель рекурсии равен j−1−θ для столбца j. Выбор ответа зависит от чётности N.

[Osada, SIAM J. Numer. Anal. 27 (1990) 178-189](https://doi.org/10.1137/0727012), (6.1),(6.2), pp. 187–188, Table 6.

`literature_family` · Original prefix automatic rho, includes S_0=0 and parity-dependent exponent and output.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `tolerance` | str | `"1e-8"` | см. описание | Положительный абсолютный допуск для соседних оценок. |

## `osada_rho_safe`

[OsadaRhoSafe](../arbacc/accelerators/osada_extended.py)

Обобщённый ρ Осады. ρ[j,n]=ρ[j−2,n+1]+(j−1−α)/Δρ[j−1,n]. При α=−1 получаем равномерную сетку Винна.

[Osada, A convergence acceleration method for some logarithmically convergent sequences, SIAM J. Numer. Anal. 27 (1990), 178-189](https://doi.org/10.1137/0727012), Eq. (3.1).

`local_variant` · Published generalized rho recurrence plus local last-valid-row recovery.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `3` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `alpha` | str | `"-1"` | см. описание | Конечный параметр числителя ρ, −1 даёт классическую рекурсию. |
| `on_singular` | enum | `"lower_order"` | `raise`, `lower_order` | Прервать расчёт или перейти к меньшему порядку при вырождении. |
| `pivot_tol` | str | `"auto"` | см. описание | Допуск для ведущего элемента или знаменателя, auto или конечное число ≥0. |

## `osada_rho_theta_estimated`

[OsadaRhoThetaEstimated](../arbacc/accelerators/osada_extended.py)

Обобщённый ρ Осады. ρ[j,n]=ρ[j−2,n+1]+(j−1−α)/Δρ[j−1,n]. При α=−1 получаем равномерную сетку Винна.

[Osada, A convergence acceleration method for some logarithmically convergent sequences, SIAM J. Numer. Anal. 27 (1990), 178-189](https://doi.org/10.1137/0727012), Eq. (5.1) + Eq. (3.1).

`local_variant` · Two-stage exponent estimate is NOT literal published automatic algorithm (6.1).

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `theta_order` | int | `1` | ≥0 | Порядок предварительной оценки показателя. |
| `theta_min` | str | `"-20"` | см. описание | Нижняя граница допустимого показателя, не выше theta_max. |
| `theta_max` | str | `"0"` | см. описание | Верхняя граница допустимого показателя, не ниже theta_min. |
| `on_singular` | enum | `"raise"` | `raise`, `lower_order` | Прервать расчёт или перейти к меньшему порядку при вырождении. |
| `pivot_tol` | str | `"auto"` | см. описание | Допуск для ведущего элемента или знаменателя, auto или конечное число ≥0. |
| `on_invalid` | enum | `"report"` | `raise`, `report` | Действие при недопустимой оценке показателя. |

## `overholt`

[Overholt](../arbacc/accelerators/iterated_transforms.py)

Итерация Оверхольта. На уровне j≥1 берём (aʲv₁−bʲv₀)/(aʲ−bʲ), где a и b — соседние члены исходного ряда, v₀ и v₁ — оценки прошлого уровня.

[H. H. H. Homeier. Scalar Levin-Type Sequence Transformations. J. Comput. Appl. Math. 122 (2000), 81–147](https://arxiv.org/pdf/math/0005209#page=12), (64), PDF с. 12.

`literature_family` · Overholt transformation; check window indexing against original.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |

## `rational_extrapolation`

[RationalExtrapolation](../arbacc/accelerators/rational_extrapolation.py)

Рациональная интерполяция. P(xᵢ)=sᵢQ(xᵢ), Q(0)=1, deg Q=q, deg P=k−q. Возвращаем P(0).

[W. H. Press et al. Numerical Recipes in C, 2nd ed.](https://cnl.gmu.edu/facility/NumericalRecipesinC.pdf#page=135), §3.2, (3.2.1), PDF с. 135. В ARBAC решается прямая система.

`literature_family` · Normalized rational interpolation evaluated at zero (direct system).

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `solver` | enum | `"gauss_jordan"` | `gauss_jordan`, `auto`, `qr`, `svd`, `arb_lu`, `arb_precond`, `scaled_qr`, `scaled_svd`, `tsvd`, `scaled_tsvd` | Алгоритм решения системы. Доступность зависит от числового типа и поддержки интервальной арифметики. |
| `q` | int | `1` | ≥0 | Целая степень знаменателя от 0 до order. |
| `nodes` | str | `""` | см. описание | Узлы через запятую, без повторений. Пустая строка выбирает встроенную сетку. |

## `richardson`

[Richardson](../arbacc/accelerators/direct.py)

Таблица Ричардсона для отношения 1/4. На уровне j поправка к правой оценке равна (s₁−s₀)/(4ʲ−1).

[Sidi, Practical Extrapolation Methods (2003)](https://doi.org/10.1017/CBO9780511546815), ch. 1 (Richardson extrapolation).

`local_variant` · Specialized Romberg-style error grid with ratio 1/4; not generic Richardson.

Настраиваемых параметров нет.

## `richardson_geometric`

[RichardsonGeometric](../arbacc/accelerators/richardson_geometric.py)

Ричардсон на геометрической сетке. Tⱼ=(s₁−qʲs₀)/(1−qʲ) для уровня j≥1.

[A. Sidi, Practical Extrapolation Methods (2003)](https://doi.org/10.1017/CBO9780511546815), Chapter 1.

`local_variant` · Moving window with errors in powers of q^n.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `ratio` | str | `"0.25"` | см. описание | Отношение q между узлами, 0<q<1. |

## `richardson_inverse_power`

[RichardsonInversePower](../arbacc/accelerators/richardson_inverse_power.py)

Ричардсон на узлах xᵢ=(i+β)^(−p). Значение P(0) интерполяционного полинома даёт оценку предела.

[A. Sidi, Practical Extrapolation Methods (2003)](https://doi.org/10.1017/CBO9780511546815), Chapter 1.

`local_variant` · Polynomial Richardson on inverse-power nodes.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `power` | str | `"1"` | см. описание | Положительная степень обратной сетки. |
| `beta` | str | `"1"` | см. описание | Положительный сдвиг β в весах или узлах. |

## `shanks`

[Shanks](../arbacc/accelerators/direct.py)

Шенкс. T=Hₖ₊₁(s)/Hₖ(Δ²s), где Hᵣ(u)=det(u[n+i+j]) для 0≤i,j<r.

[NIST Digital Library of Mathematical Functions](https://dlmf.nist.gov/3.9.E9), (3.9.9)–(3.9.10).

`literature_family` · Hankel determinant Shanks transformation; independently see DLMF 3.9(iv).

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |

## `sidi_adaptive`

[AdaptiveSidi](../arbacc/accelerators/sidi_adaptive.py)

Преобразование d⁽ᵐ⁾ Сиди. A_R=d+Σⱼ RʲΔʲA[R−1] Σᵢ bⱼᵢ/(R+α)ⁱ, j=1…m. Искомая оценка — свободный коэффициент d.

[A. Sidi, Practical Extrapolation Methods (2003)](https://doi.org/10.1017/CBO9780511546815), определение 6.2.2, (6.2.3).

`experimental_variant` · Right-aligned adaptive retries are an ARBAC extension.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `m` | int | `2` | ≥1 | Число семейств разностей в модели d⁽ᵐ⁾. |
| `alpha` | str | `"0"` | см. описание | Конечный сдвиг α. Для d⁽ᵐ⁾ требуется R+α≠0 на каждом узле. |
| `solver` | enum | `"gauss_jordan"` | `gauss_jordan`, `auto`, `qr`, `svd`, `arb_lu`, `arb_precond`, `scaled_qr`, `scaled_svd`, `tsvd`, `scaled_tsvd` | Алгоритм решения системы. Доступность зависит от числового типа и поддержки интервальной арифметики. |
| `diagnostics` | enum | `"off"` | `off`, `on` | Сохранение дополнительных сведений о решении системы. |
| `orders` | str | `""` | см. описание | Список из m целых ≥0 через запятую с суммой order. Пустая строка распределяет порядок равномерно. |
| `on_exhaustion` | enum | `"raise"` | `raise`, `continue` | Действие после исчерпания допустимых порядков. |

## `sidi_d_m`

[SidiDM](../arbacc/accelerators/sidi_d_m.py)

Преобразование d⁽ᵐ⁾ Сиди. A_R=d+Σⱼ RʲΔʲA[R−1] Σᵢ bⱼᵢ/(R+α)ⁱ, j=1…m. Искомая оценка — свободный коэффициент d.

[Sidi, Practical Extrapolation Methods: Theory and Applications (2003)](https://doi.org/10.1017/CBO9780511546815), определение 6.2.2, (6.2.3).

`literature_family` · Direct d^(m) defining linear system, not optimized W^(m).

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `m` | int | `2` | ≥1 | Число семейств разностей в модели d⁽ᵐ⁾. |
| `alpha` | str | `"0"` | см. описание | Конечный сдвиг α. Для d⁽ᵐ⁾ требуется R+α≠0 на каждом узле. |
| `solver` | enum | `"gauss_jordan"` | `gauss_jordan`, `auto`, `qr`, `svd`, `arb_lu`, `arb_precond`, `scaled_qr`, `scaled_svd`, `tsvd`, `scaled_tsvd` | Алгоритм решения системы. Доступность зависит от числового типа и поддержки интервальной арифметики. |
| `diagnostics` | enum | `"off"` | `off`, `on` | Сохранение дополнительных сведений о решении системы. |
| `orders` | str | `""` | см. описание | Список из m целых ≥0 через запятую с суммой order. Пустая строка распределяет порядок равномерно. |

## `sidi_d_m_e_recursive`

[SidiDMRecursiveE](../arbacc/accelerators/sidi_d_m_e_recursive.py)

Преобразование d⁽ᵐ⁾ Сиди. A_R=d+Σⱼ RʲΔʲA[R−1] Σᵢ bⱼᵢ/(R+α)ⁱ, j=1…m. Искомая оценка — свободный коэффициент d.

[Sidi, Practical Extrapolation Methods: Theory and Applications (2003)](https://doi.org/10.1017/CBO9780511546815), определение 6.2.2, (6.2.3).

`implementation_variant` · Alternative E-recursive elimination for the same d^(m) system; not a new method.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `m` | int | `2` | ≥1 | Число семейств разностей в модели d⁽ᵐ⁾. |
| `alpha` | str | `"0"` | см. описание | Конечный сдвиг α. Для d⁽ᵐ⁾ требуется R+α≠0 на каждом узле. |
| `orders` | str | `""` | см. описание | Список из m целых ≥0 через запятую с суммой order. Пустая строка распределяет порядок равномерно. |
| `pivot_rel_tol` | str | `"auto"` | см. описание | Относительный порог проверки ведущего элемента, число ≥0 либо предусмотренный схемой автоматический режим. |

## `sidi_dm_strided`

[SidiDMStrided](../arbacc/accelerators/sidi_dm_strided.py)

Преобразование d⁽ᵐ⁾ Сиди. A_R=d+Σⱼ RʲΔʲA[R−1] Σᵢ bⱼᵢ/(R+α)ⁱ, j=1…m. Искомая оценка — свободный коэффициент d.

[Sidi, Practical Extrapolation Methods: Theory and Applications (2003)](https://doi.org/10.1017/CBO9780511546815), определение 6.2.2, (6.2.3).

`local_variant` · Nonuniform R_l sampling extension of the defining d^(m) system.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `3` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `m` | int | `2` | ≥1 | Число семейств разностей в модели d⁽ᵐ⁾. |
| `alpha` | str | `"0"` | см. описание | Конечный сдвиг α. Для d⁽ᵐ⁾ требуется R+α≠0 на каждом узле. |
| `orders` | str | `""` | см. описание | Список из m целых ≥0 через запятую с суммой order. Пустая строка распределяет порядок равномерно. |
| `stride` | int | `1` | ≥1 | Положительный целочисленный шаг выборки в исходных индексах. |
| `solver` | enum | `"gauss_jordan"` | `gauss_jordan`, `auto`, `qr`, `svd`, `arb_lu`, `arb_precond`, `scaled_qr`, `scaled_svd`, `tsvd`, `scaled_tsvd` | Алгоритм решения системы. Доступность зависит от числового типа и поддержки интервальной арифметики. |
| `diagnostics` | enum | `"off"` | `off`, `on` | Сохранение дополнительных сведений о решении системы. |
| `pivot_tol` | str | `"auto"` | см. описание | Допуск для ведущего элемента или знаменателя, auto или конечное число ≥0. |

## `sidi_joint`

[JointSidi](../arbacc/accelerators/sidi_joint.py)

Преобразование d⁽ᵐ⁾ Сиди. A_R=d+Σⱼ RʲΔʲA[R−1] Σᵢ bⱼᵢ/(R+α)ⁱ, j=1…m. Искомая оценка — свободный коэффициент d.

[A. Sidi, Practical Extrapolation Methods (2003)](https://doi.org/10.1017/CBO9780511546815), определение 6.2.2, (6.2.3).

`experimental_variant` · Point backends use right-aligned QR/SVD and TSVD with guards. Arb uses verified preconditioning or LU with decreasing order.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `3` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `m` | int | `2` | ≥1 | Число семейств разностей в модели d⁽ᵐ⁾. |
| `alpha` | str | `"0"` | см. описание | Конечный сдвиг α. Для d⁽ᵐ⁾ требуется R+α≠0 на каждом узле. |
| `stride` | int | `1` | ≥1 | Положительный целочисленный шаг выборки в исходных индексах. |
| `diagnostics` | enum | `"off"` | `off`, `on` | Сохранение дополнительных сведений о решении системы. |

## `theta_mesh`

[ThetaMesh](../arbacc/accelerators/theta_mesh.py)

θ Брезинского. В классическом варианте нечётный столбец использует 1/Δθ₂ⱼ. Поправка к θ₂ⱼ(n+1) равна Δθ₂ⱼ(n+1)·Δθ₂ⱼ₊₁(n+1)/Δ²θ₂ⱼ₊₁(n).

[E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371](https://arxiv.org/pdf/math/0306302#page=78), §10.1, (10.1-10a–c), PDF с. 78.

`literature_family` · Even columns on explicit or unit-spaced nodes.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `nodes` | str | `""` | см. описание | Узлы через запятую, без повторений. Пустая строка выбирает встроенную сетку. |

## `weniger`

[Weniger](../arbacc/accelerators/direct.py)

Взвешенное частное Δᵏ(Ps/ω)/Δᵏ(P/ω), P(n)=(n+β)_{k−1}. ω — оценка остатка. Индекс в фигурных скобках обозначает растущий факториал.

[NIST Digital Library of Mathematical Functions](https://dlmf.nist.gov/3.9.E16), (3.9.16).

`literature_family` · Factorial Levin-type transform; distinct parameter/remainder choices do not imply distinct methods.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `beta` | str | `"1"` | см. описание | Положительный сдвиг β в весах или узлах. |
| `remainder` | enum | `"next"` | `next`, `t`, `u`, `v`, `v_shift` | Модель остатка ω. В местах деления ω должна быть ненулевой. |

## `weniger_b`

[WenigerB](../arbacc/accelerators/weniger_b.py)

Итерация B. Пусть x,y,z — три последовательные разности. L=x²(z−y), R=y²(y−x). Новая оценка s₀+xL/(L−R).

[E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371](https://arxiv.org/pdf/math/0306302#page=88), Eq. (11.1-5), PDF с. 88.

`literature_family` · Weniger B four-point iteration.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |

## `weniger_c`

[WenigerC](../arbacc/accelerators/weniger_c.py)

Итерация C. Пусть x,y,z — три последовательные разности. L=y²(z−y), R=z²(y−x). Новая оценка s₂+zL/(L−R).

[E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371](https://arxiv.org/pdf/math/0306302#page=89), Eq. (11.1-12), PDF с. 89.

`literature_family` · Weniger C four-point iteration.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |

## `weniger_fractional_factorial`

[WenigerFractionalFactorial](../arbacc/accelerators/weniger_fractional_factorial.py)

Факториальная модель ARBAC. sₙ=S+ωₙΣⱼcⱼΓ(n+β)/Γ(n+β+jδ), δ=factorial_step.

[E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371](https://arxiv.org/abs/math/0306302), inverse-power and inverse-factorial Levin-type constructions.

`local_extension` · Fractional step in inverse-factorial basis is local generalization, not published Weniger formula.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `beta` | str | `"1"` | см. описание | Положительный сдвиг β в весах или узлах. |
| `remainder` | enum | `"next"` | `next`, `t`, `u`, `v`, `v_shift` | Модель остатка ω. В местах деления ω должна быть ненулевой. |
| `factorial_step` | str | `"0.5"` | см. описание | Положительный шаг аргумента Γ в базисе. |
| `solver` | enum | `"gauss_jordan"` | `gauss_jordan`, `auto`, `qr`, `svd`, `arb_lu`, `arb_precond`, `scaled_qr`, `scaled_svd`, `tsvd`, `scaled_tsvd` | Алгоритм решения системы. Доступность зависит от числового типа и поддержки интервальной арифметики. |
| `pivot_tol` | str | `"auto"` | см. описание | Допуск для ведущего элемента или знаменателя, auto или конечное число ≥0. |

## `weniger_lambda`

[WenigerLambda](../arbacc/accelerators/weniger_lambda.py)

Трёхточечная итерация. При x=Δs₀, y=Δs₁ вычисляем s₁−txy/((t+1)y−tx), t=β+n, j — уровень с нуля.

[E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371](https://arxiv.org/pdf/math/0306302#page=91), Eq. (11.2-1), PDF с. 91.

`literature_family` · lambda three-point iteration.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `beta` | str | `"1"` | см. описание | Положительный сдвиг β в весах или узлах. |

## `weniger_linear_f`

[WenigerLinearF](../arbacc/accelerators/weniger_linear_f.py)

Линейное F. Сумма wⱼsₙ₊ⱼ с wⱼ=(−1)^(k−j) C(k,j) (α+n+j)ₖ/k!, где (z)ₖ — растущий факториал.

[E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371](https://arxiv.org/pdf/math/0306302#page=63), section 8.4, PDF с. 63–64.

`literature_family` · Linear factorial finite-difference transform F.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `alpha` | str | `"1"` | см. описание | Конечный сдвиг α. Для d⁽ᵐ⁾ требуется R+α≠0 на каждом узле. |

## `weniger_linear_p`

[WenigerLinearP](../arbacc/accelerators/weniger_linear_p.py)

Линейное P. Сумма wⱼsₙ₊ⱼ с wⱼ=(−1)ʲ C(k,j) (−ζ−n−j)ₖ/k!, где (z)ₖ — растущий факториал.

[E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371](https://arxiv.org/pdf/math/0306302#page=71), section 9.4, PDF с. 71–73.

`literature_family` · Linear factorial finite-difference transform P.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `zeta` | str | `"1"` | см. описание | Вещественный сдвиг ζ в весах преобразования. |

## `weniger_m`

[WenigerM](../arbacc/accelerators/weniger_m_alias.py)

Взвешенное частное Δᵏ(Ps/ω)/Δᵏ(P/ω), P(n)=(−n−γ)_{k−1}. ω — оценка остатка. Индекс в фигурных скобках обозначает растущий факториал.

[E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371](https://arxiv.org/abs/math/0306302), (9.2-5), (9.2-6), PDF с. 68–69.

`alias` · Published-name alias for legacy levin_sidi_m; not an independent algorithm.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `gamma` | str | `"100.5"` | см. описание | Сдвиг γ, конечный, положительный и не меньше order−1. |
| `remainder` | enum | `"next"` | `next`, `t`, `u`, `v`, `v_shift` | Модель остатка ω. В местах деления ω должна быть ненулевой. |

## `weniger_m_ell`

[WenigerMEll](../arbacc/accelerators/weniger_m_ell.py)

Взвешенное частное Δᵏ(Ps/ω)/Δᵏ(P/ω), P(n)=(−n−γ+ℓ)_{k−ℓ−1}. ω — оценка остатка. Индекс в фигурных скобках обозначает растущий факториал.

[E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371](https://arxiv.org/pdf/math/0306302), Eqs. (9.2-7), (9.2-8), PDF с. 69.

`literature_family` · Generalized remainder quotient with integer ell.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `gamma` | str | `"100.5"` | см. описание | Сдвиг γ, конечный, положительный и не меньше order−1. |
| `remainder` | enum | `"next"` | `next`, `t`, `u`, `v`, `v_shift` | Модель остатка ω. В местах деления ω должна быть ненулевой. |
| `ell` | int | `0` | ≥0 | Целый параметр ℓ≥0. При отрицательной длине факториала проверяйте отсутствие полюсов. |

## `weniger_mu`

[WenigerMu](../arbacc/accelerators/weniger_mu.py)

Трёхточечная итерация. При x=Δs₀, y=Δs₁ вычисляем s₁−txy/((t+1)y−tx), t=ζ+n−j, j — уровень с нуля.

[E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371](https://arxiv.org/pdf/math/0306302#page=91), Eq. (11.2-3), PDF с. 91.

`literature_family` · mu three-point iteration.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `zeta` | str | `"1"` | см. описание | Вещественный сдвиг ζ в весах преобразования. |

## `weniger_s_ell`

[WenigerSEll](../arbacc/accelerators/weniger_s_ell.py)

Взвешенное частное Δᵏ(Ps/ω)/Δᵏ(P/ω), P(n)=(n+β+ℓ)_{k−ℓ−1}. ω — оценка остатка. Индекс в фигурных скобках обозначает растущий факториал.

[E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371](https://arxiv.org/pdf/math/0306302#page=61), Eqs. (8.2-8), (8.2-9), PDF с. 61.

`literature_family` · Generalized remainder quotient with integer ell.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `beta` | str | `"1"` | см. описание | Положительный сдвиг β в весах или узлах. |
| `remainder` | enum | `"next"` | `next`, `t`, `u`, `v`, `v_shift` | Модель остатка ω. В местах деления ω должна быть ненулевой. |
| `ell` | int | `0` | ≥0 | Целый параметр ℓ≥0. При отрицательной длине факториала проверяйте отсутствие полюсов. |

## `weniger_sigma`

[WenigerSigma](../arbacc/accelerators/weniger_sigma.py)

Трёхточечная итерация. При x=Δs₀, y=Δs₁ вычисляем s₁−txy/((t+1)y−tx), t=α+n+j, j — уровень с нуля.

[E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371](https://arxiv.org/pdf/math/0306302#page=91), Eq. (11.2-2), PDF с. 91.

`literature_family` · sigma three-point iteration.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `alpha` | str | `"1"` | см. описание | Конечный сдвиг α. Для d⁽ᵐ⁾ требуется R+α≠0 на каждом узле. |

## `weniger_strided`

[WenigerStrided](../arbacc/accelerators/weniger_strided.py)

Венигер с шагом h=stride. T=Δₕᵏ(Ps/ω)/Δₕᵏ(P/ω), P(n)=(n+β)_{k−1} — растущий факториал.

[NIST DLMF, Weniger factorial weights](https://dlmf.nist.gov/3.9.E16), 3.9.13 and 3.9.16.

`local_extension` · Evaluate the rising-factorial weights at spaced indices; h=1 recovers Weniger.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `beta` | str | `"1"` | см. описание | Положительный сдвиг β в весах или узлах. |
| `remainder` | enum | `"next"` | `next`, `t`, `u`, `v`, `v_shift` | Модель остатка ω. В местах деления ω должна быть ненулевой. |
| `stride` | int | `2` | ≥1 | Положительный целочисленный шаг выборки в исходных индексах. |

## `wimp_u`

[WimpU](../arbacc/accelerators/wimp_u.py)

Преобразование Вимпа. T=Σwᵣsᵣ₋₁/Σwᵣ с wᵣ=(−1)^(r+1)C(m,r)(λ+r)^(k+m), r=1…m.

[J. Wimp. Some transformations of monotone sequences. Math. Comp. 26 (1972), 251–254](https://doi.org/10.1090/S0025-5718-1972-0303674-X), p. 251, equations 1–2.

`literature_family` · Normalized Wimp U transform on the first m samples.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `lambda` | str | `"0"` | см. описание | Сдвиг λ основания в весах Вимпа. Сумма весов должна быть ненулевой. |

## `wynn_epsilon`

[WynnEpsilon](../arbacc/accelerators/wynn_epsilon.py)

ε Винна. ε[−1,n]=0, ε[0,n]=sₙ, ε[j+1,n]=ε[j−1,n+1]+1/Δε[j,n]. Оценки берут из чётных столбцов.

[NIST Digital Library of Mathematical Functions](https://dlmf.nist.gov/3.9.E11), (3.9.11).

`literature_family` · Wynn epsilon recursive table; local singularity fallback policy is separate.

Настраиваемых параметров нет.

## `wynn_epsilon_adaptive`

[WynnEpsilonAdaptive](../arbacc/accelerators/final_catalogue.py)

ε Винна. ε[−1,n]=0, ε[0,n]=sₙ, ε[j+1,n]=ε[j−1,n+1]+1/Δε[j,n]. Оценки берут из чётных столбцов.

[NIST Digital Library of Mathematical Functions](https://dlmf.nist.gov/3.9.E11), (3.9.11).

`local_variant` · Adaptive selection of available even columns is local stability policy.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `irregularity_threshold` | str | `"1e-4"` | см. описание | Положительный порог нерегулярности соседних элементов таблицы. |
| `tolerance` | str | `"auto"` | см. описание | Допуск для близких элементов. Для адаптивного ε допустимы auto или число из (0,1). |

## `wynn_epsilon_fixed`

[WynnEpsilonFixed](../arbacc/accelerators/additional_transforms.py)

ε Винна. ε[−1,n]=0, ε[0,n]=sₙ, ε[j+1,n]=ε[j−1,n+1]+1/Δε[j,n]. Оценки берут из чётных столбцов.

[NIST Digital Library of Mathematical Functions](https://dlmf.nist.gov/3.9.E11), (3.9.11).

`local_variant` · Fixed even-column/window evaluator; not an additional mathematical transformation.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |

## `wynn_epsilon_strict`

[WynnEpsilonStrict](../arbacc/accelerators/strict_classics.py)

ε Винна. ε[−1,n]=0, ε[0,n]=sₙ, ε[j+1,n]=ε[j−1,n+1]+1/Δε[j,n]. Оценки берут из чётных столбцов.

[NIST Digital Library of Mathematical Functions](https://dlmf.nist.gov/3.9.E11), (3.9.11).

`literature_family` · Fixed order, literal epsilon recursion, no substitution for undefined cells.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |

## `wynn_rho`

[WynnRho](../arbacc/accelerators/rho_theta.py)

ρ Винна. ρ[j+1,n]=ρ[j−1,n+1]+(x[n+j+1]−x[n])/Δρ[j,n] для обычной сетки. Начальные строки 0 и s.

[E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371](https://arxiv.org/pdf/math/0306302#page=38), section 6.2 (Wynn rho recurrence), PDF с. 38.

`literature_family` · Wynn rho recursion with configurable interpolation node grid.

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `order` | int | `2` | ≥0 | Порядок преобразования k, целое число. Нулевой порядок доступен при min=0. |
| `numerator` | str | `"classic"` | `classic`, `generalized`, `gamma_rho` | Формула числителя ρ. Параметрические режимы требуют стандартной сетки. |
| `gamma` | str | `"-1"` | см. описание | Конечный параметр γ числителя для обобщённого режима. |
| `rho` | str | `"1"` | см. описание | Конечный ненулевой коэффициент в числителе. |
| `grid_shift` | str | `"1"` | см. описание | Сдвиг аргумента узлов. Для F требуется >1, для классического ρ положительный. |
| `grid_power` | int | `1` | ≥1 | Положительная целая степень в формуле узлов. |
