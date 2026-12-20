"""Truncated odd Hilbert FIR on causal residuals. Display at the filter center."""

from arbacc.core.registry import register
from ._causal import CausalBand


@register("envelopes", "hilbert")
class HilbertSliding(CausalBand):
    """Полоса c±√(r²+H²), r=x−c. Ядро H на нечётных сдвигах j равно 2/(πj), на чётных нуль.
    Нечётное окно w даёт задержку ⌊w/2⌋.

    J. O. Smith. Spectral Audio Signal Processing, идеальный преобразователь и усечение окна.
    https://www.dsprelated.com/freebooks/sasp/Filtering_Windowing_Ideal_Hilbert_Transform.html
    """

    name = display_name = "hilbert"
