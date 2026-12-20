"""Experimental causal output guard, not a change to the underlying formulas.
ARBAC replaces x by median(a,b,x) if |x−b|>8|b−a| for the two previous values a,b.
"""


class SpikeFilter:
    def __init__(self):
        self.pair = []

    def push(self, x, valid, ctx):
        """Обработать оценку x в арифметике ctx. При valid=False очистить окно."""
        if not valid:
            self.pair = []
            return None
        y = x
        if len(self.pair) == 2:
            a, b = self.pair
            try:
                if abs(x - b) > ctx.number(8) * abs(b - a):
                    y = sorted((a, b, x))[1]
            except ArithmeticError:
                y = sorted((a, b, x))[1]
        self.pair = (self.pair + [x])[-2:]
        return y
