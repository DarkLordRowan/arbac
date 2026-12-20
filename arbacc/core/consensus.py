"""Family-balanced contemporaneous median. A research voting rule, no true limit.
Do not treat agreement as certification: related methods can converge to a false tail.
"""

from .prefix import median, finite, midrad


def consensus(samples, m, minimum=3, balanced=True, split_factor=8, scale_floor=0):
    """samples contain (family, measured budget, value, valid).
    m is the required input budget. minimum is the minimum number of valid families.
    balanced=True assigns each family one median vote. split_factor>0 rejects
    separated groups relative to their spans, bounded below by scale_floor≥0.
    Zero disables the split test.
    """
    group = {}
    for family, budget, value, ok in samples:
        if ok and budget == m and value is not None and finite(value):
            group.setdefault(family, []).append(value)
    if len(group) < minimum:
        return None, "too_few_families"
    votes = (
        [median(v) for v in group.values()] if balanced else [x for g in group.values() for x in g]
    )
    pts = sorted([midrad(x)[0] for x in votes])
    if len(pts) >= 4 and split_factor:
        for i in range(2, len(pts) - 1):
            if pts[i] - pts[i - 1] > split_factor * max(
                scale_floor, pts[i - 1] - pts[0], pts[-1] - pts[i]
            ):
                return None, "two_clusters"
    return median(votes), "accepted"
