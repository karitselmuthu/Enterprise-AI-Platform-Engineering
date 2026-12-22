"""Code-owned deterministic ordering for AI SDLC Work Intake (triage prioritize).

Separates probabilistic LLM triage proposals from deterministic graph/readiness
rules so ordering/rank/cycle errors require zero model repair calls and every edit
is surfaced under '## Corrections made by code'.
"""

import heapq
import re

TIER = {"start now": 0, "next": 1, "defer": 2, "needs detail first": 3}
GROUP = {"start now": 0, "next": 1, "defer": 2, "needs detail first": 2}
LABEL = {
    "start now": "Start now",
    "next": "Next",
    "defer": "Defer",
    "needs detail first": "Needs detail first",
}
HEADER = "| Rank | Issue | Decision | Why | Depends on | Questions for the product owner |"
CORRECTIONS = "Corrections made by code"


def _id(cell: str) -> str:
    return cell.strip().strip("`")


def _decision(cell: str) -> str:
    return cell.strip().strip("*`").lower()


def cycles(deps: dict[str, list[str]], ids: list[str]) -> set[str]:
    """Return issue IDs sitting on a dependency cycle via Kahn pruning + DFS self-reachability."""
    known = set(ids)
    edges = {i: [d for d in dict.fromkeys(deps.get(i, [])) if d in known] for i in ids}
    indeg = {i: len(edges[i]) for i in ids}
    users: dict[str, list[str]] = {i: [] for i in ids}
    for i in ids:
        for d in edges[i]:
            users[d].append(i)

    todo = [i for i in ids if indeg[i] == 0]
    while todo:
        node = todo.pop()
        for user in users[node]:
            indeg[user] -= 1
            if indeg[user] == 0:
                todo.append(user)
    left = [i for i in ids if indeg[i] > 0]

    def _reaches_self(start: str) -> bool:
        seen: set[str] = set()
        stack = list(edges[start])
        while stack:
            cur = stack.pop()
            if cur == start:
                return True
            if cur not in seen:
                seen.add(cur)
                stack.extend(edges[cur])
        return False

    return {i for i in left if _reaches_self(i)}


def reorder(
    table: list[list[str]],
    ids: list[str],
    status: dict[str, str],
    deps: dict[str, list[str]],
) -> tuple[list[list[str]] | None, list[str]]:
    """Enforce readiness, dependency cycles, urgency inheritance, and topological ranks 1..N."""
    if not table:
        return None, []
    known = set(ids)
    if any(len(r) < 6 or _id(r[1]) not in known or _decision(r[2]) not in TIER for r in table):
        return None, []

    notes: list[str] = []
    kept: dict[str, list[str]] = {}
    for row in table:
        iid = _id(row[1])
        if iid in kept:
            notes.append(f"{iid} was listed more than once; the first row was kept")
            continue
        kept[iid] = list(row)

    model_pos = {iid: n for n, iid in enumerate(kept)}
    dec = {iid: _decision(row[2]) for iid, row in kept.items()}
    loop = cycles(deps, ids)

    for iid in kept:
        if status.get(iid) != "Ready" and dec[iid] in ("start now", "next"):
            notes.append(
                f"{iid} is {status.get(iid, 'not scored')}, "
                f"so {LABEL[dec[iid]]} became Needs detail first"
            )
            dec[iid] = "needs detail first"
        if iid in loop and dec[iid] != "needs detail first":
            notes.append(
                f"{iid} is in a dependency cycle, so {LABEL[dec[iid]]} became Needs detail first"
            )
            dec[iid] = "needs detail first"
        if iid in loop:
            partners = [d for d in deps.get(iid, []) if d in loop]
            question = f"Dependency cycle with {', '.join(partners)}: which comes first?"
            if question not in kept[iid][5]:
                cell = kept[iid][5].strip()
                kept[iid][5] = (
                    question if cell.lower() in ("", "none", "-") else f"{cell} {question}"
                )
                notes.append(
                    f"{iid} received a product-owner question to resolve its dependency cycle"
                )

    def _prereqs(iid: str) -> list[str]:
        return [
            d
            for d in dict.fromkeys(deps.get(iid, []))
            if d in kept and d != iid and not (iid in loop and d in loop)
        ]

    indeg = {iid: len(_prereqs(iid)) for iid in kept}
    users: dict[str, list[str]] = {iid: [] for iid in kept}
    for iid in kept:
        for dep in _prereqs(iid):
            users[dep].append(iid)

    left = dict(indeg)
    queue = [iid for iid in kept if indeg[iid] == 0]
    topo: list[str] = []
    while queue:
        cur = queue.pop(0)
        topo.append(cur)
        for user in users[cur]:
            left[user] -= 1
            if left[user] == 0:
                queue.append(user)

    for iid in topo:
        reqs = _prereqs(iid)
        if not reqs or dec[iid] not in ("start now", "next"):
            continue
        worst_dep = max(reqs, key=lambda d: TIER[dec[d]])
        if TIER[dec[worst_dep]] > TIER[dec[iid]]:
            notes.append(
                f"{iid} depends on {worst_dep} ({LABEL[dec[worst_dep]]}), "
                f"so {LABEL[dec[iid]]} became {LABEL[dec[worst_dep]]}"
            )
            dec[iid] = dec[worst_dep]

    heap = [(GROUP[dec[iid]], model_pos[iid], iid) for iid in kept if indeg[iid] == 0]
    heapq.heapify(heap)
    ranked: list[str] = []
    while heap:
        _, _, cur = heapq.heappop(heap)
        ranked.append(cur)
        for user in users[cur]:
            indeg[user] -= 1
            if indeg[user] == 0:
                heapq.heappush(heap, (GROUP[dec[user]], model_pos[user], user))

    if ranked != list(kept):
        notes.append(
            "Ranks were set by code: Start now, then Next, then the rest, "
            "preserving model order within each group and never ranking above a prerequisite"
        )

    out: list[list[str]] = []
    for idx, iid in enumerate(ranked, 1):
        row = list(kept[iid])
        row[0] = str(idx)
        row[2] = LABEL[dec[iid]]
        out.append(row)
    return out, notes


def apply(text: str, table: list[list[str]], notes: list[str]) -> str:
    """Replace the '## Proposed order' table and append '## Corrections made by code'."""
    match = re.search(r"(?ms)^## Proposed order[^\n]*\n(.*?)(?=^## |\Z)", text)
    if not match or not table:
        return text
    body = match.group(1)
    lines = body.splitlines()
    first = next((n for n, line in enumerate(lines) if line.strip().startswith("|")), None)
    if first is None:
        return text
    last = first
    while last + 1 < len(lines) and lines[last + 1].strip().startswith("|"):
        last += 1
    header = lines[first].strip()
    new_table = [
        header if header.startswith("|") else HEADER,
        "|" + "---|" * len(table[0]),
        *["| " + " | ".join(cell.strip() for cell in row) + " |" for row in table],
    ]
    new_body = "\n".join(lines[:first] + new_table + lines[last + 1 :]) + (
        "\n" if body.endswith("\n") else ""
    )
    updated = text[: match.start(1)] + new_body + text[match.end(1) :]
    updated = re.sub(rf"(?ms)^## {CORRECTIONS}\n.*?(?=^## |\Z)", "", updated).rstrip() + "\n"
    if notes:
        deduped = "\n".join(f"- {note}" for note in dict.fromkeys(notes))
        updated += f"\n## {CORRECTIONS}\n{deduped}\n"
    return updated
