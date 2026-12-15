"""Recognize the pairwise PHP(n+1,n) schema under sign-preserving renaming.

The only instance data used are the signed clauses and the variable count.
Variable images use the same one-based representation as the generic recognizer.
"""

from collections import deque


MAX_WITNESSES = 12


def _normalize(clauses, nvars):
    """Match the generic recognizer's set-of-clauses, set-of-literals convention."""
    if type(nvars) is not int or nvars < 0:
        raise ValueError("nvars must be a nonnegative integer")
    formula = set()
    for clause in clauses:
        literals = set()
        for lit in clause:
            if type(lit) is not int or not 1 <= abs(lit) <= nvars:
                raise ValueError("a literal must be a nonzero integer in the declared range")
            literals.add(lit)
        formula.add(tuple(sorted(literals)))
    return sorted(formula)


def _reconstruct(clauses, nvars):
    """Return the variable grid or None if some clause or incidence fails the schema."""
    rows = []
    neighbors = [[] for _ in range(nvars + 1)]
    for clause in clauses:
        if clause and clause[0] > 0:  # A normalized clause is sorted.
            rows.append(clause)
        elif len(clause) == 2 and clause[1] < 0:
            a, b = -clause[0], -clause[1]
            neighbors[a].append(b)
            neighbors[b].append(a)
        else:
            return None

    row_count = len(rows)
    column_count = row_count - 1
    if column_count < 1 or nvars != row_count * column_count:
        return None
    row_variables = set()
    for row in rows:
        if len(row) != column_count or not row_variables.isdisjoint(row):
            return None
        row_variables.update(row)
    # The validated range and the known row sizes now imply full variable coverage.

    column_of = [-1] * (nvars + 1)
    columns_found = 0
    for start in range(1, nvars + 1):
        if column_of[start] != -1:
            continue
        column_of[start] = columns_found
        stack = [start]
        size = 0
        while stack:
            variable = stack.pop()
            size += 1
            if len(neighbors[variable]) != row_count - 1:
                return None
            for other in neighbors[variable]:
                if column_of[other] == -1:
                    column_of[other] = columns_found
                    stack.append(other)
        # Distinct binary negative clauses define a simple graph. Size and
        # degree together certify that this component contains every pair.
        if size != row_count:
            return None
        columns_found += 1
    if columns_found != column_count:
        return None

    # Normalized positive clauses are lexically sorted and disjoint, hence
    # rows are ordered by their minimum variable. Columns were visited in the
    # same minimum-ID order. No training seed or original name enters either.
    grid = []
    for row in rows:
        slots = [0] * column_count
        for variable in row:
            column = column_of[variable]
            if slots[column]:
                return None
            slots[column] = variable
        grid.append(slots)
    return grid


def _adjacent_generators(grid, nvars):
    """Alternate adjacent row and column swaps, beginning with the first two rows."""
    generators = []
    for i in range(len(grid) - 1):
        row_swap = list(range(1, nvars + 1))
        for a, b in zip(grid[i], grid[i + 1]):
            row_swap[a - 1], row_swap[b - 1] = b, a
        generators.append(row_swap)
        if i + 1 < len(grid[0]):
            column_swap = list(range(1, nvars + 1))
            for row in grid:
                a, b = row[i], row[i + 1]
                column_swap[a - 1], column_swap[b - 1] = b, a
            generators.append(column_swap)
    return generators


def _preserves_formula(images, clauses, original):
    """Verify the entire clause image, including signs."""
    image = set()
    for clause in clauses:
        mapped = (images[lit - 1] if lit > 0 else -images[-lit - 1] for lit in clause)
        image.add(tuple(sorted(mapped)))
    return image == original


def recognize(clauses, nvars):
    """Return up to 12 checked nonidentity permutations and diagnostic counts.

    Enumerate the group in breadth-first order of generator products. The cap
    therefore also applies when the list of adjacent swaps alone is shorter
    than the generic recognizer's budget.
    """
    clauses = _normalize(clauses, nvars)
    literal_count = sum(map(len, clauses))
    metrics = {
        "variables": nvars,
        "clauses": len(clauses),
        "literal_incidences": literal_count,
        "witness_limit": MAX_WITNESSES,
        "complete_maps_checked": 0,
        "mapped_literal_checks": 0,
        "witnesses": 0,
        "stop_reason": "schema_mismatch",
    }
    grid = _reconstruct(clauses, nvars)
    if grid is None:
        return [], metrics

    domain = tuple(range(1, nvars + 1))
    original = set(clauses)
    generators = _adjacent_generators(grid, nvars)
    queue = deque([domain])
    seen = {domain}
    found = []
    while queue:
        parent = queue.popleft()
        for generator in generators:
            images = tuple(generator[x - 1] for x in parent)
            if images in seen:
                continue
            seen.add(images)
            metrics["complete_maps_checked"] += 1
            metrics["mapped_literal_checks"] += literal_count
            if not _preserves_formula(images, clauses, original):
                raise AssertionError("a permutation of the reconstructed grid failed verification")
            found.append(list(images))
            metrics["witnesses"] = len(found)
            if len(found) == MAX_WITNESSES:
                metrics["stop_reason"] = "witness_limit"
                return found, metrics
            queue.append(images)
    metrics["stop_reason"] = "exhausted"
    return found, metrics
