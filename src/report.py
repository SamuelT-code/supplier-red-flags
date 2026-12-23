"""Write the results into the README and draw its figures. Run with: make report"""
import json
from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import poisson

from view import SHORT, flag_view

ROOT = Path(__file__).parents[1]
ACCENT, GREY, INK, GROUND, LINE = "#1f4bff", "#8b8f9c", "#16130f", "#f7f7fa", "#dfe1ea"


def read():
    out = {name: json.loads((ROOT / f"reports/{file}.json").read_text())
           for name, file in (("test", "test_results"), ("suppliers", "suppliers"), ("facts", "facts"))}
    return out | {"flags": pd.read_csv(ROOT / "reports/flags.csv").set_index("flag", drop=False),
                  "supplier_flags": pd.read_csv(ROOT / "reports/supplier_flags.csv").set_index(["outcome", "flag"])}


def interval(pair, digits=2):
    return f"{pair[0]:.{digits}f} to {pair[1]:.{digits}f}"


def forced_sentence(g):
    how = "about as often as" if g["low"] < 1 < g["high"] else "more often than" if g["ratio"] > 1 else "less often than"
    return (f"they were wound up by a court or creditors {how} similar companies: {g['observed']} times, where {g['expected']:.0f} were expected "
            f"(ratio {g['ratio']:.2f}, 95% interval {interval((g['low'], g['high']))})")


def results_text(r):
    f, test, sup, facts = r["flags"], r["test"], r["suppliers"], r["facts"]
    n, late, one = f.total.iloc[0], f.loc["overdue"], f.loc["one_officer"]
    share, forced_share = ((late[f"{o}_with"] * late.companies + late[f"{o}_without"] * (n - late.companies)) / n for o in ("closed", "forced"))
    c, k = test["closed"]["models"], test["forced"]["models"]
    closed, forced = (sup[o]["groups"]["all"] for o in ("closed", "forced"))
    any_ratio, ratio = f.closed_adjusted_ratio, f.forced_adjusted_ratio
    won = {k: (int(v.n_with), f"{v.hits_with / v.n_with:.1%} against {v.hits_without / v.n_without:.1%}") for k, v in r["supplier_flags"].loc["closed"].iterrows()}
    bare, ranking = sup["forced"]["groups"]["no_auditor"], {o: sup[o]["ranking"]["boosting"]["auc"] for o in ("closed", "forced")}
    return f"""Of {n:,} companies that were live in the old register, {share:.0%} had closed by November 2026.

Overdue accounts are the strongest warning. {late.closed_with:.0%} of the companies whose accounts were more than 30 days late closed, against {late.closed_without:.0%} of the others. With the other flags, age and industry held equal they still closed {any_ratio["overdue"]:.1f} times as often, and the next highest is {any_ratio.drop("overdue").max():.1f}, for having fewer than two officers, which looks almost as bad at first ({one.closed_with:.0%} against {one.closed_without:.0%}).

Most of these closings are not the kind a buyer fears. {facts["struck_off_share"]:.0%} of the closed companies were struck off the register or about to be, the usual end for a company that no longer trades. Only {forced_share:.1%} of all companies were wound up by a court or by creditors, and for those the picture changes. Secured debt matters most: with everything else held equal, such companies were wound up {ratio["secured_debt"]:.1f} times as often. Overdue accounts ({ratio["overdue"]:.1f} times), an earlier name ({ratio["renamed"]:.1f}) and being new ({ratio["new"]:.1f}) point the same way. Companies with almost no capital ({ratio["low_capital"]:.2f}) or no auditor ({ratio["no_auditor"]:.2f}) were wound up only half as often.

![Share of companies that closed with and without each red flag](docs/flags.png)

The dots are plain shares. The ratios in the text hold the other flags, age and industry equal, so the two can differ, as they do for new companies.

### Government suppliers

Of {closed["suppliers"]:,} companies that won a tender, {closed["observed"]} closed afterwards, where their profiles predicted {closed["expected"]:.0f}. But {forced_sentence(forced)}.

The flags mean something else for them. {bare["observed"]} suppliers without an auditor were wound up, where {bare["expected"]:.0f} were expected (ratio {bare["ratio"]:.1f}, 95% interval {interval((bare["low"], bare["high"]), 1)}), although among all companies a missing auditor points the other way. Closings of any kind were more common among suppliers that were new ({won["new"][1]}), had almost no capital ({won["low_capital"][1]}) or had no auditor ({won["no_auditor"][1]}). Fewer than two officers shows up too, but only {won["one_officer"][0]} suppliers had that.

### Counting flags or using a model

Adding up red flags, as a checklist does, finds the wrong companies. For closings by a court or creditors it ranks worse than a coin flip, with an AUC of {k["count"]["auc"]:.2f} (95% interval {interval(k["count"]["auc_interval"])}). A model on the values behind the flags does better. These are the scores on {test["closed"]["companies"]:,} companies it had not seen:

| Ranking by | AUC, any closing | AUC, wound up by a court or creditors | Of those, found in the top 10% |
| --- | --- | --- | --- |
| Number of red flags | {c["count"]["auc"]:.2f} | {k["count"]["auc"]:.2f} | {k["count"]["found_in_top_10"]:.0%} |
| Logistic regression on the nine flags | {c["logistic"]["auc"]:.2f} | {k["logistic"]["auc"]:.2f} | {k["logistic"]["found_in_top_10"]:.0%} |
| Boosted trees on the underlying values | **{c["boosting"]["auc"]:.2f}** ({interval(c["boosting"]["auc_interval"])}) | **{k["boosting"]["auc"]:.2f}** ({interval(k["boosting"]["auc_interval"])}) | **{k["boosting"]["found_in_top_10"]:.0%}** |

Among the suppliers the trees reach {ranking["closed"]["value"]:.2f} for any closing ({interval(ranking["closed"]["interval"])}) and {ranking["forced"]["value"]:.2f} for forced ones ({interval(ranking["forced"]["interval"])}).

### The score that was too good

data.gov.sg only serves the latest register, so the easy way to build this is to download it once and predict who is no longer live. The same trees then reach an AUC of {c["one download"]["auc"]:.2f}. That score means nothing, because today's values were recorded after the companies closed. One column is enough to give it away. A closed company stops filing, so the due date of its next accounts stays in the past. In the 2026 register that date is more than a year old for {facts["year_late_closed"]:.0%} of the closed companies and {facts["year_late_live"]:.0%} of the live ones. With the old register and only the due date taken from 2026, the AUC is already {c["due date only"]["auc"]:.2f}. With the old values of the same columns it is {c["published columns"]["auc"]:.2f}."""


