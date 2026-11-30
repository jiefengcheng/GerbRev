"""Shared serializer for newly generated Gerber files.

Generated output is one leading-zero, absolute, millimetre format:
``%FSLAX35Y35*%`` with ``%MOMM*%``. Coordinate and arc-offset words are
integers on a 0.00001 mm grid. Aperture and macro decimals stay decimals.
"""
from src.pcb_data_abi.geometry import POLYGON_TOLERANCE_MM
from .gerber_source_profile import FIELD, TOKEN, decode_coordinate, decode_l46

OUTPUT_FS = '%FSLAX35Y35*%'
OUTPUT_GRID_MM = 0.00001
MAX_UNITS = 99_999_999
_SOURCE_GRID_MM = {'t35': 0.00001, 'l46': 0.000001, 'l33': 0.001}
_TOLERANCE_NM = int(round(POLYGON_TOLERANCE_MM * 1_000_000))


def leading_word(units):
    if not isinstance(units, int) or isinstance(units, bool):
        raise ValueError('OUTPUT_COORDINATE_NOT_INTEGER')
    if abs(units) > MAX_UNITS:
        raise ValueError('OUTPUT_COORDINATE_RANGE_EXCEEDED:units=%s:limit=%s' % (units, MAX_UNITS))
    return ('-' if units < 0 else '') + str(abs(units))


def units_from_nanometers(nm):
    """Round a 0.000001 mm integer onto the 0.00001 mm output grid.

    A residual larger than the existing contour tolerance is a precision
    conflict. The tolerance itself is not widened.
    """
    if not isinstance(nm, int) or isinstance(nm, bool):
        raise ValueError('OUTPUT_COORDINATE_NOT_INTEGER')
    sign = 1 if nm >= 0 else -1
    units = sign * ((abs(nm) + 5) // 10)
    residual = nm - units * 10
    if abs(residual) > _TOLERANCE_NM:
        raise ValueError(
            'OUTPUT_COORDINATE_PRECISION_CONFLICT:nm=%s:residual_nm=%s:tolerance_mm=%s'
            % (nm, residual, POLYGON_TOLERANCE_MM))
    return leading_word(units), residual


def contour_integers(points):
    """Encode millimetre points that are already on the 0.000001 mm grid."""
    encoded = []
    residual_nm = 0
    for x, y in points:
        x_word, x_residual = units_from_nanometers(int(round(x * 1_000_000)))
        y_word, y_residual = units_from_nanometers(int(round(y * 1_000_000)))
        encoded.append((int(x_word), int(y_word)))
        residual_nm = max(residual_nm, abs(x_residual), abs(y_residual))
    return encoded, residual_nm


def _source_mode(source_format):
    if source_format == 'MM_L33_ABSOLUTE':
        return 'l33'
    if source_format == 'MM_L46_ABSOLUTE':
        return 'l46'
    return 't35'


def _output_units(mode, spelling):
    if mode == 't35':
        return leading_word(decode_coordinate(spelling)), 0
    if mode == 'l33':
        return leading_word(decode_l46(spelling) * 100), 0
    return units_from_nanometers(decode_l46(spelling))


def generated_prefix(text, oracle):
    """Re-encode one qualified source into a 3.5 body with the M02 removed."""
    mode = _source_mode(oracle.get('source_format'))
    fields = 0
    residuals = []
    fs_at = None
    coord_at = None
    out = []
    for match in TOKEN.finditer(text):
        command = match.group(0)
        stripped = command.strip()
        if stripped.startswith('%FS') and stripped.endswith('*%'):
            if fs_at is not None or stripped not in ('%FSTAX35Y35*%', '%FSLAX35Y35*%', '%FSLAX46Y46*%', '%FSLAX33Y33*%'):
                raise ValueError('GENERATED_FORMAT_DECLARATION_INVALID')
            fs_at = match.start()
            command = command.replace(stripped, OUTPUT_FS, 1)
        elif not stripped.startswith(('%', 'G04')):
            def replace(field, mode=mode):
                nonlocal fields
                fields += 1
                word, residual = _output_units(mode, field.group(2))
                residuals.append(residual)
                return field.group(1) + word
            if coord_at is None and FIELD.search(command):
                coord_at = match.start()
            command = FIELD.sub(replace, command)
        out.append(command)
    result = ''.join(out)
    if fs_at is None or result.count(OUTPUT_FS) != 1 or result.count('%MOMM*%') != 1:
        raise ValueError('GENERATED_FORMAT_DECLARATION_INVALID' if result.count('%MOMM*%') == 1 else 'GENERATED_UNITS_INVALID')
    if coord_at is not None and fs_at > coord_at:
        raise ValueError('GENERATED_FORMAT_AFTER_COORDINATES')
    if fields != oracle['coordinate_fields'] or result.count('M02*') != 1:
        raise ValueError('CANONICAL_SOURCE_COORDINATE_INVENTORY_CHANGED')
    return result[:result.index('M02*')], dict(
        source_coordinate_fields=fields,
        source_grid_mm=_SOURCE_GRID_MM[mode],
        output_grid_mm=OUTPUT_GRID_MM,
        output_format='FSLAX35Y35',
        exact_integer_conversion=all(residual == 0 for residual in residuals),
        coordinate_rounding_residual_nm=max((abs(residual) for residual in residuals), default=0))


def require_generated(parser, raw):
    from gerbonara.utils import MM
    if (not parser.eof_found or parser.current_region is not None or parser.block_frame is not None
            or parser.file_settings.unit != MM or parser.file_settings.number_format != (3, 5)
            or parser.file_settings.zeros != 'leading' or parser.file_settings.notation != 'absolute'
            or parser.inventory['MO'] != 1 or parser.inventory['FS'] != 1):
        raise ValueError('GENERATED_GERBER_FORMAT_OR_COMPLETENESS_FAILED')
    text = raw.decode('ascii')
    if text.count(OUTPUT_FS) != 1 or text.count('%MOMM*%') != 1:
        raise ValueError('GENERATED_FORMAT_DECLARATION_INVALID')
    fs_at = None
    coord_at = None
    for match in TOKEN.finditer(text):
        stripped = match.group(0).strip()
        if stripped.startswith('%FS'):
            if stripped != OUTPUT_FS or fs_at is not None:
                raise ValueError('GENERATED_FORMAT_DECLARATION_INVALID')
            fs_at = match.start()
        elif not stripped.startswith(('%', 'G04')) and coord_at is None and FIELD.search(match.group(0)):
            coord_at = match.start()
    if fs_at is None or (coord_at is not None and fs_at > coord_at):
        raise ValueError('GENERATED_FORMAT_AFTER_COORDINATES')
