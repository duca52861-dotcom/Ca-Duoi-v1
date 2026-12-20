# Adapted from manhwa-recap/snapshot/scene_slicer.py · see engine/licenses and THIRD-PARTY.md
import numpy as np
SEP_PROPORTION=.964
WHITE_THRESH=238
BLACK_THRESH=24
SEP_MIN_HEIGHT=7
WHITE_PX_THRESH=230
MAX_WHITE_RATIO=.95
MAX_BLACK_RATIO=.95
def _find_bands(bool_arr, min_px):
    bands = []
    inside = False
    start = 0
    for i, v in enumerate(bool_arr):
        if v and not inside:
            inside, start = True, i
        elif not v and inside:
            inside = False
            if i - start >= min_px:
                bands.append((start, i))
    if inside and len(bool_arr) - start >= min_px:
        bands.append((start, len(bool_arr)))
    return bands

def find_separators(arr):
    """Rows that are ≥ SEP_PROPORTION white or black across the full width."""
    h, w, _ = arr.shape
    grey = arr.max(axis=2)
    white_counts = (grey >= WHITE_THRESH).sum(axis=1)
    black_counts = (grey <= BLACK_THRESH).sum(axis=1)
    # Black rows need a much stricter threshold to avoid fragmenting dark-bg panels.
    # True black gutters are 100% black; dark-bg content panels rarely exceed 99.5%.
    sep = (white_counts / w >= SEP_PROPORTION) | (black_counts / w >= 0.995)
    return _find_bands(sep, SEP_MIN_HEIGHT)

def is_blank_frame(arr):
    """Return True if the cropped region is nearly all white or nearly all black."""
    h, w, _ = arr.shape
    grey = arr.max(axis=2)
    white_ratio = (grey >= WHITE_PX_THRESH).sum() / (h * w)
    black_ratio = (grey <= BLACK_THRESH).sum() / (h * w)
    # Text-on-dark panels: significant white (text) against a black background.
    # These are story content, not blank frames.
    if white_ratio > 0.06 and black_ratio > 0.55:
        return False
    return white_ratio > MAX_WHITE_RATIO or black_ratio > MAX_BLACK_RATIO
