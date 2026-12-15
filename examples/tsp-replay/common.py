# Pure ZTES library. No native imports, saved decisions or ambient random state.
def decimals(x):
    n = 1
    for i in range(1, 10):
        if x >= 10 ** i:
            n = i + 1
    return [48 + x // (10 ** i) % 10 for i in range(n - 1, -1, -1)]


def rotate(x, n):
    return ((x >> n) | (x << (32 - n))) & 4294967295


def draw(seed, stream, agent, decision, index):
    # C2. One SHA-256 block suffices for these compact JSON keys.
    names = {"construct": [99,111,110,115,116,114,117,99,116], "restart": [114,101,115,116,97,114,116],
             "sample": [115,97,109,112,108,101], "agent": [97,103,101,110,116]}
    data = [91] + decimals(seed) + [44,34] + names[stream] + [34,44] + decimals(agent)
    data += [44] + decimals(decision) + [44] + decimals(index) + [93]
    size = len(data)
    data += [128] + [0] * (61 - size) + [size >> 5, (size * 8) % 256]
    k = [0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
         0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
         0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
         0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
         0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
         0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
         0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
         0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2]
    words = [(data[i]<<24) + (data[i+1]<<16) + (data[i+2]<<8) + data[i+3] for i in range(0,64,4)]
    mask = 4294967295
    for i in range(16,64):
        x, y = words[i-15], words[i-2]
        u = rotate(x,7) ^ rotate(x,18) ^ (x>>3)
        v = rotate(y,17) ^ rotate(y,19) ^ (y>>10)
        words.append((words[i-16] + u + words[i-7] + v) & mask)
    a,b,c,d,e,f,g,h = 0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19
    for i in range(64):
        s = rotate(e,6) ^ rotate(e,11) ^ rotate(e,25)
        x = h + s + ((e & f) ^ ((~e) & g)) + k[i] + words[i]
        t = rotate(a,2) ^ rotate(a,13) ^ rotate(a,22)
        y = t + ((a & b) ^ (a & c) ^ (b & c))
        a,b,c,d,e,f,g,h = (x+y)&mask,a,b,c,(d+x)&mask,e,f,g
    return (((a + 0x6a09e667) & mask) << 32) + ((b + 0xbb67ae85) & mask)


def precompute(m):
    d, n = m["D"], len(m["D"])
    sp = [[v for v in row] for row in d]
    precedes = [[False] * n for i in range(n)]
    for a,b in m["pairs"]:
        precedes[a][b] = True
    for k in range(n):
        for i in range(n):
            for j in range(n):
                sp[i][j] = min(sp[i][j], sp[i][k] + sp[k][j])
                if precedes[i][k] and precedes[k][j]:
                    precedes[i][j] = True
    low = [min(d[i][j] for i in range(n) if i != j) for j in range(n)]
    return [sp, precedes, low]


def walk(m, p):
    length, time, ok = 0, 0, True
    for i in range(1, len(p)):
        edge = m["D"][p[i-1]][p[i]]
        length += edge
        time = max(time + edge, m["A"][p[i]])
        if time > m["B"][p[i]]:
            ok = False
    return [length, time, ok]


def tour(m, p):
    if not p or p[0] != 0 or sorted(p) != [j for j in range(len(m["D"]))]:
        return None
    positions = {p[i]: i for i in range(len(p))}
    if any(positions[a] > positions[b] for a,b in m["pairs"]):
        return None
    length, time, ok = walk(m, p + [0])
    return length if ok else None


def screen(m, stats, p, length, time, rest, c, memory, mode):
    # Ordered first-applicable rule and its premise.
    sp, must, low = stats
    edge = m["D"][p[-1]][c]
    if mode != "Z1-W" and m["A"][p[-1]] + edge > m["B"][c]:
        return [c, "G3", []]
    for i in rest:
        if must[i][c]:
            return [c, "G4", [i, c]]
    if mode == "Z1-W":
        return None
    t = max(time + edge, m["A"][c])
    if t > m["B"][c]:
        return [c, "G5", []]
    for j in rest:
        if j != c and max(t + sp[c][j], m["A"][j]) > m["B"][j]:
            return [c, "G5d", [j, sp[c][j]]]
    for cost, arrival, by in memory:
        if cost <= length+edge and arrival <= t and (cost < length+edge or arrival < t):
            return [c, "G6", [i for i in by]]
    return None


def insert(old, p, d, t):
    labels = [[x,y,[i for i in path]] for x,y,path in old if x < d or y < t]
    if not any(x <= d and y <= t for x,y,path in labels):
        labels.append([d,t,p])
    return labels


def accepted(m, row):
    # Validate the incumbent, the extension, and the supporting G6 path separately.
    p = row["prefix"]
    d,t,ok = walk(m,p)
    if not ok or d != row["length"] or t != row["time"] or len(set(p)) != len(p):
        return False
    inc = row["incumbent"]
    if inc and (inc[0] is None or tour(m, inc[1]) != inc[0]):
        return False
    for c,u,e in row["cuts"]:
        if u == "G6":
            path = p + [c]
            a,b,feasible = walk(m,e)
            x,y,valid = walk(m,path)
            if sorted(path) != sorted(e) or c != e[-1] or not feasible or not valid:
                return False
            if a > x or b > y or (a == x and b == y):
                return False
    return row["choice"] is None or (row["choice"] not in p and row["choice"] in row["open"])
