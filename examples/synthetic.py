"""Train on synthetic observations only and evaluate paired held-out scores."""
from pathlib import Path
import json
import sys
from docx import Document
import numpy as np
from scipy.special import expit
from sklearn.linear_model import LogisticRegression
from clinical_dynamic_risk import validation as v, metrics as m
from clinical_dynamic_risk.reporting import add_table


def demo(dest):
    dest = Path(dest)
    dest.mkdir(exist_ok=True, parents=True)
    rng = np.random.default_rng(72)
    subject = np.repeat(np.arange(360), 2)
    site = subject % 12
    x = rng.normal(size=(len(subject), 4))
    y = rng.binomial(1, expit(x[:, 0]+x[:, 2]-.6))
    pred = np.full((len(subject), 2), np.nan)
    for train, test in v.held_out_folds(site % 4, subject, site):
        rule = v.transformation(x[train])
        z = v.apply(x, rule)
        for i, cols in enumerate([2, 4]):
            fit = LogisticRegression().fit(z[train, :cols], y[train])
            pred[test, i] = fit.predict_proba(z[test, :cols])[:, 1]
    a, b = pred.T
    report = dict(first=m.metrics(y, a), second=m.metrics(y, b),
                  paired=m.paired_bootstrap(y, a, b, subject, draws=250, seed=93),
                  grouped=m.cluster_mean((a-y)**2-(b-y)**2, site, subject),
                  overlap=m.exchange(y, a, b, 80), bins=list(m.reliability(y, a, [0, .3, .7, 1])))
    (dest/"statistics.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    for mode in ("journal", "report"):
        doc = Document()
        rows = [["Score", "Brier", "AUROC"]]+[
            [name, f"{report[name]['brier']:.4f}", f"{report[name]['auc']:.4f}"]
            for name in ("first", "second")]
        add_table(doc, "Synthetic held-out performance", rows,
                  "AUROC denotes area under the receiver operating characteristic curve.", mode=mode)
        doc.save(dest/(mode+".docx"))
    return report


if __name__ == "__main__":
    print(json.dumps(demo(sys.argv[1])["paired"]))
