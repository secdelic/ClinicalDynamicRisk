"""Declarative charts for aggregates. Distances in millimetres, type in points."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re

import matplotlib as mpl
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.text import Text
from matplotlib.ticker import MaxNLocator
import numpy as np

THEMES = {
    "medical": ("#006DA6", "#BA4B12", "#627384", "#007A68", "#765191", "#192E41"),
    "nature": ("#305D80", "#B63D32", "#655F73", "#008879", "#884B7A", "#192B39"),
    "accessible": ("#0072B2", "#C14D00", "#56636C", "#007858", "#9F5486", "#111111"),
    "mono": ("#111111", "#595959", "#777777", "#383838", "#646464", "#000000"),
}
MARK = ("o", "s", "^", "D", "P", "X")
DASH = ("-", "--", "-.", ":", (0, (6, 2, 1, 2)), (0, (2, 1)))
kinds = "flow grid time forest range dot dumbbell bar line step scatter calibration matrix".split()
FORMATS = ("pdf", "svg", "png", "tiff")


def theme(name="medical"):
    ink = THEMES[name][-1]
    return {"font.family": "DejaVu Sans", "font.size": 8,
            "text.color": ink, "axes.labelcolor": ink, "axes.labelsize": 8,
            "axes.edgecolor": "#929292", "axes.linewidth": .65,
            "xtick.color": ink, "ytick.color": ink, "ytick.major.size": 0,
            "xtick.major.size": 2, "xtick.labelsize": 7.6, "ytick.labelsize": 7.6,
            "axes.spines.right": False, "axes.spines.top": False,
            "axes.axisbelow": True, "grid.color": "#DDDDDD", "grid.linewidth": .5,
            "pdf.fonttype": 42, "svg.fonttype": "none", "svg.hashsalt": "ink",
            "axes.formatter.useoffset": False, "path.simplify": False}


def _diagram(ax, p, colors):
    data, kind, ink = p["data"], p["kind"], colors[-1]
    ax.set_axis_off()
    n = len(data)

    def block(x, y, w, h, fill):
        ax.add_patch(mpl.patches.Rectangle((x, y), w, h, facecolor=fill, linewidth=0))

    def label(x, y, s, dark=False, bold=False, align="center", size=7.8):
        ax.text(x, y, str(s), fontsize=size, weight="bold" if bold else "normal",
                color="white" if dark else ink, va="center", ha=align)

    if kind == "time":
        for i, (x, end, a, b) in enumerate(data):
            block(x, .39, end-x-.004, .38, colors[(5, 2, 3, 4)[i % 4]])
            label((x+end)/2, .58, a, True, True)
            label((x+end)/2, .18, b)
        return
    if kind == "grid":
        widths = p["widths"]
        if min(widths) <= 0 or not np.isclose(sum(widths), 1):
            raise ValueError("Expected positive column shares summing to one")
        for i, row in enumerate(data):
            y = 1-(i+1)/n
            block(0, y, 1, 1/n, ink if not i else ("#F1F1F1" if i % 2 else "white"))
            for j, (pos, item) in enumerate(zip(np.cumsum([0]+widths[:-1]), row, strict=True)):
                label(pos+.009, y+.5/n, item, i == 0, (not i or not j), "left", p.get("size", 7.8))
        return
    columns = len(data[0])-1
    dx = .50/columns
    for i, row in enumerate(data):
        if len(row) != columns+1:
            raise ValueError("Ragged flow")
        y = 1-(i+.5)/n
        label(.005, y, row[0], False, i >= n-2, "left")
        for j, item in enumerate(row[1:]):
            x = .5+(j+.5)*dx
            color = colors[j]
            if not i:
                ax.text(x, y, item, ha="center", va="center", color=color, weight="bold")
                continue
            last = i == n-1
            block(x-.42*dx, y-.325/n, dx*.84, .65/n,
                  color if last else mpl.colors.to_rgba(color, .095))
            label(x, y, item, last, True)
            if i > 1:
                ax.annotate("", (x, y+.33/n), (x, y+.67/n),
                            arrowprops=dict(arrowstyle="-|>", color=color, lw=.8,
                                            mutation_scale=6, shrinkA=0, shrinkB=0))


def _matrix(ax, p, colors):
    z = np.asarray(p["data"], float)/p.get("max", 1)
    if z.shape != np.shape(p["cells"]) or not ((z >= 0) & (z <= 1)).all():
        raise ValueError("Matrix or annotations outside supplied scale")
    ax.set_yticks(range(len(z)), p["labels"])
    ax.set_xticks(range(z.shape[1]), p["columns"])
    ax.set(xlim=(-.5, z.shape[1]-.5), ylim=(len(z)-.5, -.5))
    for i, j in np.ndindex(z.shape):
        rgb = 1-(.055+.945*z[i, j])*(1-np.array(mpl.colors.to_rgb(colors[3])))
        lum = np.dot(np.where(rgb <= .04045, rgb/12.92, ((rgb+.055)/1.055)**2.4),
                     [.2126, .7152, .0722])
        ax.add_patch(mpl.patches.Rectangle((j-.5, i-.5), 1, 1, facecolor=rgb, lw=.45, ec="white"))
        ax.text(j, i, p["cells"][i][j], ha="center", va="center",
                color="black" if lum > .179 else "white", fontsize=8)


def render_panel(ax, p, colors=THEMES["medical"]):
    kind = p["kind"]
    if kind not in kinds:
        raise ValueError(kind)
    if p.get("title"):
        ax.set_title(p["title"], loc="left", fontsize=9, weight="bold",
                     pad=20 if p.get("legend") else 6)
    if kind in ("flow", "grid", "time"):
        return _diagram(ax, p, colors)
    if kind == "matrix":
        return _matrix(ax, p, colors)
    series = p["series"]
    horizontal = kind in ("bar", "forest", "range", "dot", "dumbbell")
    if horizontal:
        y = np.arange(len(p["labels"]))
        ax.set_yticks(y, p["labels"])
        ax.set_ylim(len(y)-.5, -.5)
        ax.grid(axis="x")
        ax.spines["left"].set_visible(False)
        if kind == "dumbbell":
            ax.plot([s["data"] for s in series], [y]*len(series), lw=1.3, color=".63")
    else:
        ax.grid()
    if "zero" in p:
        (ax.axvline if horizontal else ax.axhline)(p["zero"], color=colors[-1], lw=.85, ls="--")
    if p.get("identity") or kind == "calibration":
        ax.axline((0, 0), slope=1, ls="--", color=".32", lw=.85)
    for j, s in enumerate(series):
        c = s.get("color", j)
        color, name, mark = colors[c], s.get("name", ""), MARK[c]
        v = np.asarray(s["data"], float)
        if not v.size or not np.isfinite(v).all():
            raise ValueError("Missing or nonfinite series")
        if horizontal:
            if len(v) != len(y):
                raise ValueError("Unaligned labels")
            yy = y if kind == "dumbbell" else y+.71*((j+.5)/len(series)-.5)
            if kind in ("range", "forest"):
                if v.shape[1] != (2 if kind == "range" else 3) or (v[:, 0] > v[:, -1]).any():
                    raise ValueError("Invalid interval")
                lo, hi = v[:, 0], v[:, -1]
                if kind == "range":
                    ax.barh(yy, hi-lo, left=lo, height=.43/len(series), color="white",
                            edgecolor=color, hatch="////", lw=1.05, label=name, zorder=1.9)
                    ax.vlines(np.r_[lo, hi], np.tile(yy, 2)-.25/len(series),
                              np.tile(yy, 2)+.25/len(series), color=color, lw=1.5)
                    if p.get("endpoint_labels"):
                        for pos, a, b in zip(yy, lo, hi):
                            ax.text(1.025, pos, f"{a:+.5f}   {b:+.5f}", fontsize=7.7,
                                    transform=ax.get_yaxis_transform(), va="center")
                    continue
                ax.hlines(yy, lo, hi, color=color, lw=1.25, linestyle=DASH[c] if len(series)>1 else "-")
                for edge in (lo, hi):
                    ax.plot(edge, yy, marker="|", color=color, ls="none", ms=5.5)
                v = v[:, 1]
            if kind == "bar":
                ax.barh(yy, v, height=.61/len(series), color=color, lw=.4,
                        edgecolor="white", hatch=("", "///", "..", "xx", "oo", "++")[c], label=name)
            else:
                ax.plot(v, yy, marker=mark, ms=5.2, mec="white", mew=.45, color=color,
                        ls="none", label=name, zorder=3)
        else:
            x, ydata = v.T
            if kind == "scatter":
                ax.scatter(x, ydata, s=p.get("area", 12), lw=0, color=color, alpha=.87,
                           marker=mark, label=name)
            else:
                stride = max(1, len(x)//9)
                ax.plot(x, ydata, color=color, ls=DASH[c], lw=1.2, marker=mark, ms=4.4,
                        markevery=(int(j*stride/len(series)), stride), label=name, mew=.38,
                        mec="white", drawstyle="steps-post" if kind == "step" else "default")
    ax.set_xlabel(p["xlabel"])
    ax.xaxis.set_major_locator(MaxNLocator(p.get("ticks", 5), integer=p.get("integer", False)))
    if "ylabel" in p:
        ax.set_ylabel(p["ylabel"])
        ax.yaxis.set_major_locator(MaxNLocator(5))
    if p.get("logx"):
        ax.set_xscale("log")
    for axis in ("xlim", "ylim"):
        if axis in p:
            ax.set(**{axis: p[axis]})
    if p.get("legend"):
        ax.legend(loc="lower left", bbox_to_anchor=(0, 1), ncol=len(series),
                  fontsize=7.6, frameon=False, columnspacing=.72, borderpad=.28,
                  borderaxespad=0, handletextpad=.3, handlelength=.95 if p.get("compact") else 1.9)


def _audit(fig):
    renderer = fig.canvas.get_renderer()
    seen, issues = [], []
    for ax in fig.axes:
        # Only in-range ticks are painted by the axis.
        visible = set(ax.xaxis._update_ticks()+ax.yaxis._update_ticks())
        hidden = {s for axis in (ax.xaxis, ax.yaxis) for tick in axis.majorTicks+axis.minorTicks
                  if not ax.axison or tick not in visible for s in (tick.label1, tick.label2)}
        for item in ax.findobj(Text):
            if item in hidden or not item.get_visible() or not item.get_text().strip():
                continue
            rect = item.get_window_extent(renderer)
            if rect.width < .5:
                continue
            if not fig.bbox.contains(rect.xmin, rect.ymin) or not fig.bbox.contains(rect.xmax, rect.ymax):
                issues.append("margin "+item.get_text())
            for other, box in seen:
                if np.all(np.minimum(rect.extents[2:], box.extents[2:])-np.maximum(rect.extents[:2], box.extents[:2]) > [1, 2]):
                    issues.append(item.get_text()+" overlaps "+other)
            seen.append((item.get_text(), rect))
    return sorted(set(issues))


def draw(spec, out, formats=FORMATS, *, palette=None, dpi=300):
    name = spec["id"]
    if not re.fullmatch("[A-Za-z0-9_-]+", name) or not set(formats) <= set(FORMATS):
        raise ValueError("Invalid output")
    style = palette or spec.get("theme", "medical")
    w = spec.get("mm", 170)
    h = sum(row["mm"] for row in spec["rows"])+3
    if w not in (85, 170) or not 3 < h <= 225:
        raise ValueError("Check page geometry")
    with mpl.rc_context(theme(style)):
        f = Figure(figsize=(w/25.4, h/25.4), dpi=144)
        FigureCanvasAgg(f)
        top = 1.5
        for row in spec["rows"]:
            width = w/len(row["panels"])
            for j, p in enumerate(row["panels"]):
                plain = p["kind"] in ("grid", "flow", "time")
                left = p.get("left", 32 if p.get("labels") else 15) if not plain else 3
                right = 3 if plain else p.get("right", 5)
                up = (10 if p.get("title") else 2)+(6 if p.get("legend") else 0)
                bottom = 2 if plain else 14
                box = [(width*j+left)/w, 1-(top+row["mm"]-bottom)/h,
                       (width-left-right)/w, (row["mm"]-up-bottom)/h]
                if min(box[2:]) <= 0:
                    raise ValueError("Panel too small")
                render_panel(f.add_axes(box), p, THEMES[style])
            top += row["mm"]
        f.canvas.draw()
        issues = _audit(f)
        Path(out).mkdir(parents=True, exist_ok=True)
        options = {"pdf": {"metadata": {"CreationDate": None}}, "svg": {"metadata": {"Date": None}},
                   "tiff": {"pil_kwargs": {"compression": "tiff_lzw"}}}
        for ext in formats:
            f.savefig(Path(out)/(name+"."+ext), dpi=dpi, **options.get(ext, {}))
        f.clear()
        return issues


def run(path, out, ids=None, formats=FORMATS, *, palette=None):
    dest = Path(out)
    dest.mkdir(parents=True, exist_ok=True)
    specs = sorted(Path(path).glob("*.json"))
    if not specs or ids and not set(ids) <= {s.stem for s in specs}:
        raise ValueError("Missing inputs")
    with (dest/("partial.csv" if ids else "qc.csv")).open("w", newline="", encoding="utf8") as stream:
        report = csv.writer(stream)
        report.writerow(["ID", "Question", "Input_SHA256", "Formats", "Text_review"])
        for f in specs:
            if ids and f.stem not in ids:
                continue
            raw = f.read_bytes()
            s = json.loads(raw)
            if s["id"] != f.stem:
                raise ValueError("Input name mismatch")
            flags = draw(s, dest, formats, palette=palette)
            report.writerow([f.stem, s.get("question", ""), hashlib.sha256(raw).hexdigest(),
                             " ".join(formats), " | ".join(flags)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--input", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--id", nargs="+")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--formats", nargs="+", choices=FORMATS, default=FORMATS)
    parser.add_argument("--theme", choices=THEMES)
    a = parser.parse_args()
    if a.list:
        print(*kinds)
    elif a.input and a.out and (a.id or a.all):
        run(a.input, a.out, a.id, a.formats, palette=a.theme)
    else:
        parser.error("Supply --input and --out with --all or --id")


if __name__ == "__main__":
    main()
