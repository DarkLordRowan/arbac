# Сглаживание оценок

[Обозначения и правила чтения](README.md) · [Код](../arbacc/postprocess/README.md)

## `kolmogorov_zurbenko`

[KolmogorovZurbenko](../arbacc/postprocess/kolmogorov_zurbenko.py)

Фильтр Колмогорова — Зурбенко. KZ=Mʳ, M(x)ᵢ=Σⱼ₌₋ₕʰxᵢ₊ⱼ/(2h+1), r=passes. Нечётное окно ≥3. Каждый полный проход укорачивает ряд на 2h.

[Kolmogorov–Zurbenko (KZ) Filter, §2.1.1, PDF с. 4.](https://www.songxichen.com/Uploads/Files/Publication/Review_on_Air_Quality.pdf#page=4)

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `window` * | int | `5` | ≥3 | Число наблюдений в скользящем окне. |
| `passes` * | int | `2` | ≥1 | Число последовательных проходов усреднения. |

## `median`

[MedianFilter](../arbacc/postprocess/median.py)

Центрированная медиана yᵢ=med(xᵢ₋ₕ,…,xᵢ₊ₕ). Нечётное окно 2h+1≥3, для оценки нужны будущие точки.

[NIST/SEMATECH. Measures of Location, §1.3.5.1, определение статистики.](https://www.itl.nist.gov/div898/handbook/eda/section3/eda351.htm)

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `window` * | int | `5` | ≥3 | Число наблюдений в скользящем окне. |

## `savitzky_golay`

[SavitzkyGolay](../arbacc/postprocess/savitzky_golay.py)

Сглаживание Савицкого — Голея. В окне w=2h+1 минимизируем Σⱼ(xᵢ₊ⱼ−P(j))², возвращаем P(0). Требуется нечётное w≥3 и 0≤order≤w−2.

A. Savitzky, M. J. E. Golay. Smoothing and Differentiation of Data by Simplified Least
Squares Procedures. Anal. Chem. 36 (1964), с. 1627–1639.
https://doi.org/10.1021/ac60214a047

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `window` * | int | `7` | ≥3 | Число наблюдений в скользящем окне. |
| `order` * | int | `2` | ≥0 | Степень полинома от 0 до window−2. |

## `trailing_mean`

[TrailingMean](../arbacc/postprocess/trailing.py)

Среднее yᵢ=Σⱼ₌₀^(w−1)xᵢ₋ⱼ/w по последним w отсчётам, i≥w−1.

[NIST/SEMATECH. Measures of Location, §1.3.5.1, определение статистики.](https://www.itl.nist.gov/div898/handbook/eda/section3/eda351.htm)

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `window` | int | `3` | ≥1 | Число наблюдений в скользящем окне. |

## `trailing_median`

[TrailingMedian](../arbacc/postprocess/trailing.py)

Медиана yᵢ=med(xᵢ₋w₊₁,…,xᵢ) по полному нечётному окну w≥1.

[NIST/SEMATECH. Measures of Location, §1.3.5.1, определение статистики.](https://www.itl.nist.gov/div898/handbook/eda/section3/eda351.htm)

| Параметр | Тип | По умолчанию | Границы или варианты | Смысл и дополнительные условия |
|---|---|---|---|---|
| `window` | int | `3` | ≥1 | Число наблюдений в скользящем окне. |
