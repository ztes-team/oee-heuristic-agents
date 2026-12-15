# P3 has a supplied prefix and a boundary draw. Derive all four worlds from them.
def control(job, stats, recent, book, count):
    if count:
        return None
    m,p,r = job["model"],job["control"],job["draw"]
    length,time,ok = walk(m,p)
    U = tour(m,job["start"])
    rest = [i for i in range(len(m["D"])) if i not in p]
    memo = {}
    for route in [job["start"],p]:
        for k in range(2,len(route)+1):
            q = route[:k]
            if len(q) == len(p)+1 and set(q[:-1]) == set(p):
                d,t,feasible = walk(m,q)
                memo[q[-1]] = insert(memo.get(q[-1],[]),q,d,t)
    raw = [c for c in rest if not screen(m,stats,p,length,time,rest,c,memo.get(c,[]),"P3")]
    costs = {c: length + m["D"][p[-1]][c] for c in raw}
    opened = prune(scores_for(stats[2],rest,{},raw,[]),costs,U,raw,[])
    cache = {}
    publish(m,stats,rest,cache,opened,[10,22],{"contributions":0},1)
    worlds = []
    for mask in [[[10,1],[22,1]],[[22,1]],[[10,1]],[]]:
        scores = scores_for(stats[2],rest,cache,opened,mask)
        eligible = prune(scores,costs,U,opened,[])
        worlds.append([[costs[c]+scores[c] for c in opened],eligible,select_city(eligible,r)])
    return {"prefix":p,"length":length,"time":time,"U":U,"draw":r,"before":opened,"worlds":worlds}


def valid_control(job, stats, recent, book, count, w):
    return w is not None and w == control(job, stats, recent, book, count) and w["draw"] == (9 << 64) // 10 and w["U"] == 3786
