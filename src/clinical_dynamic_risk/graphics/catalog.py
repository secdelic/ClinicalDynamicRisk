"""Export an index, grid data, grayscale proofs and contact sheets."""
from pathlib import Path
import csv
import json
from matplotlib.figure import Figure
from matplotlib.backends.backend_pdf import PdfPages
from PIL import Image


def export(root, out):
    dest = Path(out)
    dest.mkdir(exist_ok=True, parents=True)
    files = sorted(Path(root).glob("*.json"))
    keys = "id question caption inputs denominator interval row_key direction precision".split()
    if not files:
        raise ValueError("No inputs")
    with (dest/"index.csv").open("w", newline="", encoding="utf8") as fp, PdfPages(dest/"contact.pdf") as pdf:
        writer = csv.DictWriter(fp, keys, extrasaction="ignore")
        writer.writeheader()
        for i, source in enumerate(files):
            spec = json.loads(source.read_bytes())
            if source.stem != spec["id"]:
                raise ValueError("Input name mismatch")
            writer.writerow(spec)
            if i % 4 == 0:
                fig = Figure(figsize=(8, 11), layout="constrained")
                axes = fig.subplots(2, 2).ravel()
                for ax in axes:
                    ax.axis("off")
            panel = axes[i % 4]
            with Image.open(dest/(source.stem+".png")) as pic:
                pic.thumbnail((800, 1000))
                pic.convert("L").save(dest/(source.stem+"-gray.png"))
                panel.imshow(pic)
                panel.set_title(source.stem)
            if i % 4 == 3 or i+1 == len(files):
                pdf.savefig(fig)
                fig.clear()
            for r, row in enumerate(spec["rows"]):
                for c, p in enumerate(row["panels"]):
                    if p["kind"] == "grid":
                        with (dest/f"{source.stem}-{r}-{c}.csv").open("w", newline="", encoding="utf8") as g:
                            csv.writer(g).writerows(p["data"])


if __name__ == "__main__":
    import sys
    export(*sys.argv[1:])
