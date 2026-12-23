"""Chart builders. Each function returns a matplotlib Figure."""

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd

plt.rcParams.update({
    "figure.figsize": (9, 4.8),
    "axes.grid": True,
    "grid.alpha": 0.3,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titleweight": "bold",
})


def _finish(fig):
    fig.tight_layout()
    return fig


def histogram(df, col, bins=30):
    values = pd.to_numeric(df[col], errors="coerce").dropna()
    fig, ax = plt.subplots()
    ax.hist(values, bins=bins, color="#4C72B0")
    ax.set_title(f"Histogram of {col}")
    ax.set_xlabel(col)
    ax.set_ylabel("Frequency")
    return _finish(fig)


def bar_chart(df, col, top=15, horizontal=True):
    values = df[col].dropna().astype(str)
    values = values[values != "Unknown"]
    counts = values.value_counts().head(top)
    fig, ax = plt.subplots(figsize=(9, 5))
    if horizontal:
        ax.barh(counts.index[::-1], counts.values[::-1], color="#4C72B0")
        ax.set_xlabel("Count")
    else:
        ax.bar(counts.index, counts.values, color="#4C72B0")
        ax.set_ylabel("Count")
        ax.tick_params(axis="x", rotation=45)
    ax.set_title(f"Top {min(top, len(counts))} values of {col}")
    return _finish(fig)


def pie_chart(df, col, top=8):
    values = df[col].dropna().astype(str)
    values = values[values != "Unknown"]
    counts = values.value_counts()
    if len(counts) > top:
        head = counts.head(top)
        other = counts.iloc[top:].sum()
        counts = head.copy()
        counts["Other"] = other
    fig, ax = plt.subplots(figsize=(7, 6))
    ax.pie(counts.values, labels=counts.index, autopct="%1.1f%%", startangle=90,
           colors=plt.cm.Set2.colors[: len(counts)])
    ax.set_title(f"Share of {col}")
    return _finish(fig)


def box_plot(df, col, group_col=None):
    values = pd.to_numeric(df[col], errors="coerce")
    fig, ax = plt.subplots(figsize=(10, 5))
    if group_col:
        series = df[group_col].astype("string").fillna("(missing)")
        groups = series.value_counts().head(8).index
        data = [values[series == g].dropna().values for g in groups]
        ax.boxplot(data, vert=False, patch_artist=True, widths=0.6,
                   boxprops=dict(facecolor="#4C72B0", alpha=0.7),
                   medianprops=dict(color="#C44E52", linewidth=2))
        ax.set_yticklabels([str(g)[:40] for g in groups])
        ax.set_title(f"{col} by {group_col}")
    else:
        ax.boxplot(values.dropna(), vert=False, patch_artist=True, widths=0.5,
                   boxprops=dict(facecolor="#4C72B0", alpha=0.7),
                   medianprops=dict(color="#C44E52", linewidth=2))
        ax.set_title(f"Box plot of {col}")
    ax.set_xlabel(col)
    return _finish(fig)


def scatter(df, x, y, sample=3000):
    data = df[[x, y]].apply(pd.to_numeric, errors="coerce").dropna()
    if len(data) > sample:
        data = data.sample(n=sample, random_state=42)
    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.scatter(data[x], data[y], s=10, alpha=0.4, color="#4C72B0")
    ax.set_title(f"{y} against {x}")
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    return _finish(fig)


def line_chart(df, x, y):
    d = df[[x, y]].dropna()
    if d.empty:
        raise ValueError(f"No rows where both {x} and {y} have values")

    g = d.groupby(x, as_index=False)[y].mean()

    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(g[x], g[y], marker="o", linewidth=1.6, markersize=3)
    ax.set_xlabel(x)
    ax.set_ylabel(f"Average {y}")
    ax.set_title(f"Average {y} by {x}")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    return fig

def correlation_heatmap(df, cols=None):
    cols = cols or df.select_dtypes(include="number").columns.tolist()
    corr = df[cols].apply(pd.to_numeric, errors="coerce").corr()
    fig, ax = plt.subplots(figsize=(max(6, len(cols) * 0.7), max(5, len(cols) * 0.6)))
    image = ax.imshow(corr, cmap="coolwarm", vmin=-1, vmax=1)
    ax.set_xticks(range(len(cols)))
    ax.set_xticklabels(cols, rotation=45, ha="right")
    ax.set_yticks(range(len(cols)))
    ax.set_yticklabels(cols)
    for i in range(len(cols)):
        for j in range(len(cols)):
            ax.text(j, i, f"{corr.values[i, j]:.2f}", ha="center", va="center", fontsize=7,
                    color="white" if abs(corr.values[i, j]) > 0.5 else "black")
    ax.set_title("Correlation heatmap")
    fig.colorbar(image, ax=ax, shrink=0.8)
    return _finish(fig)
