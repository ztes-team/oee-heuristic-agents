def admissible_maps(formula, nvars, maps):
    if len(maps) > 12:
        return False
    variables = [i for i in range(1, nvars + 1)]
    original = {(*sorted(set(c)),) for c in formula}
    seen = set()
    for p in maps:
        if sorted(p) != variables or all(p[k] == k + 1 for k in range(nvars)):
            return False
        key = (*p,)
        if key in seen:
            return False
        seen.add(key)
        image = {(*sorted({p[x-1] if x > 0 else -p[-x-1] for x in c}),) for c in formula}
        if image != original:
            return False
    return True
