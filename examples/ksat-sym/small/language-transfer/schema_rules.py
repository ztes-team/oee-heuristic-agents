# Downstream interpreter. A macro number is meaningful only in the supplied
# language. This layer neither synthesizes relations nor recovers partitions.
def sr_channels(clauses, nvars):
    channels = {}
    for clause in clauses:
        row = sorted(set(clause))
        if not row or any(not 1 <= abs(x) <= nvars for x in row):
            return None
        if row[0] > 0:
            sign = 1
        elif row[-1] < 0:
            sign = -1
        else:
            return None
        channels.setdefault(sign, set()).add((*sorted(abs(x) for x in row),))
    return channels


def sr_coverage(edges, blocks):
    # Count distinct observed k-subsets. Each must lie in a block. Equality
    # with the maximum count proves that no subset in any block is missing.
    if not edges or not blocks or not blocks[0]:
        return None
    width = len(blocks[0])
    if any(len(block) != width for block in blocks):
        return None
    owner = {x: i for i in range(len(blocks)) for x in blocks[i]}
    arity = min(len(edge) for edge in edges)
    if arity < 1 or arity > width:
        return None
    for edge in edges:
        if len(edge) != arity or len({owner[x] for x in edge}) != 1:
            return None
    number = 1
    for i in range(1, arity + 1):
        number = number * (width - i + 1) // i
    if len(edges) != len(blocks) * number:
        return None
    return [arity, width]


def sr_coordinates(axes, indices):
    first = axes[indices[0]]
    if len(indices) == 1 or indices[0] == indices[1]:
        return ["single", first]
    second = axes[indices[1]]
    owner = {x: i for i in range(len(second)) for x in second[i]}
    coordinates = []
    for block in first:
        if len(block) != len(second):
            return None
        row = [0] * len(second)
        for x in block:
            column = owner[x]
            if row[column]:
                return None
            row[column] = x
        coordinates.append(row)
    return ["product", coordinates]


def fit_schema(clauses, nvars, language):
    if language is None:
        return None
    axes = interpret_language(clauses, nvars, language)
    channels = sr_channels(clauses, nvars)
    if not axes or not channels:
        return None
    # Try every compatible macro assignment; stop at the first compatible
    # joint layout. Macro order comes from the induced vocabulary.
    candidates = [[]]
    for sign in sorted(channels, reverse=True):
        matches = []
        for axis in range(len(axes)):
            coverage = sr_coverage(channels[sign], axes[axis])
            if coverage is not None:
                arity, width = coverage
                matches.append({"sign": sign, "macro": axis,
                                "subset": "whole" if width == arity else arity})
        candidates = [prefix + [entry] for prefix in candidates for entry in matches]
    for option in candidates:
        table = sr_coordinates(axes, [cell["macro"] for cell in option])
        if table is not None:
            return {"layout": table[0], "channels": option}
    return None


def sr_schema_grid(clauses, nvars, language, schema):
    if schema is None or language is None or "channels" not in schema or "layout" not in schema:
        return None
    axes = interpret_language(clauses, nvars, language)
    observations = sr_channels(clauses, nvars)
    if not axes or not observations:
        return None
    cells = schema["channels"]
    signs = sorted(observations, reverse=True)
    if len(cells) != len(signs):
        return None
    indices = []
    for i in range(len(signs)):
        cell = cells[i]
        if set(cell) != {"macro", "sign", "subset"} or cell["sign"] != signs[i]:
            return None
        index = cell["macro"]
        if index not in range(len(axes)):
            return None
        coverage = sr_coverage(observations[signs[i]], axes[index])
        if coverage is None:
            return None
        arity, width = coverage
        if arity != (width if cell["subset"] == "whole" else cell["subset"]):
            return None
        indices.append(index)
    table = sr_coordinates(axes, indices)
    if table is None or table[0] != schema["layout"]:
        return None
    return table[1]


def validates_schema(clauses, nvars, language, schema):
    return sr_schema_grid(clauses, nvars, language, schema) is not None


def sr_generators(domain, grid, layout):
    # Same alternation as the earlier experiment so an identical order of
    # reconstructed coordinates leads to the same candidate maps.
    generators = []
    affected = grid if layout == "product" else grid[:1]
    for i in range(max(len(grid), len(grid[0])) - 1):
        if i + 1 < len(grid):
            perm = domain[:]
            for j in range(len(grid[i])):
                a, b = grid[i][j], grid[i+1][j]
                perm[a-1], perm[b-1] = b, a
            generators.append(perm)
        if i + 1 < len(grid[0]):
            perm = domain[:]
            for block in affected:
                a, b = block[i], block[i+1]
                perm[a-1], perm[b-1] = b, a
            generators.append(perm)
    return generators


def instantiate_maps(clauses, nvars, language, schema):
    metrics = {"witnesses": 0, "complete_maps_checked": 0, "stop_reason": "schema_mismatch"}
    grid = sr_schema_grid(clauses, nvars, language, schema)
    if grid is None:
        return [[], metrics]
    original = {(*sorted(set(clause)),) for clause in clauses}
    domain = [x for x in range(1, nvars + 1)]
    generators = sr_generators(domain, grid, schema["layout"])
    queue = [domain]
    seen = {(*domain,)}
    maps = []
    for step in range(13):
        if step >= len(queue):
            break
        parent = queue[step]
        for generator in generators:
            perm = [generator[x-1] for x in parent]
            key = (*perm,)
            if key in seen:
                continue
            seen.add(key)
            metrics["complete_maps_checked"] += 1
            image = {(*sorted(perm[x-1] if x > 0 else -perm[-x-1] for x in clause),)
                     for clause in original}
            if sorted(perm) != domain or image != original:
                metrics["stop_reason"] = "invalid_map"
                return [[], metrics]
            maps.append(perm)
            metrics["witnesses"] = len(maps)
            if len(maps) == 12:
                metrics["stop_reason"] = "witness_limit"
                return [maps, metrics]
            queue.append(perm)
    metrics["stop_reason"] = "exhausted"
    return [maps, metrics]
