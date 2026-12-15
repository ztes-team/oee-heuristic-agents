# A finite, data-driven partition language for signed uniform hypergraphs.
# Only bounded loops and the S1 library namespace are used. Domain = 1..nvars.
def read_formula(clauses, nvars):
    if nvars < 1:
        return None
    formula = set()
    for clause in clauses:
        literals = set(clause)
        if not literals or any(not 1 <= abs(x) <= nvars for x in literals):
            return None
        formula.add((*sorted(literals),))
    if not formula:
        return None
    channels = {}
    for clause in sorted(formula):
        if clause[0] > 0:
            sign = 1
        elif clause[-1] < 0:
            sign = -1
        else:
            return None
        channels.setdefault(sign, []).append([abs(x) for x in clause])
    return [formula, channels]


def components(edges, nvars):
    # Check a partition into complete, uniform families of subsets.
    arity = len(edges[0])
    neighbors = [set() for i in range(nvars + 1)]
    remaining = set()
    for edge in edges:
        if len(edge) != arity:
            return None
        remaining.update(edge)
        first = edge[0]
        for other in edge[1:]:
            neighbors[first].add(other)
            neighbors[other].add(first)
    if len(remaining) != nvars:
        return None
    blocks = []
    for var in range(1, nvars + 1):
        if var not in remaining:
            continue
        remaining.remove(var)
        pending = [var]
        block = []
        for step in range(nvars):
            if not pending:
                break
            cur = pending.pop()
            block.append(cur)
            for other in neighbors[cur]:
                if other in remaining:
                    remaining.remove(other)
                    pending.append(other)
        blocks.append(sorted(block))
    width = len(blocks[0])
    if any(len(block) != width for block in blocks):
        return None
    # Every distinct edge lies in its component. Equality to the maximum
    # number of distinct edges proves exact subset coverage in every block.
    expected = 1
    for i in range(1, arity + 1):
        expected = expected * (width - i + 1) // i
    if len(edges) != len(blocks) * expected:
        return None
    return [blocks, arity]


def product_grid(first, second):
    if len(first[0]) != len(second) or len(second[0]) != len(first):
        return None
    coordinates = {var: i for i in range(len(second)) for var in second[i]}
    grid = []
    for block in first:
        slots = [0] * len(second)
        for var in block:
            i = coordinates[var]
            if slots[i]:
                return None
            slots[i] = var
        grid.append(slots)
    return grid


def learn(clauses, nvars):
    # Give whole-block subset descriptions priority over observed constants.
    data = read_formula(clauses, nvars)
    if data is None:
        return None
    channels = data[1]
    partitions = []
    patterns = []
    for sign in sorted(channels, reverse=True):
        part = components(channels[sign], nvars)
        if part is None:
            return None
        blocks, arity = part
        patterns.append({"sign": sign, "subset": "whole" if arity == len(blocks[0]) else arity})
        partitions.append(blocks)
    if len(partitions) == 1:
        layout = "one-partition"
    elif partitions[0] == partitions[1]:
        layout = "shared-partition"
    elif product_grid(partitions[0], partitions[1]) is not None:
        layout = "product"
    else:
        return None
    return {"layout": layout, "channels": patterns}


def match(channels, nvars, schema):
    # Interpret the stored subset expressions and layout on fresh clauses.
    if schema is None:
        return None
    patterns = schema["channels"]
    if [p["sign"] for p in patterns] != sorted(channels, reverse=True):
        return None
    partitions = []
    for pattern in patterns:
        part = components(channels[pattern["sign"]], nvars)
        if part is None:
            return None
        blocks, arity = part
        k = pattern["subset"]
        required = len(blocks[0]) if k == "whole" else k
        if required != arity:
            return None
        partitions.append(blocks)
    layout = schema["layout"]
    if layout == "one-partition" and len(partitions) == 1:
        return partitions[0]
    if layout == "shared-partition" and len(partitions) == 2 and partitions[0] == partitions[1]:
        return partitions[0]
    if layout == "product" and len(partitions) == 2:
        return product_grid(partitions[0], partitions[1])
    return None


def fits(clauses, nvars, schema):
    data = read_formula(clauses, nvars)
    return data is not None and match(data[1], nvars, schema) is not None


def swap_generators(domain, grid, layout):
    # Block exchanges transport each within-block generator between blocks.
    # A coordinate exchange in a product acts simultaneously on all blocks.
    affected = grid if layout == "product" else grid[:1]
    generators = []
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


def apply_schema(clauses, nvars, schema):
    metrics = {"witnesses": 0, "complete_maps_checked": 0, "stop_reason": "schema_mismatch"}
    data = read_formula(clauses, nvars)
    if data is None:
        return [[], metrics]
    formula, channels = data
    grid = match(channels, nvars, schema)
    if grid is None:
        return [[], metrics]
    domain = [v for v in range(1, nvars + 1)]
    generators = swap_generators(domain, grid, schema["layout"])
    queue = [domain]
    seen = {(*domain,)}
    maps = []
    # At most 12 accepted nonidentity maps are needed, plus the identity.
    for step in range(13):
        if step == len(queue):
            break
        parent = queue[step]
        for generator in generators:
            perm = [generator[var - 1] for var in parent]
            key = (*perm,)
            if key in seen:
                continue
            seen.add(key)
            metrics["complete_maps_checked"] += 1
            renamed = {(*sorted(perm[x-1] if x > 0 else -perm[-x-1] for x in clause),)
                       for clause in formula}
            if renamed != formula:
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
