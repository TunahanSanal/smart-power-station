import pytest

from powerstation.ui.theme import fit_scale


@pytest.mark.parametrize(("height", "expected"), [
    (1, 0.60), (600, 0.60), (619, 0.60), (620, 0.62),
    (859, 0.84), (860, 0.86), (1000, 1.00), (1599, 1.58), (2000, 1.60),
])
def test_fit_scale_clamps_and_quantizes(height, expected):
    assert fit_scale(height, 1000) == expected


def test_fit_scale_is_monotonic_and_stable():
    heights = range(480, 1800)
    scales = [fit_scale(height, 1150) for height in heights]

    assert scales == sorted(scales)
    assert scales == [fit_scale(height, 1150) for height in heights]
    assert all(round(scale * 100) % 2 == 0 for scale in scales)
