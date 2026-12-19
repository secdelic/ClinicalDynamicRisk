# Changelog

## 0.2.1

Fixed a missing calibration slope in the synthetic example caused by a precision-loss exit in general-purpose minimization. The solver now profiles the intercept and brackets the slope score. Added analytic and independent two-equation regression tests. The graphics and table functions are unchanged.

## 0.2.0

First public distribution of the standalone extensions.

- Held-out group validation with subject purging and availability checks.
- Paired risk summaries, clustered inference, logical bounds and alert comparisons.
- Thirteen panel types, four palettes, editable graphics, proof sheets and Word tables.
- Reproducible synthetic training, evaluation, graphics and unit tests.

Scope is limited to reusable tools. The synthetic examples demonstrate software behavior.
No real-data pipeline equivalence or clinical performance is claimed.
