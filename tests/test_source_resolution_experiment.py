import numpy as np
import pytest
from observatory.roman.resolution_experiment import separate, footprint_query, score


def test_isolated_source_and_mask_preserve_input():
    rng=np.random.default_rng(735)
    image=rng.normal(1000,6,(32,32))
    y,x=np.indices(image.shape)
    image+=9000*np.exp(-((x-15.25)**2+(y-16.5)**2)/(2*1.35**2))/(2*np.pi*1.35**2)
    dq=np.zeros(image.shape,dtype=np.uint32)
    image[8,8]+=25000
    dq[8,8]=1
    original=image.copy()
    detections,_=separate(image,dq)
    assert np.array_equal(image,original)
    assert len(detections)==1
    assert np.hypot(detections[0]["centroid_x_pixel"]-15.25,detections[0]["centroid_y_pixel"]-16.5)<.6
    assert score([dict(source_id=0,x_pixel=15.25,y_pixel=16.5,integrated_flux_electrons=9000)],detections)["matched"]==1


def test_no_usable_pixels():
    with pytest.raises(ValueError,match="no usable"):
        separate(np.ones((8,8)),np.ones((8,8)))


def test_footprint_query_is_bounded():
    q=footprint_query("POLYGON ICRS 80 -69 80.1 -69 80.1 -69.1 80 -69.1")
    assert "SELECT TOP 200" in q
    assert "gaiadr4.gaia_source" in q
    assert "ORDER BY source_id" in q
    with pytest.raises(ValueError):
        footprint_query("POLYGON ICRS 1 2 3 4 5 6")
    with pytest.raises(ValueError):
        footprint_query("CIRCLE ICRS 80 -69 0.1")