def limits_text(r):
    closed, forced = (r["suppliers"][o]["groups"]["all"] for o in ("closed", "forced"))
    bare, tried = r["suppliers"]["forced"]["groups"]["no_auditor"], len(r["supplier_flags"])
    # Bonferroni, two-sided
    p = min(1, 2 * tried * poisson.sf(bare["observed"] - 1, bare["expected"]))
    best, public = (r["test"]["forced"]["models"][k]["auc"] for k in ("boosting", "published columns"))
    return f"""- A closing is not wrongdoing, and many are voluntary. That is why the app shows only register facts for named suppliers, and scores only for a profile you type in.
- The register has no closing dates, so a supplier may have closed long after its contract ended.
- The supplier results rest on {closed["observed"]} closings, {forced["observed"]} of them forced. For forced closings the interval runs from {forced["low"]:.1f} to {forced["high"]:.1f} times the expected number, so a moderate difference in either direction is still possible.
- The result about auditors is the clearest of {tried} comparisons among suppliers. Corrected for that many, p is {p:.2f}. It rests on {bare["observed"]} companies and should be checked again with newer data.
- A company that wins a tender is trading, and many in the register are not. That is the likely reason for the gap between {closed["observed"]} and {closed["expected"]:.0f}, and it may also make the {forced["expected"]:.0f} too low, because a company that does not trade has few creditors. It does not show that tenders keep companies alive.
- The period includes COVID-19, so the rates may not hold for the next seven years.
- The best model needs capital, charges and the auditor, which the public file no longer gives. Without them its AUC for forced closings drops from {best:.2f} to {public:.2f}."""


