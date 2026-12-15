"""Frozen decision rules and paired, single-attempt tour metrics."""


def metrics(rows, policy):
    gains = missed = accepted = initial = final = 0
    for row in rows:
        attempt = row["policies"][policy]
        assert attempt["gain"] == row["initial_length"] - attempt["after_length"]
        assert attempt["feasible"] == (len(attempt["violated_windows"]) == 0)
        gains += attempt["gain"]
        missed += bool(attempt["violated_windows"])
        accepted += attempt["accepted"]
        initial += row["initial_length"]
        final += attempt["after_length"]
    return {"starts": len(rows), "gain": gains, "deadline_attempts": missed,
            "accepted": accepted, "initial_length": initial, "final_length": final}


def decide(development, validation):
    """The test set is unavailable to this operation."""
    development_passed = development["P2"]["gain"] > development["P1"]["gain"]
    parent, child = validation["P1"], validation["P2"]
    tied = child["gain"] == parent["gain"]
    strict_gain = child["gain"] > parent["gain"]
    fewer_missed = child["deadline_attempts"] < parent["deadline_attempts"]
    strict_promotes = development_passed and strict_gain
    tiebreak_promotes = development_passed and (strict_gain or (tied and fewer_missed))
    return {"strict": "P2" if strict_promotes else "P1",
            "tiebreak": "P2" if tiebreak_promotes else "P1",
            "development_passed": development_passed, "validation_gain_tie": tied}


def paired(rows, baseline, alternative):
    """Compare final lengths after one attempted swap per policy per start."""
    wins = losses = net = changed_moves = 0
    changed_tours = []
    for row in rows:
        original = row["policies"][baseline]
        revised = row["policies"][alternative]
        delta = original["after_length"] - revised["after_length"]
        net += delta
        wins += delta > 0
        losses += delta < 0
        changed_moves += revised["move"] != original["move"]
        if delta:
            changed_tours.append(row["tour"])
    return {"starts": len(rows), "net_gain": net, "wins": wins, "ties": len(rows) - wins - losses,
            "losses": losses, "changed_moves": changed_moves, "changed_tours": changed_tours}
