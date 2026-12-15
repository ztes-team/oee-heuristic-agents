# Only a matching visited set can supply a past G6 label or a city contribution.
# A (mask, serial) index over earlier updates is shared by all three constructors.
def history(book, mask, n):
    cache, memo, serial = {}, {}, 0
    for i in range(1, n):
        item = book.get((mask,i))
        if item is None:
            break
        at, reports, memory = item
        for j, entries in reports:
            for c, value in entries:
                cache[c,j] = (value,at)
        if memory:
            memo[memory[0]] = memory[1]
        serial = i
    return cache, memo, serial


def required(rest, cache, c, j):
    return j != c and (j == 0 or j in rest) and (c,j) not in cache


def rank(m, stats, mode, n, ptr, rest, opened, cache, scores, ops):
    chosen = []
    which = "RR" if mode == "RR" else "PRrr"
    size = len(m["D"])
    if mode == "PR" and n % 5:
        which = "PR"
        ops["ranking"] += len(opened)
        for score, c in sorted([(-scores[c], c) for c in opened]):
            need = [j for j in rest + [0] if j not in chosen and required(rest,cache,c,j)]
            ops["ranking"] += len(need)
            order = []
            for j in need:
                rises = not any(i != j and m["D"][i][j] == stats[2][j] for i in rest)
                order.append((not rises, (j - ptr["PR"]) % size, j))
            for a,b,j in sorted(order):
                chosen.append(j)
                if len(chosen) == 2:
                    ptr["PR"] = (j + 1) % size
                    return chosen
    circular = []
    for i in range(size):
        j = (ptr[which] + i) % size
        ops["ranking"] += 1
        if any(required(rest,cache,c,j) for c in opened):
            circular.append(j)
            if len(chosen) + len(circular) == 2:
                ptr[which] = (j + 1) % size
                break
    return chosen + [j for j in circular if j not in chosen]


def publish(m, stats, rest, cache, opened, cities, ops, n):
    reports = []
    for j in cities:
        entries = []
        for c in opened:
            if required(rest,cache,c,j):
                ops["contributions"] += 1
                possible = [m["D"][i][j] for i in rest if i != j and (j == 0 or not stats[1][j][i])
                            and m["A"][i] + m["D"][i][j] <= m["B"][j]]
                if possible:
                    value = min(possible)
                    cache[c,j] = (value,n)
                    entries.append([c,value])
        reports.append([j,entries])
    return reports


def scores_for(low, rest, cache, cands, hidden):
    out = {}
    for c in cands:
        v = 0
        for j in rest + [0]:
            if j != c:
                term = cache.get((c,j))
                v += low[j] if not term or [j,term[1]] in hidden else term[0]
        out[c] = v
    return out


def prune(terms, costs, U, cities, cuts):
    opened = []
    for c in cities:
        if terms[c] + costs[c] >= U:
            cuts.append([c, "G7", terms[c]])
        else:
            opened.append(c)
    return opened


def select_city(opened, r):
    return opened[(r * len(opened)) >> 64] if opened else None


def interventions(low, rest, cache, before, costs, previous, r, U):
    seen = set()
    for c in before:
        for j in rest + [0]:
            item = cache.get((c,j))
            if item and item[0] > low[j] and item[1] > previous:
                seen.add((j,item[1]))
    fresh = [[j,at] for j,at in sorted(seen)]
    joint, worlds = False, []
    if len(set(j for j,at in fresh)) >= 2:
        full = prune(scores_for(low,rest,cache,before,[]), costs,U,before,[])
        actual = select_city(full,r)
        worlds.append([[],full,actual])
        for i in range(len(fresh)):
            a = fresh[i]
            for b in fresh[i+1:]:
                if a[0] != b[0]:
                    ch = []
                    for mask in [[a,b],[b],[a]]:
                        possible = prune(scores_for(low,rest,cache,before,mask),costs,U,before,[])
                        ch.append(select_city(possible,r))
                        worlds.append([mask,possible,ch[-1]])
                    if ch[0] is not None and ch[0] == ch[1] == ch[2] and actual is not None and ch[0] not in full:
                        joint = True
    return fresh, worlds, joint


