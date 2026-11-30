"""Bounded write/reparse checks for generated FSLAX35Y35 output."""
import math
from pathlib import Path

import pytest
from gerbonara.graphic_objects import Arc, Line, Region

from src.gerber_u05 import exporter, legacy_export, output_format
from src.gerber_u05.gerber_source_profile import expand_l33, normalize
from src.pcb_data_abi.geometry import POLYGON_TOLERANCE_MM

ROOT = Path(__file__).resolve().parents[1]


def _finish(body):
    return (body + 'M02*\n').encode('ascii')


def _mm(value):
    return float(value)


def test_tolerance_constant_is_unchanged():
    assert POLYGON_TOLERANCE_MM == 0.000002
    assert output_format.OUTPUT_GRID_MM == 0.00001
    assert output_format.OUTPUT_FS == '%FSLAX35Y35*%'


def test_trailing_35_positive_and_negative_geometry():
    raw = b"""%FSTAX35Y35*%
%MOMM*%
%IPPOS*%
%ADD10C,0.150000*%
D10*
X0Y0D02*
X1Y-2D01*
M02*
"""
    body, oracle = exporter.canonical_base(raw)
    assert body.count('%FSLAX35Y35*%') == 1
    assert '%FSLAX46Y46*%' not in body
    assert '%ADD10C,0.150000*%' in body
    assert oracle['output_grid_mm'] == 0.00001
    assert oracle['exact_integer_conversion'] is True
    same, _ = legacy_export.canonical_base(raw)
    assert same == body
    parsed = exporter.parse(_finish(body))
    line = next(obj for obj in parsed.objects if isinstance(obj, Line))
    assert math.isclose(_mm(line.x2), 100.0, abs_tol=0)
    assert math.isclose(_mm(line.y2), -200.0, abs_tol=0)
    assert math.isclose(_mm(line.aperture.diameter), 0.15, abs_tol=0)


def test_leading_46_reencodes_coordinates_arcs_regions_and_keeps_macro_decimals():
    raw = b"""%FSLAX46Y46*%
%MOMM*%
%ADD10C,0.150000*%
%ADD11R,0.100000X0.200000*%
%AMCIRC*
1,1,0.100000,0.0,0.0*%
D10*
G75*
X0000100000Y-0000200000D02*
G03X0000200000Y-0000200000I0000100000J0000000000D01*
G01*
G36*
X0000000000Y0000000000D02*
X0000100000Y0000000000D01*
X0000100000Y0000100000D01*
X0000000000Y0000100000D01*
X0000000000Y0000000000D01*
G37*
M02*
"""
    body, oracle = exporter.canonical_base(raw)
    assert body.count('%FSLAX35Y35*%') == 1
    assert body.index('%FSLAX35Y35*%') < body.index('X10000')
    assert 'X0000100000' not in body
    assert '%ADD10C,0.150000*%' in body
    assert '%ADD11R,0.100000X0.200000*%' in body
    assert '1,1,0.100000,0.0,0.0' in body
    assert oracle['source_grid_mm'] == 0.000001
    assert oracle['exact_integer_conversion'] is True
    parsed = legacy_export.parse(_finish(body))
    arc = next(obj for obj in parsed.objects if isinstance(obj, Arc))
    assert math.isclose(_mm(arc.x2), 0.2, abs_tol=0)
    assert math.isclose(_mm(arc.y2), -0.2, abs_tol=0)
    assert math.isclose(_mm(arc.cx), 0.1, abs_tol=0)
    assert math.isclose(_mm(arc.cy), 0.0, abs_tol=0)
    region = next(obj for obj in parsed.objects if isinstance(obj, Region))
    points = [(_mm(x), _mm(y)) for x, y in region.outline]
    assert points[0] == (0.0, 0.0)
    assert points[1] == (0.1, 0.0)
    assert points[2] == (0.1, 0.1)


