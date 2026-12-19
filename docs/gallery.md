# Gallery of synthetic examples

Run `python examples/gallery.py output/gallery` to produce a contact PDF, a CSV index, grayscale previews and individual plots. The folder `specs` contains the editable JSON inputs. Medical exports include PDF with embedded fonts, SVG with editable text, PNG and compressed TIFF at 300 dpi. Additional SVGs show the nature-inspired, accessible and monochrome styles. Inspect each at its final size.

| Panel | Data | Reading |
| --- | --- | --- |
| flow | Stage and group counts | Follow selection vertically |
| grid | Row arrays with column shares | Compare displayed values |
| time | Start, end, heading, detail | Show a schematic clock |
| forest | Low, estimate, high | Show intervals with point estimates |
| range | Low, high | Show bounds with hatching and no centre point |
| dot | One level per row and group | Compare quantities |
| dumbbell | Paired levels | Connect related values |
| bar | Signed levels | Compare magnitude about zero |
| line | Ordered pairs | Trace a trajectory |
| step | Ordered pairs | Hold each value until the next point |
| calibration | Predicted and observed risks | Compare with identity |
| scatter | Coordinate pairs | Inspect dispersion |
| matrix | Scaled intensities and cell strings | Read the values inside the cells |

```sh
cdr-figures --list
cdr-figures --input output/gallery/specs --out output/print --theme mono --all
python -m clinical_dynamic_risk.graphics.catalog output/gallery/specs output/print
```

## Compose a page

```python
from clinical_dynamic_risk.graphics.render import draw
p = dict(kind="dot", title="Synthetic groups", labels=["One", "Two"],
         xlabel="Fraction", series=[dict(data=[.4, .6], color=0)])
issues = draw(dict(id="demo", mm=85, rows=[dict(mm=64, panels=[p])]), "output")
print(issues)
```

Each row divides the page evenly between its panels. Supply left and right margins in mm and use the same zero-based color index for a given series across panels. Six slots combine colors, marker shapes, hatches and line patterns. Choose medical, nature, accessible or mono. Specify a legend for named series. Use one unit and denominator per axis. Input order determines drawing order. No smoothing or automatic uncertainty estimation occurs. Avoid overlapping lines where possible. Automatic text checks cannot replace a rendered review. Use trusted inputs and a fresh output directory. Generated files of the same name are replaced.