def data_text(r):
    f = r["facts"]
    # with no impossible link among n, at most 3/n of them would be impossible at 95% confidence
    wrong = 3 / f["single_links"] / f["impossible_by_chance"]
    same = "have the same type and registration date" if f["different_there"] == 0 else f"agree on type and registration date, except {f['different_there']}"
    return f"""- For the letter A the copy was compared with an [official file from January 2021](https://web.archive.org/web/20230327020404/https://storage.data.gov.sg/acra-information-on-corporate-entities/resources/acra-information-on-corporate-entities-a-2021-01-15T00-37-18Z.csv) in the Internet Archive. All {f["in_the_official_file"]:,} entities found in both {same}.
- The old register has {f["entities_2020"]:,} entities and the one of 30 November 2026 has {f["entities_2026"]:,}. {"None" if f["missing_in_2026"] == 0 else f["missing_in_2026"]} of the old ones is missing in 2026, so no closed company has dropped out of sight.
- GeBIZ names its suppliers but gives no ID. Exact names, current or former, link {f["linked_names"]:,} of {f["supplier_names"]:,} supplier names to the register and cover {f["linked_value"]:.0%} of the awarded value. The others are mostly foreign companies and people. A matching model was planned for this step and dropped: even a rule that ignores the legal form finds only {f["looser_names"]} more names, with {f["looser_value"]:.2%} of the value.
- A wrong link would sometimes point to a company that was registered after it won. For a company picked at random that happens {f["impossible_by_chance"]:.0%} of the time. Among the {f["single_links"]:,} names that fit one company it {"never happens" if f["impossible_links"] == 0 else f"happens {f['impossible_links']} times"}, so at most about {wrong:.1%} of them can be wrong. The {f["linked_names"] - f["single_links"]} names that fit several go to a company that was live in the old register, and the same spelling comes first."""


def fill(readme, texts):
    for name, text in texts.items():
        start, end = f"<!-- {name}:start -->", f"<!-- {name}:end -->"
        a, b = readme.index(start) + len(start), readme.index(end)
        readme = f"{readme[:a]}\n{text}\n{readme[b:]}"
    return readme


def texts():
    r = read()
    return {"results": results_text(r), "data": data_text(r), "limits": limits_text(r)}


def draw_flags(path):
    plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 11, "text.color": INK})
    closed, forced = (flag_view("all", o).set_index("flag") for o in ("closed", "forced"))
    order = (closed["with"] - closed["without"]).sort_values().index
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True, facecolor=GROUND)
    for ax, v, title in ((axes[0], closed, "Any closing"), (axes[1], forced, "Closed by a court or creditors")):
        v = v.loc[order]
        ax.set_facecolor(GROUND)
        ax.hlines(range(len(v)), 100 * v["without"], 100 * v["with"], color="#cfd3de", lw=3, zorder=1)
        ax.scatter(100 * v["without"], range(len(v)), s=75, color=GREY, zorder=2, edgecolor=GROUND, lw=1.5, label="Without the flag")
        ax.scatter(100 * v["with"], range(len(v)), s=75, color=ACCENT, zorder=3, edgecolor=GROUND, lw=1.5, label="With the flag")
        ax.set_title(title, loc="left", fontsize=12, fontweight="bold", color=INK, pad=10)
        ax.set_xlim(0)
        ax.xaxis.set_major_formatter(lambda x, _: f"{x:g}%")
        ax.grid(axis="x", color=LINE, lw=1)
        ax.set_axisbelow(True)
        ax.tick_params(length=0, colors=INK)
        ax.spines[:].set_visible(False)
    axes[0].set_yticks(range(len(order)), [SHORT[f] for f in order])
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper right", ncols=2, frameon=False, bbox_to_anchor=(0.985, 1.0))
    fig.tight_layout(rect=(0, 0, 1, 0.95), w_pad=3)
    # keep the matplotlib version out of the file
    fig.savefig(path, dpi=150, facecolor=GROUND, metadata={"Software": None})
    plt.close(fig)


if __name__ == "__main__":
    readme = ROOT / "README.md"
    readme.write_text(fill(readme.read_text(), texts()))
    draw_flags(ROOT / "docs/flags.png")
