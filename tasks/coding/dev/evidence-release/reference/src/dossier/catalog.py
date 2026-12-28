from collections import defaultdict, deque


def catalogue(records, aliases, cutoff):
    latest = {}
    for key, revision, state, text, groups in records:
        if revision <= cutoff and (key not in latest or revision >= latest[key][0]):
            latest[key] = revision, state, text, groups
    visible = {k: (text, groups) for k, (_, state, text, groups) in latest.items()
               if state == "public"}

    memo = {}

    def resolve(key):
        path = set()
        while key in aliases and key not in memo and key not in path:
            path.add(key)
            key = aliases[key]
        target = memo.get(key, key if key in visible else None)
        for node in path:
            memo[node] = target
        return target

    # Breadth-first propagation: the first support for a group has minimum depth.
    by_member = defaultdict(list)
    groups = {}
    waiting = {}
    depth = {}
    queue = deque()
    for key, (_, needs) in visible.items():
        groups[key] = [{resolve(value) for value in options} - {None} for options in needs]
        waiting[key] = set(range(len(needs)))
        if not needs:
            depth[key] = 0
            queue.append(key)
        for index, options in enumerate(groups[key]):
            for member in options:
                by_member[member].append((key, index))
    while queue:
        member = queue.popleft()
        for parent, index in by_member[member]:
            if index in waiting[parent]:
                waiting[parent].remove(index)
                if not waiting[parent]:
                    depth[parent] = depth[member] + 1
                    queue.append(parent)

    def preferred(options):
        return min((v for v in options if v in depth), key=lambda v: (depth[v], v))

    return resolve, {k: (visible[k][0], [preferred(g) for g in groups[k]]) for k in depth}
