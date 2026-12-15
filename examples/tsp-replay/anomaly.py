# Pure transition for the small runs. Even 20,000 operations cannot reach G15's
# 50,000 chosen-city threshold. No restart is imputed to the native process.
def previous_labels(book, mask, n):
    labels, serial = {}, 0
    for i in range(1, n):
        entry = book.get((mask,i))
        if entry is None:
            break
        labels[entry[0]] = entry[1]
        serial = i
    return labels,serial


def weighted(past, attempt, good, arm, last, opened):
    uses, fails = {}, {}
    for t in range(1,attempt):
        route, outcome = past[t]
        for i in range(1,len(route)):
            if route[i-1] == last:
                c = route[i]
                uses[c] = uses.get(c,0) + 1
                if i == len(route)-1 and outcome == "failed":
                    fails[c] = fails.get(c,0) + 1
    threshold = arm in ["Z4a","Z4"]
    fractions,den = [],1
    for c in opened:
        support = sum(1 for cost,path in good if path[(path.index(last)+1)%len(path)] == c)
        u, f = uses.get(c,0), fails.get(c,0)
        weight = Fraction(1)
        if good and (not threshold or support >= 2):
            weight *= Fraction(len(good)+4*support, len(good))
        if u and (not threshold or (u >= 20 and 2*f >= u)):
            weight *= Fraction(u, u+4*f)
        fractions.append(weight)
        den = den * weight.denominator // gcd(den, weight.denominator)
    return [v.numerator * (den // v.denominator) for v in fractions]


def anomaly(job, stats, recent, book, count, past):
    prior = recent[-1] if recent else None
    total = prior["total"] if prior else 0
    if total >= job["budget"] and prior["end"]:
        return None
    m, seed, arm, n = job["model"], job["seed"], job["arm"], count + 1
    remaining, size = job["budget"]-total, len(m["D"])
    empirical = arm in ["Z3","Z4a","Z4b","Z4"]
    bounds = empirical or arm == "Z2"
    attempt = prior["attempt"] if prior else 0
    if prior and not prior["end"]:
        p = [x for x in prior["prefix"]] + [prior["choice"]]
    else:
        p, attempt = [0], attempt+1
    d,t,ok = walk(m,p)
    mask = sum(1 << c for c in p)
    rest = [j for j in range(size) if j not in p]
    good, inc = (prior["good"], prior["incumbent"]) if prior else ([],None)
    good = [[score,[i for i in walk0]] for score,walk0 in good]
    inc = [inc[0],[i for i in inc[1]]] if inc else None
    labels, serial = previous_labels(book,mask,n) if bounds else ({},0)
    cuts, opened, weights, draws = [],[],[],[]
    choice, r, ops = None, None, 0
    if arm == "Z0":
        for i in range(remaining):
            value = draw(seed,"construct",0,n,i)
            c = rest[(value*len(rest)) >> 64]
            ops += 1
            draws.append([value,c])
            if not any(stats[1][j][c] for j in rest):
                choice,opened = c,[c]
                break
    else:
        long = sorted(m["D"][p[-1]][i] for i in range(size) if i != p[-1])[(size-1)*4//5]
        for c in rest:
            if ops == remaining:
                break
            ops += 1
            why = screen(m,stats,p,d,t,rest,c,labels.get(c,[]),arm)
            if not why and bounds and inc:
                value = stats[2][0]+sum(stats[2][i] for i in rest if i != c)
                if d + m["D"][p[-1]][c] + value >= inc[0]:
                    why = [c,"G7",value]
            if not why and arm == "Z5" and m["D"][p[-1]][c] > long:
                why = [c,"A5",[]]
            if why:
                cuts.append(why)
            else:
                opened.append(c)
        if ops == len(rest):
            r = draw(seed,"construct",0,n,0)
            weights = weighted(past,attempt,good,arm,p[-1],opened) if empirical else [1]*len(opened)
            acc = 0
            for i in range(len(opened)):
                acc += weights[i]
                if r * sum(weights) < (acc << 64):
                    choice = opened[i]
                    break
    end, memory = "failed", []
    if choice is not None:
        path = p+[choice]
        length,time,feasible = walk(m,path)
        if feasible:
            if bounds:
                old = [[x,y,[i for i in z]] for x,y,z in labels.get(choice,[])]
                new = insert(old,path,length,time)
                if new != old:
                    memory = [choice,new]
            if len(path) < size:
                end = ""
            else:
                value = tour(m,path)
                if value is not None:
                    end = "tour"
                    if not inc or value < inc[0]:
                        inc = [value,path]
                    if empirical and not any(route == path for cost,route in good):
                        pool = good+[[value,path]]
                        order = sorted((pool[i][0],i) for i in range(len(pool)))
                        good = [pool[i] for cost,i in order[:10]]
    return {"n":n, "attempt":attempt, "prefix":p, "length":d, "time":t, "mask":mask,
            "open":opened, "weights":weights, "draws":draws, "cuts":cuts, "choice":choice, "draw":r,
            "ops":ops, "total":total+ops, "end":end, "memory":memory, "serial":serial+1 if memory else 0,
            "good":good, "incumbent":inc}


def valid_anomaly(job, stats, recent, book, count, past, w):
    if not w or w != anomaly(job,stats,recent,book,count,past) or not accepted(job["model"],w):
        return False
    if job["arm"] == "Z0":
        return w["ops"] == len(w["draws"])
    return w["ops"] == len(w["open"]) + len(w["cuts"]) and w["total"] <= job["budget"]
