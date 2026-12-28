"""The import inspector only follows a single redirect."""

def target(sources, key):
    return sources[key].get("alias", key)
