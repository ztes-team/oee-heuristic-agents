def checked_first_use(formula, maps, prefix):
    admitted = [{"id": i + 1, "images": maps[i]} for i in range(len(maps))]
    steps = []
    images = set()
    learned = set()
    for event in prefix:
        if not valid_step(formula["clauses"], formula["nvars"], steps, admitted, event):
            return None
        steps.append(event)
        if event["type"] == "learn":
            learned.add(event["id"])
        if event["type"] == "orbit":
            if event["source"] not in learned:
                return None
            images.add(event["id"])
        if event["type"] in ("propagate", "conflict") and event["clause"] in images:
            if len(steps) != len(prefix):
                return None
            return use_witness(steps, len(steps) - 1)
    return None
