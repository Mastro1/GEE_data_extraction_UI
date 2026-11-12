"""GADM area matching and region picker helpers, against real GADM data.

Needs network (pygadm downloads boundaries). Expected values are GADM 4.1 facts:
Kansas has 105 counties, 31 US counties are named Washington.
"""

import pygadm
import pytest

from src.interface.map_utils import (
    gadm_data_level, gadm_match_summary, gadm_region_labels, resolve_gadm_regions,
)


@pytest.fixture(scope="module")
def kansas_counties():
    return pygadm.Items(name="Kansas", content_level=2)


@pytest.fixture(scope="module")
def us_counties():
    return pygadm.Items(name="United States", content_level=2)


def test_state_name_gives_its_counties(kansas_counties):
    assert gadm_data_level(kansas_counties) == 2
    assert gadm_match_summary(kansas_counties) == "Kansas, United States → 105 units at level 2"


def test_level_not_below_area_gives_area_itself():
    kansas = pygadm.Items(name="Kansas")  # Level 0 requested
    assert gadm_data_level(kansas) == 1
    assert gadm_match_summary(kansas) == "Kansas, United States (level 1) as a single area"


def test_country_summary(us_counties):
    assert gadm_match_summary(us_counties) == "United States → 3148 units at level 2"


def test_labels_tell_apart_same_name_counties(us_counties):
    labels = gadm_region_labels(us_counties, 2)
    washingtons = [lbl for lbl in labels.values() if lbl.startswith("Washington (")]
    assert len(washingtons) == 31
    assert len(set(washingtons)) == 31
    assert "Washington (Kansas)" in washingtons


def test_shim_keeps_gids_and_maps_old_names(us_counties):
    labels = gadm_region_labels(us_counties, 2)
    ks_washington = next(g for g, lbl in labels.items() if lbl == "Washington (Kansas)")

    # New format: GIDs pass through untouched
    assert resolve_gadm_regions([ks_washington], us_counties, 2) == ([ks_washington], [])

    # Old format: duplicate name keeps every match (old behavior) and is flagged
    gids, ambiguous = resolve_gadm_regions(["Washington"], us_counties, 2)
    assert len(gids) == 31 and ks_washington in gids
    assert ambiguous == [("Washington", 31)]

    # Unknown values are dropped
    assert resolve_gadm_regions(["Atlantis"], us_counties, 2) == ([], [])
