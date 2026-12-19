# ClinicalDynamicRisk

Compare fixed binary predictions on the same opportunities, check validation boundaries and produce publication graphics. All examples are synthetic. You provide the outcome, clock, population, clustering unit, model names, cutoffs and interpretation.

## Install from a release

Tested with CPython 3.12. Use an empty environment. The repository contains the installable distribution `clinical-dynamic-risk-extensions` with import namespace `clinical_dynamic_risk`. It works independently. The package writes only its added modules, leaving distinct pre-existing modules in that namespace intact. Install into the same site-packages directory if combining namespace members. A separate regular package earlier on the Python path can mask a namespace package.

```sh
git clone --branch v0.2.0 --depth 1 https://github.com/secdelic/ClinicalDynamicRisk.git
cd ClinicalDynamicRisk
python -m venv .venv
# Activate with source .venv/bin/activate on Unix or .venv\Scripts\Activate.ps1 in PowerShell
python -m pip install -r requirements.lock
python -m pip install --no-build-isolation --no-deps .
python -m pip check
python -B -m unittest discover -s tests -v
python examples/synthetic.py output/run
python examples/gallery.py output/gallery
```

The lock records the tested Python dependencies on Windows x86-64. For a compatible platform with different wheels, start with `python -m pip install .` and rerun the checks.

## Example

```python
from clinical_dynamic_risk.metrics import metrics, paired_bootstrap
y = [0, 1, 0, 1, 1, 0]
a = [.2, .7, .3, .6, .8, .2]
b = [.1, .8, .1, .6, .7, .3]
print(metrics(y, a))
print(paired_bootstrap(y, a, b, ["g", "g", "h", "h", "i", "i"], draws=100, seed=4))
```

These few clusters are for illustration. Run the larger synthetic example to train two logistic regressions with training-only scaling, save held-out statistics and compare journal and report table styles. The [gallery](docs/gallery.md) includes editable inputs for every supported panel. See [interpretation and limitations](docs/methods.md) before choosing a contrast.

## Scope and provenance

This repository contains independently implemented reusable modules, software tests and synthetic examples. It includes no pretrained predictors. Synthetic tests do not establish equivalence to an end-to-end clinical workflow. This research software has no clinical deployment validation. Do not include confidential records or credentials in issues or examples.

AI assistance was used for software development, testing and documentation. See [CITATION.cff](CITATION.cff) for software attribution and [LICENSE](LICENSE) for terms. Separately installed dependencies retain their own licenses.
