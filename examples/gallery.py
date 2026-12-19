"""Deterministic, invented chart inputs for software demonstration."""
from pathlib import Path
import json
import sys
from clinical_dynamic_risk.graphics import render, catalog


def panel(kind):
    categories = ["Left", "Right"]
    title = "Synthetic "+kind
    p = dict(kind=kind, title=title)
    if kind == "grid":
        return dict(p, widths=[.5, .5], data=[["Group", "Count"], ["North", 12], ["South", 24]])
    if kind == "time":
        return dict(p, data=[[0, .45, "Observe", "Past"], [.45, 1, "Follow", "Future"]])
    if kind == "flow":
        return dict(p, data=[["Step", "North", "South"], ["Start", 30, 50], ["Retained", 12, 24]])
    if kind == "matrix":
        return dict(p, labels=categories, columns=["North", "South"],
                    data=[[.2, .5], [.8, .5]], cells=[["20%", "50%"], ["80%", "50%"]])
    if kind in ("scatter", "line", "step", "calibration"):
        return dict(p, xlabel="Input", ylabel="Output", xlim=[0, 1], ylim=[0, 1], legend=True,
                    series=[dict(name="One group", data=[[.2, .1], [.4, .5], [.9, .8]]),
                            dict(name="Other group", data=[[.2, .3], [.4, .6], [.9, .95]])])
    if kind == "range":
        return dict(p, labels=categories, zero=0, xlabel="Feasible range",
                    series=[dict(data=[[-.1, .2], [.2, .4]])])
    if kind == "forest":
        return dict(p, labels=categories, zero=0, xlabel="Estimate with illustrative intervals",
                    series=[dict(data=[[-.1, .1, .2], [.2, .35, .4]])])
    return dict(p, labels=categories, xlabel="Level", legend=True,
                series=[dict(name="Early", data=[.2, .6]), dict(name="Late", data=[.4, .7])])


def gallery(target):
    target = Path(target)
    root = target/"specs"
    root.mkdir(parents=True, exist_ok=True)
    for kind in render.kinds:
        spec = dict(id=kind, question="Synthetic demonstration", mm=170,
                    rows=[dict(mm=78, panels=[panel(kind)])])
        (root/(kind+".json")).write_text(json.dumps(spec, indent=2))
    for name in render.THEMES:
        dest = target/name
        render.run(root, dest, formats=render.FORMATS if name == "medical" else ["svg"], palette=name)
    catalog.export(root, target/"medical")


if __name__ == "__main__":
    gallery(sys.argv[1])