def cooperative(job, stats, recent, book, count):
    if count >= job["budget"]:
        return None
    m, seed, mode = job["model"], job["seed"], job["arm"]
    size, n, k, dec = len(m["D"]), count+1, count%3, count//3+1
    base = recent[-1]["incumbent"] if recent else [tour(m,job["start"]),job["start"]]
    inc = [base[0], [x for x in base[1]]]
    ptr = {name: recent[-1]["ptr"][name] if recent else 0 for name in ["RR","PR","PRrr"]}
    prior = recent[0] if count >= 3 else None
    attempt = prior["attempt"] if prior else 0
    previous = prior["n"] if prior else 0
    if prior and prior["next"]:
        route, d, t = prior["next"]
        p = [i for i in route]
    else:
        length = 1
        if draw(seed,"restart",k,attempt,0) < 2**63:
            length = size//4 + (draw(seed,"restart",k,attempt,1) * (3*size//4 - size//4 + 1) >> 64)
        attempt += 1
        p = inc[1][:length]
        d,t,ok = walk(m,p)
    mask = sum(1 << i for i in p)
    cache,memo,serial = history(book,mask,n)
    rest = [i for i in range(size) if i not in p]
    costs = {c: d + m["D"][p[-1]][c] for c in rest}
    ops = {"judgments": len(rest), "contributions": 0, "ranking": 0}
    before,cuts = [],[]
    for c in rest:
        why = screen(m,stats,p,d,t,rest,c,memo.get(c,[]),mode)
        if why:
            cuts.append(why)
        else:
            before.append(c)
    terms = scores_for(stats[2],rest,cache,before,[])
    first = prune(terms,costs,inc[0],before,cuts)
    reports,opened = [],[]
    if first:
        scores = {c: costs[c] + terms[c] for c in first}
        cities = rank(m,stats,mode,n,ptr,rest,first,cache,scores,ops)
        reports = publish(m,stats,rest,cache,first,cities,ops,n)
        opened = prune(scores_for(stats[2],rest,cache,first,[]),costs,inc[0],first,cuts)
    r = draw(seed,"construct",k,dec,0)
    choice = select_city(opened,r)
    fresh,worlds,joint = interventions(stats[2],rest,cache,before,costs,previous,r,inc[0])
    memory,following = [],None
    if choice is not None:
        path = p + [choice]
        arrival = max(t + m["D"][p[-1]][choice], m["A"][choice])
        old = [[x,y,[i for i in route]] for x,y,route in memo.get(choice,[])]
        updated = insert(old,path,costs[choice],arrival)
        if updated != old:
            memory = [choice,updated]
        if len(path) == size:
            score = tour(m,path)
            if score is not None and score < inc[0]:
                inc = [score,path]
        else:
            following = [path,costs[choice],arrival]
    return {"n": n, "k": k, "attempt": attempt, "decision": dec, "previous": previous,
            "prefix": p, "length": d, "time": t, "mask": mask, "before": before, "cuts": cuts,
            "first": first, "reports": reports, "open": opened, "draw": r, "choice": choice,
            "fresh": fresh, "worlds": worlds, "joint": joint, "ops": ops, "memory": memory,
            "serial": serial+1 if memory or any(entries for j,entries in reports) else 0,
            "next": following, "ptr": ptr, "incumbent": inc}


def valid_coop(job, stats, recent, book, count, w):
    if not w or w != cooperative(job,stats,recent,book,count) or not accepted(job["model"],w):
        return False
    if w["choice"] != select_city(w["open"],w["draw"]):
        return False
    if w["worlds"] and w["worlds"][0][1:] != [w["open"],w["choice"]]:
        return False
    return True