def test_leading_33_scales_onto_35_without_a_second_format_record():
    raw = b"""%FSLAX33Y33*%
%MOMM*%
%ADD10C,0.150000*%
D10*
X0Y0D02*
X1000Y-2000D01*
M02*
"""
    text, _, oracle = normalize(raw)
    body, proof = expand_l33(text, oracle)
    assert body.count('%FSLAX35Y35*%') == 1
    assert '%FSLAX46Y46*%' not in body
    assert '%ADD10C,0.150000*%' in body
    assert proof['output_grid_mm'] == 0.00001
    parsed = exporter.parse(_finish(body))
    line = next(obj for obj in parsed.objects if isinstance(obj, Line))
    assert math.isclose(_mm(line.x2), 1.0, abs_tol=0)
    assert math.isclose(_mm(line.y2), -2.0, abs_tol=0)


def test_duplicate_format_and_late_format_are_rejected():
    duplicate = b"""%FSLAX46Y46*%
%MOMM*%
%FSLAX46Y46*%
X0Y0D02*
M02*
"""
    with pytest.raises(ValueError):
        exporter.canonical_base(duplicate)
    late = '%MOMM*%\nX0Y0D02*\n%FSLAX46Y46*%\nM02*\n'
    with pytest.raises(ValueError, match='GENERATED_FORMAT_AFTER_COORDINATES'):
        output_format.generated_prefix(late, dict(source_format='MM_L46_ABSOLUTE', coordinate_fields=2))
    raw = b"""%FSLAX46Y46*%
%MOMM*%
X0000100000Y0D02*
M02*
"""
    body, _ = exporter.canonical_base(raw)
    doubled = body.replace('%FSLAX35Y35*%', '%FSLAX35Y35*%\n%FSLAX35Y35*%', 1) + 'M02*\n'
    with pytest.raises((ValueError, SyntaxError)):
        exporter.parse(doubled.encode('ascii'))


def test_range_overflow_and_subgrid_conflict_are_retained():
    overflow = b"""%FSLAX46Y46*%
%MOMM*%
X1000000000Y0D02*
M02*
"""
    with pytest.raises(ValueError, match='OUTPUT_COORDINATE_RANGE_EXCEEDED'):
        exporter.canonical_base(overflow)
    conflict = b"""%FSLAX46Y46*%
%MOMM*%
X0000000003Y0D02*
M02*
"""
    with pytest.raises(ValueError, match='OUTPUT_COORDINATE_PRECISION_CONFLICT'):
        exporter.canonical_base(conflict)
    within = b"""%FSLAX46Y46*%
%MOMM*%
%ADD10C,0.150000*%
D10*
X0Y0D02*
X0000000002Y0D01*
M02*
"""
    body, oracle = exporter.canonical_base(within)
    assert 'X0Y0D02*' in body
    assert oracle['exact_integer_conversion'] is False
    assert oracle['coordinate_rounding_residual_nm'] == 2
    parsed = exporter.parse(_finish(body))
    line = next(obj for obj in parsed.objects if isinstance(obj, Line))
    assert math.isclose(_mm(line.x2), 0.0, abs_tol=0)


def test_contour_serializer_uses_35_and_keeps_the_two_nanometre_ceiling():
    encoded, residual = output_format.contour_integers([(1.0, -2.5), (0.000001, 0.0)])
    assert encoded == [(100000, -250000), (0, 0)]
    assert residual == 1
    with pytest.raises(ValueError, match='OUTPUT_COORDINATE_PRECISION_CONFLICT'):
        output_format.contour_integers([(0.000003, 0.0)])
    with pytest.raises(ValueError, match='OUTPUT_COORDINATE_RANGE_EXCEEDED'):
        output_format.contour_integers([(1000.0, 0.0)])
    for name in ('exporter.py', 'legacy_export.py'):
        text = (ROOT / 'src/gerber_u05' / name).read_text()
        assert 'round(x*1e6)' not in text
        assert 'FSLAX46Y46' not in text


def test_frozen_smoke_digest_and_windows_status_stay_in_place():
    checker = (ROOT / 'tests/check_smoke.py').read_text()
    assert '04c05bb1a8d3e54282175556c97501f04dd65e839331be676e24bc29e14070cb' in checker
    draft = (ROOT / 'docs/WINDOWS_DRAFT.md').read_text()
    assert 'NOT_READY_FOR_WINDOWS_TRIAL' in draft
    assert 'NOT_RUN' in draft
