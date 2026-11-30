# Generated Gerber format

Every newly generated Gerber uses one format record, before any coordinate command:

```
%FSLAX35Y35*%
%MOMM*%
```

That is leading-zero suppression, absolute notation, and 3 integer digits plus 5 fractional digits. In millimetres the coordinate grid is 0.00001 mm. X, Y, I and J words are re-encoded on that grid. A second format record is rejected. Decimal aperture and macro dimensions are not treated as implicit coordinate integers.

The shared writer is `src/gerber_u05/output_format.py`. The current and legacy export prefixes, the 3.3 source expansion, and appended region contours all use it.

A coordinate that cannot fit in ±999.99999 mm raises `OUTPUT_COORDINATE_RANGE_EXCEEDED`. A 0.000001 mm source coordinate that would move by more than the existing 0.000002 mm contour tolerance raises `OUTPUT_COORDINATE_PRECISION_CONFLICT`. The tolerance constant is unchanged. Residuals of 0.000001 mm or 0.000002 mm are written and recorded. This bounded check does not include a fresh full-board export.

`tests/check_smoke.py` still expects the previous synthetic byte digest `04c05bb1a8d3e54282175556c97501f04dd65e839331be676e24bc29e14070cb`. That digest was not regenerated.

Native Windows execution remains **NOT_RUN**. The Windows draft remains **NOT_READY_FOR_WINDOWS_TRIAL**. This format change does not qualify that draft.
