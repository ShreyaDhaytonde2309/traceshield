from collections import defaultdict

import networkx as nx

CASH_ACCOUNT = "000000000000"


def nothing_locked(account_number, moment):
    return 0


def follow(reported, later_transfers, amount_paise, locked=nothing_locked):
    tagged = defaultdict(int)
    graph = nx.DiGraph()
    move_tag(graph, reported, amount_paise)
    tagged[reported["to_account"]] = amount_paise
    for transfer in later_transfers:
        source = transfer["from_account"]
        if source == reported["from_account"]:
            continue
        free = tagged.get(source, 0) - locked(source, transfer.get("settled_at"))
        moved = min(transfer["amount_paise"], max(free, 0))
        if moved:
            tagged[source] -= moved
            tagged[transfer["to_account"]] += moved
            move_tag(graph, transfer, moved)
    return graph, {account: value for account, value in tagged.items() if value}


def move_tag(graph, transfer, amount_paise):
    source, target = transfer["from_account"], transfer["to_account"]
    if not graph.has_edge(source, target):
        graph.add_edge(source, target, tagged_paise=0, transfers=0)
    graph[source][target]["tagged_paise"] += amount_paise
    graph[source][target]["transfers"] += 1


def describe(graph, holdings, victim, bank_codes):
    hops = nx.single_source_shortest_path_length(graph, victim)
    sitting = [
        {
            "account": account,
            "bank_code": bank_codes[account],
            "tagged_paise": value,
            "hops": hops[account],
        }
        for account, value in holdings.items()
        if account not in (victim, CASH_ACCOUNT)
    ]
    return {
        "holdings": sorted(
            sitting, key=lambda item: (-item["tagged_paise"], item["account"])
        ),
        "cashed_out_paise": holdings.get(CASH_ACCOUNT, 0),
        "returned_paise": holdings.get(victim, 0),
        "edges": [
            {"from_account": source, "to_account": target, **data}
            for source, target, data in graph.edges(data=True)
        ],
    }
