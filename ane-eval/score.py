"""Error rates as Voxt scores them (Voxt/internal/eval/score.go): full-width folded, lower case,
Chinese numerals as digits, Chinese characters one by one and Latin words as tokens, fillers dropped
on both sides. cpCER: each speaker's text against the reference speaker it is mapped to, the mapping
that gives the fewest edits."""
import unicodedata

FILLERS = {'嗯', '呃', '额', '啊', '唔', 'um', 'uh', 'er', 'erm', 'ah', 'hmm'}
CN_DIGIT = {'零': 0, '〇': 0, '一': 1, '二': 2, '两': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9}
CN_UNIT = {'十': 10, '百': 100, '千': 1000, '万': 10000}
EN_NUM = {w: i for i, w in enumerate('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen '
                                     'fifteen sixteen seventeen eighteen nineteen'.split())}
EN_NUM.update({'twenty': 20, 'thirty': 30, 'forty': 40, 'fifty': 50, 'sixty': 60, 'seventy': 70, 'eighty': 80,
               'ninety': 90, 'hundred': 100})


def chinese_number(rs):
    if not any(r in CN_UNIT for r in rs):
        n = 0
        for r in rs:
            n = n * 10 + CN_DIGIT.get(r, 0)
        return n
    total = section = digit = 0
    for r in rs:
        u = CN_UNIT.get(r, 0)
        if u == 10000:
            total += (section + digit) * u
            section = digit = 0
        elif u:
            section += (digit or 1) * u
            digit = 0
        else:
            digit = CN_DIGIT.get(r, 0)
    return total + section + digit


def normalize(text):
    out, rs, i = [], list(text), 0
    while i < len(rs):
        r = rs[i]
        if 0xFF01 <= ord(r) <= 0xFF5E:
            r = chr(ord(r) - 0xFEE0)
        elif r == '　':
            r = ' '
        if r in CN_DIGIT or r in CN_UNIT:
            j = i
            while j < len(rs) and (rs[j] in CN_DIGIT or rs[j] in CN_UNIT):
                j += 1
            out.append(str(chinese_number(rs[i:j])))
            i = j
            continue
        out.append(r.lower())
        i += 1
    return ''.join(out)


def is_cjk(r):
    n = unicodedata.name(r, '')
    return n.startswith(('CJK UNIFIED', 'CJK COMPATIBILITY IDEOGRAPH', 'HIRAGANA', 'KATAKANA', 'HANGUL'))


def tokens(text):
    out, word = [], []

    def flush():
        if word:
            out.append(''.join(word))
            word.clear()
    for r in normalize(text):
        if is_cjk(r):
            flush()
            out.append(r)
        elif r.isalnum() or (r == "'" and word):
            word.append(r)
        else:
            flush()
    flush()
    kept, i = [], 0
    while i < len(out):
        t = out[i].strip("'")
        if t in EN_NUM:
            n = EN_NUM[t]
            if n >= 20 and n % 10 == 0 and i + 1 < len(out) and EN_NUM.get(out[i + 1], 99) < 10:
                n, i = n + EN_NUM[out[i + 1]], i + 1
            t = str(n)
        if t and t != 'percent' and t not in FILLERS:
            kept.append(t)
        i += 1
    return kept


def edits(r, h):
    prev = list(range(len(h) + 1))
    for i in range(1, len(r) + 1):
        cur = [i] + [0] * len(h)
        for j in range(1, len(h) + 1):
            cur[j] = min(prev[j - 1] + (r[i - 1] != h[j - 1]), prev[j] + 1, cur[j - 1] + 1)
        prev = cur
    return prev[-1]


def compare(ref, hyp):
    """(edits, reference tokens)."""
    r, h = tokens(ref), tokens(hyp)
    return edits(r, h), len(r)


def cp(ref, hyp):
    """cpCER over {speaker: text} dicts: (edits, reference tokens, {hyp speaker: ref speaker})."""
    rk, hk = list(ref), list(hyp)
    n = max(len(rk), len(hk))
    R = [tokens(ref[k]) for k in rk] + [[]] * (n - len(rk))
    H = [tokens(hyp[k]) for k in hk] + [[]] * (n - len(hk))
    cost = [[edits(R[i], H[j]) for j in range(n)] for i in range(n)]
    best = assign(cost)
    mapping = {hk[best[i]]: rk[i] for i in range(len(rk)) if best[i] < len(hk)}
    return sum(cost[i][best[i]] for i in range(n)), sum(map(len, R)), mapping


def assign(cost):
    """The permutation p with the lowest sum of cost[i][p[i]] (DP over subsets of columns)."""
    n = len(cost)
    best = {0: (0, ())}
    for i in range(n):
        nxt = {}
        for used, (c, p) in best.items():
            for j in range(n):
                if not used >> j & 1:
                    k, v = used | 1 << j, c + cost[i][j]
                    if k not in nxt or v < nxt[k][0]:
                        nxt[k] = (v, p + (j,))
        best = nxt
    return best[(1 << n) - 1][1]


if __name__ == '__main__':
    assert tokens('三百五十 Twenty five 嗯 Hello，world！') == ['350', '25', 'hello', 'world'], tokens('三百五十 Twenty five 嗯 Hello，world！')
    assert compare('二〇二六年', '2026年') == (0, 2)
    e, n, m = cp({'A': '你好', 'B': '再见'}, {'x': '再见', 'y': '你好'})
    assert (e, n, m) == (0, 4, {'y': 'A', 'x': 'B'}), (e, n, m)
    print('ok')
