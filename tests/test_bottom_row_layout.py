from powerstation.ui.theme import bottom_row_stretches


def test_simulation_keeps_three_equal_columns():
    assert bottom_row_stretches(True) == (1, 1, 1)


def test_usb_allocates_equal_width_to_two_visible_cards():
    assert bottom_row_stretches(False) == (1, 0, 1)
