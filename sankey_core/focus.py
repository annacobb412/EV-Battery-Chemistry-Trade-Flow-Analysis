from __future__ import annotations

from collections import defaultdict
from dataclasses import replace

from models import EPSILON, BuildResult, LinkSpec


def _country_id(key: str) -> int | None:
    parts = key.split(":")
    for marker in ("country", "chem"):
        if marker in parts:
            i = parts.index(marker) + 1
            if i < len(parts):
                try:
                    return int(parts[i])
                except ValueError:
                    return None
    return None


def focus_on_countries(
    result: BuildResult,
    terminal_stage: str,
    country_ids: frozenset[int],
) -> BuildResult:
    """Keep only flows that (proportionally) end in the given countries' terminal nodes."""
    out_total: dict[str, float] = defaultdict(float)
    out_links: dict[str, list[LinkSpec]] = defaultdict(list)
    for link in result.links:
        out_total[link.source] += link.value
        out_links[link.source].append(link)

    memo: dict[str, float] = {}

    def frac(key: str) -> float:
        """Share of this node's throughput that ends in a focal terminal node."""
        if key in memo:
            return memo[key]
        node = result.nodes.get(key)
        if node is not None and node.stage == terminal_stage:
            value = 1.0 if _country_id(key) in country_ids else 0.0
        else:
            total = out_total.get(key, 0.0)
            value = (
                sum(l.value * frac(l.target) for l in out_links[key]) / total
                if total > EPSILON
                else 0.0
            )
        memo[key] = value
        return value

    links = []
    for link in result.links:
        value = link.value * frac(link.target)
        if value > EPSILON:
            links.append(LinkSpec(link.source, link.target, value, link.color))
    if not links:
        raise ValueError(
            f"No flow reaches {terminal_stage} nodes for country id(s) {sorted(country_ids)}."
        )
    used = {l.source for l in links} | {l.target for l in links}
    nodes = {k: n for k, n in result.nodes.items() if k in used}
    return replace(result, nodes=nodes, links=tuple(links))