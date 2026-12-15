"""Find sign-preserving variable automorphisms of an anonymous CNF.

recognize(clauses, nvars) uses only signed integer literals and the declared
number of variables. Its witnesses are checked permutations, encoded by the
positive images of variables 1 through nvars. A capped result can provide
useful automorphisms without generating the entire group.
"""

from collections import Counter, defaultdict
import json
import sys
import time


MAX_WITNESSES = 12
MAX_SEARCH_NODES = 100_000


def _normalize(clauses, nvars):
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


class _Search:
    def __init__(self, clauses, nvars):
        self.clauses = clauses
        self.clause_set = set(clauses)
        self.nvars = nvars
        # Vertices 0..nvars-1 are variables. Each remaining vertex is one
        # clause. The two edge lists at a vertex distinguish positive and
        # negative occurrences, including both when a clause is tautological.
        self.neighbors = [([], []) for _ in range(nvars + len(clauses))]
        for index, clause in enumerate(clauses, start=nvars):
            for lit in clause:
                var = abs(lit) - 1
                sign = int(lit < 0)
                self.neighbors[var][sign].append(index)
                self.neighbors[index][sign].append(var)
        self.literal_count = sum(map(len, clauses))
        self.metrics = {
            "node_limit": MAX_SEARCH_NODES,
            "witness_limit": MAX_WITNESSES,
            "variables": nvars,
            "clauses": len(clauses),
            "literal_incidences": self.literal_count,
            "search_nodes": 0,
            "refinement_rounds": 0,
            "incidence_visits": 0,
            "pairs_attempted": 0,
            "pairs_completed": 0,
            "complete_maps_checked": 0,
            "mapped_literal_checks": 0,
            "witnesses": 0,
            "witness_costs": [],
            "stop_reason": "exhausted",
        }

    def refine(self, left, right):
        """Use the same colour IDs on both copies and reject unequal cells."""
        count = len(set(left))
        while True:
            palette = {}

            def recolor(colors):
                result = []
                for i, (pos, neg) in enumerate(self.neighbors):
                    key = (colors[i],
                           tuple(sorted(colors[j] for j in pos)),
                           tuple(sorted(colors[j] for j in neg)))
                    result.append(palette.setdefault(key, len(palette)))
                return result

            left, right = recolor(left), recolor(right)
            self.metrics["refinement_rounds"] += 1
            # Each literal is seen at its two endpoints, in both copies.
            self.metrics["incidence_visits"] += 4 * self.literal_count
            if Counter(left) != Counter(right):
                return None
            if len(palette) == count:
                return left, right
            count = len(palette)

    @staticmethod
    def pin(colors, vertex, mark):
        pinned = colors.copy()
        pinned[vertex] = mark
        return pinned

    def variable_cells(self, colors):
        cells = defaultdict(list)
        for variable in range(self.nvars):
            cells[colors[variable]].append(variable)
        return cells

    def completion(self, left_cells, right_cells):
        """A deterministic total bijection extending the individualizations."""
        images = [0] * self.nvars
        for color, sources in left_cells.items():
            targets = right_cells[color]
            common = set(sources).intersection(targets)
            for i in common:
                images[i] = i + 1
            remaining_targets = iter(j for j in targets if j not in common)
            for i in sources:
                if i not in common:
                    images[i] = next(remaining_targets) + 1
        return images

    def preserves_formula(self, images):
        self.metrics["complete_maps_checked"] += 1
        self.metrics["mapped_literal_checks"] += self.literal_count
        image = set()
        for clause in self.clauses:
            mapped = (images[lit - 1] if lit > 0 else -images[-lit - 1] for lit in clause)
            image.add(tuple(sorted(mapped)))
        return image == self.clause_set

    def witness(self, stable, base, target):
        """Find the first witness for one base/target pair by bounded DFS."""
        # Each stack frame holds a node's colours and a lazy iterator of the
        # possible images of one variable. No copy of a sibling is allocated
        # until that sibling is visited.
        stack = [(stable, stable, base, iter((target,)))]
        while stack:
            left, right, source, targets = stack[-1]
            target = next(targets, None)
            if target is None:
                stack.pop()
                continue
            if self.metrics["search_nodes"] == MAX_SEARCH_NODES:
                self.metrics["stop_reason"] = "node_limit"
                return None
            self.metrics["search_nodes"] += 1
            mark = max(left) + 1
            refined = self.refine(self.pin(left, source, mark),
                                  self.pin(right, target, mark))
            if refined is None:
                continue
            left, right = refined
            sources, destinations = self.variable_cells(left), self.variable_cells(right)
            images = self.completion(sources, destinations)
            if self.preserves_formula(images):
                return images
            ambiguous = [cell for cell in sources.values() if len(cell) > 1]
            if ambiguous:
                cell = min(ambiguous, key=lambda vs: (len(vs), vs[0]))
                source = cell[0]
                stack.append((left, right, source, iter(destinations[left[source]])))
        return None

    def run(self):
        found = []
        if self.nvars < 2:
            return found, self.metrics
        initial = [0] * self.nvars + [1] * len(self.clauses)
        stable, _ = self.refine(initial, initial)
        # Earlier base variables are fixed pointwise. Distinct targets give
        # distinct witnesses, and distinct bases have different first moved
        # variables. These are stabilizer-chain representatives.
        for base in range(self.nvars):
            targets = [j for j in range(base + 1, self.nvars) if stable[j] == stable[base]]
            for target in targets:
                self.metrics["pairs_attempted"] += 1
                images = self.witness(stable, base, target)
                if self.metrics["stop_reason"] == "node_limit":
                    return found, self.metrics
                self.metrics["pairs_completed"] += 1
                if images is not None:
                    found.append(images)
                    self.metrics["witnesses"] = len(found)
                    self.metrics["witness_costs"].append({
                        "base": base + 1,
                        "image": target + 1,
                        **{key: self.metrics[key] for key in (
                            "search_nodes", "refinement_rounds", "incidence_visits",
                            "complete_maps_checked", "mapped_literal_checks")},
                    })
                    if len(found) == MAX_WITNESSES:
                        self.metrics["stop_reason"] = "witness_limit"
                        return found, self.metrics
            if targets:
                pinned = self.pin(stable, base, max(stable) + 1)
                stable, _ = self.refine(pinned, pinned)
        return found, self.metrics


def recognize(clauses, nvars):
    """Return checked permutations and deterministic work counters.

    The formula is a set of clauses, each a set of signed literals. Empty
    clauses, tautologies and declared but unmentioned variables are retained.
    The DFS budget is shared across all base/target searches. Refinements of
    the fixed prefix and final formula checks are charged in separate fields.
    """
    return _Search(_normalize(clauses, nvars), nvars).run()


if __name__ == "__main__":
    request = json.load(sys.stdin)
    if not isinstance(request, dict) or set(request) != {"nvars", "clauses"}:
        raise SystemExit("expected exactly the JSON fields nvars and clauses")
    if not isinstance(request["clauses"], list) or not all(
        isinstance(clause, list) for clause in request["clauses"]
    ):
        raise SystemExit("clauses must be a JSON array of arrays of signed integers")
    wall, cpu = time.perf_counter(), time.process_time()
    permutations, metrics = recognize(request["clauses"], request["nvars"])
    out = {"permutations": permutations, "metrics": metrics}
    if sys.argv[1:] == ["--measure"]:
        out["timing"] = {"wall_s": time.perf_counter()-wall, "cpu_s": time.process_time()-cpu}
    json.dump(out, sys.stdout, sort_keys=True, separators=(",", ":"))
    sys.stdout.write("\n")
