def target(sources, key):
    visited = set()
    while True:
        if key in visited or key not in sources:
            raise ValueError("broken reference")
        visited.add(key)
        source = sources[key]
        if source.get("private"):
            return None
        if "title" in source:
            return key
        key = source["alias"]
