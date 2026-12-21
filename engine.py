# -*- coding: utf-8 -*-
"""말소리 연구소 - 한국어 음운 변동 분석 엔진
형태소 분석(Kiwi) 결과로 형태소 경계를 정한 뒤,
표준 발음법 규칙을 정해진 순서대로 적용하고 그 과정을 기록한다.
"""
import re

# ───────────────────────── 1. 한글 자모 도구 ─────────────────────────
CHO = list("ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ")
JUNG = list("ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ")
JONG = [""] + list("ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ")
DOUBLE = {"ㄳ": ("ㄱ", "ㅅ"), "ㄵ": ("ㄴ", "ㅈ"), "ㄶ": ("ㄴ", "ㅎ"), "ㄺ": ("ㄹ", "ㄱ"),
          "ㄻ": ("ㄹ", "ㅁ"), "ㄼ": ("ㄹ", "ㅂ"), "ㄽ": ("ㄹ", "ㅅ"), "ㄾ": ("ㄹ", "ㅌ"),
          "ㄿ": ("ㄹ", "ㅍ"), "ㅀ": ("ㄹ", "ㅎ"), "ㅄ": ("ㅂ", "ㅅ")}


def is_hangul(ch):
    return "가" <= ch <= "힣"


def decompose(ch):
    c = ord(ch) - 0xAC00
    return [CHO[c // 588], JUNG[(c % 588) // 28], JONG[c % 28]]


def compose(cho, jung, jong):
    return chr(0xAC00 + CHO.index(cho) * 588 + JUNG.index(jung) * 28 + JONG.index(jong))


def _has_final(x):
    x = str(x).strip("[]'")
    if not x:
        return False
    ch = x[-1]
    if is_hangul(ch):
        return decompose(ch)[2] != ""
    return ch in FEAT or ch in DOUBLE or ch in "ㄲㅆ"  # 자음 글자 이름(기역, 니은…)은 모두 받침으로 끝남


def IGA(x):
    return "이" if _has_final(x) else "가"


def EUL(x):
    return "을" if _has_final(x) else "를"


def RO(x):
    x = str(x).strip("[]'")
    if x and (x[-1] == "ㄹ" or (is_hangul(x[-1]) and decompose(x[-1])[2] in ("", "ㄹ"))):
        return "로"
    return "으로"


# 자음의 조음 위치·조음 방법 (2015 개정 교육과정 문법 기준)
FEAT = {
    "ㄱ": ("연구개음", "파열음", "예사소리"), "ㄲ": ("연구개음", "파열음", "된소리"), "ㅋ": ("연구개음", "파열음", "거센소리"),
    "ㄷ": ("치조음", "파열음", "예사소리"), "ㄸ": ("치조음", "파열음", "된소리"), "ㅌ": ("치조음", "파열음", "거센소리"),
    "ㅂ": ("양순음", "파열음", "예사소리"), "ㅃ": ("양순음", "파열음", "된소리"), "ㅍ": ("양순음", "파열음", "거센소리"),
    "ㅅ": ("치조음", "마찰음", "예사소리"), "ㅆ": ("치조음", "마찰음", "된소리"),
    "ㅈ": ("경구개음", "파찰음", "예사소리"), "ㅉ": ("경구개음", "파찰음", "된소리"), "ㅊ": ("경구개음", "파찰음", "거센소리"),
    "ㅎ": ("후음", "마찰음", ""),
    "ㄴ": ("치조음", "비음", ""), "ㅁ": ("양순음", "비음", ""), "ㅇ": ("연구개음", "비음", ""),
    "ㄹ": ("치조음", "유음", ""),
}


def feat_str(c):
    p, m, s = FEAT[c]
    return f"{c}({p}·{m}{'·' + s if s else ''})"


def describe_change(a, b):
    """자음 a가 b로 바뀔 때 조음 위치·방법 변화를 설명"""
    if a not in FEAT or b not in FEAT:
        return ""
    pa, ma, sa = FEAT[a]
    pb, mb, sb = FEAT[b]
    head = f"{feat_str(a)} → {feat_str(b)}"
    if pa == pb and ma == mb:
        return f"{head}: 조음 위치와 방법은 같고 소리의 세기만 {sa or '보통'}에서 {sb}로 바뀜"
    if pa == pb:
        return f"{head}: 조음 위치({pa})는 그대로, 조음 방법만 {ma}에서 {mb}으로 바뀜"
    if ma == mb:
        return f"{head}: 조음 방법({ma})은 그대로, 조음 위치만 {pa}에서 {pb}으로 바뀜"
    return f"{head}: 조음 위치({pa}→{pb})와 조음 방법({ma}→{mb})이 모두 바뀜"


NASAL_OF = {"ㄱ": "ㅇ", "ㄷ": "ㄴ", "ㅂ": "ㅁ"}
TENSE = {"ㄱ": "ㄲ", "ㄷ": "ㄸ", "ㅂ": "ㅃ", "ㅅ": "ㅆ", "ㅈ": "ㅉ"}
ASPIR = {"ㄱ": "ㅋ", "ㄷ": "ㅌ", "ㅂ": "ㅍ", "ㅈ": "ㅊ"}
REP = {"ㄲ": "ㄱ", "ㅋ": "ㄱ", "ㅅ": "ㄷ", "ㅆ": "ㄷ", "ㅈ": "ㄷ", "ㅊ": "ㄷ", "ㅌ": "ㄷ", "ㅎ": "ㄷ", "ㅍ": "ㅂ"}
Y_VOWELS = set("ㅣㅑㅕㅛㅠ")

TAG_NAME = {
    "NNG": "일반 명사", "NNP": "고유 명사", "NNB": "의존 명사", "NR": "수사", "NP": "대명사",
    "VV": "동사", "VA": "형용사", "VX": "보조 용언", "VCP": "긍정 지정사(이다)", "VCN": "부정 지정사(아니다)",
    "MM": "관형사", "MAG": "일반 부사", "MAJ": "접속 부사", "IC": "감탄사",
    "JKS": "주격 조사", "JKC": "보격 조사", "JKG": "관형격 조사", "JKO": "목적격 조사", "JKB": "부사격 조사",
    "JKV": "호격 조사", "JKQ": "인용격 조사", "JX": "보조사", "JC": "접속 조사",
    "EP": "선어말 어미", "EF": "종결 어미", "EC": "연결 어미", "ETN": "명사형 전성 어미", "ETM": "관형사형 전성 어미",
    "XPN": "체언 접두사", "XSN": "명사 파생 접미사", "XSV": "동사 파생 접미사", "XSA": "형용사 파생 접미사",
    "XSM": "부사 파생 접미사", "XR": "어근",
    "SF": "마침표 등", "SP": "쉼표 등", "SS": "괄호·따옴표", "SE": "줄임표", "SO": "붙임표", "SW": "기타 기호",
    "SL": "외국어", "SH": "한자", "SN": "숫자", "SB": "순서 기호",
}


def tag_kind(tag):
    t = tag.split("-")[0]
    if t.startswith("J") or t.startswith("E") or t in ("XSN", "XSV", "XSA", "XSM", "VCP", "EP"):
        return "형식 형태소"
    if t.startswith("S"):
        return "기호/기타"
    return "실질 형태소"


def is_gram_tag(tag):
    t = tag.split("-")[0]
    return t.startswith("J") or t.startswith("E") or t in ("XSN", "XSV", "XSA", "XSM", "VCP")


# ───────────────────────── 2. 사전(예외·합성어 정보) ─────────────────────────
# 형태소 분석기가 한 단어로 묶는 합성어 중 ㄴ 첨가가 일어나는 2음절 단어 {단어: 경계 위치}
N_INSERT_WORDS = {
    "꽃잎": 0, "깻잎": 0, "솔잎": 0, "댓잎": 0, "물약": 0, "담요": 0, "콩엿": 0, "물엿": 0,
    "밭일": 0, "앞일": 0, "뒷일": 0, "옛일": 0, "막일": 0, "들일": 0, "밤일": 0, "집일": 0,
    "좀약": 0, "밤윷": 0, "낯익": 0, "설익": 0, "맨입": 0, "삯일": 0, "겉잎": 0, "속잎": 0,
    "나뭇잎": 1, "베갯잇": 1, "홑이불": 0, "늦여름": 0, "눈요기": 0, "집안일": 1, "부엌일": 1,
}
# ㄴ 첨가가 일어나지 않는 단어 (표준 발음법 제29항 다만 등)
N_INSERT_EXCEPT = {"송별연", "등용문", "목요일", "금요일", "일요일", "월요일", "음악인", "경영인", "반영구"}
N_INSERT_BAD_RIGHT = {"요일", "인", "일", "이", "연", "원"}
# 1음절 뒷말 중 ㄴ 첨가를 허용하는 것
N_INSERT_ONE_SYL = {"잎", "엿", "약", "역", "염", "유", "윷", "요", "용"}
# 유음화의 예외: [ㄴㄴ]으로 발음 (제20항 다만)
NON_LATERAL_SUFFIX = set("란량력령례로론료류")
LATERAL_EXCEPT = {"대관령", "광한루"}
# 사잇소리 현상으로 된소리가 나는 합성어 (제28항) {단어: 된소리가 나는 경계}
SAI_WORDS = {
    "문고리": 0, "눈동자": 0, "신바람": 0, "산새": 0, "손재주": 0, "길가": 0, "물동이": 0, "발바닥": 0,
    "굴속": 0, "술잔": 0, "바람결": 1, "그믐달": 1, "아침밥": 1, "강가": 0, "초승달": 1, "등불": 0,
    "창살": 0, "강줄기": 0, "물고기": 0, "밤길": 0, "산길": 0, "눈길": 0, "손등": 0, "봄비": 0,
    "안방": 0, "술집": 0, "비빔밥": 1, "용돈": 0, "밤비": 0, "물감": 0, "눈짓": 0, "등굣길": 1,
}


# ───────────────────────── 3. 분석기 ─────────────────────────
class Analyzer:
    def __init__(self, kiwi=None):
        if kiwi is None:
            from kiwipiepy import Kiwi
            kiwi = Kiwi()
        self.kiwi = kiwi
        self._noun_cache = {}

    def is_noun(self, w):
        if w not in self._noun_cache:
            t = self.kiwi.tokenize(w)
            self._noun_cache[w] = len(t) == 1 and t[0].tag in ("NNG", "NNP") and t[0].form == w
        return self._noun_cache[w]

    # ---------- 형태소 경계 만들기 ----------
    def _build(self, text):
        tokens = self.kiwi.tokenize(text)
        syls = []
        for pos, ch in enumerate(text):
            if is_hangul(ch):
                c, j, g = decompose(ch)
                syls.append({"pos": pos, "orig": ch, "cho": c, "jung": j, "jong": g, "orig_jong": g})
        # 어절(띄어쓰기·기호 없이 이어진 한글 덩어리)
        chunks, cur = [], []
        for s in syls:
            if cur and s["pos"] != cur[-1]["pos"] + 1:
                chunks.append(cur)
                cur = []
            cur.append(s)
        if cur:
            chunks.append(cur)

        def covering(pos):
            return [t for t in tokens if t.start <= pos < t.start + max(t.len, 1)]

        for s in syls:
            s["toks"] = covering(s["pos"])
            s["stem"] = any(t.tag.split("-")[0] in ("VV", "VA", "VX") for t in s["toks"])

        for chunk in chunks:
            for i in range(len(chunk) - 1):
                a, b = chunk[i], chunk[i + 1]
                nxt = [t for t in tokens if t.start == b["pos"] and t.len > 0]
                gap = {"type": "in", "source": "kiwi", "n_ok": True, "note": None,
                       "next_tok": nxt[0] if nxt else None}
                if nxt:
                    gap["type"] = "gram" if is_gram_tag(nxt[0].tag) else "lex"
                    if nxt[0].tag.split("-")[0] == "XSN" and nxt[0].form in ("용",):
                        gap["type"] = "lex"  # 영업용[영엄뇽]처럼 ㄴ 첨가
                    if nxt[0].form.startswith("있") and nxt[0].tag.startswith("V"):
                        gap["n_ok"] = False
                    prev = [t for t in tokens if t.start + t.len == b["pos"]]
                    gap["left_len"] = prev[-1].len if prev else 1
                    gap["left_form"] = prev[-1].form if prev else ""
                a["gap"] = gap
            chunk[-1]["gap"] = None
            self._refine_compounds(chunk)
        # 다음 음절 연결 + 띄어쓰기로 이어진 단어 사이 경계
        for ci, chunk in enumerate(chunks):
            for i, a in enumerate(chunk[:-1]):
                a["nb"] = chunk[i + 1]
            last = chunk[-1]
            last["nb"] = None
            if ci + 1 < len(chunks):
                nb = chunks[ci + 1][0]
                between = text[last["pos"] + 1:nb["pos"]]
                if between and between.strip() == "":
                    nt = [t for t in tokens if t.start == nb["pos"] and t.len > 0]
                    last["gap"] = {"type": "space", "source": "kiwi", "n_ok": False, "note": None,
                                   "next_tok": nt[0] if nt else None, "joined": False}
                    last["nb"] = nb
        return tokens, syls, chunks

    def _refine_compounds(self, chunk):
        """형태소 분석기가 한 덩어리로 본 합성어 안의 경계를 찾는다."""
        n = len(chunk)
        i = 0
        while i < n:
            toks = [t for t in chunk[i]["toks"] if t.tag.split("-")[0] in ("NNG", "NNP", "VA", "VV") and t.len >= 2]
            if not toks:
                i += 1
                continue
            t = toks[0]
            start = next(k for k in range(n) if chunk[k]["pos"] == t.start) if any(
                c["pos"] == t.start for c in chunk) else None
            if start is None:
                i += 1
                continue
            word = "".join(c["orig"] for c in chunk[start:start + t.len])
            form = t.form
            base = t.tag.split("-")[0]
            span = chunk[start:start + t.len]

            def mark(k, source, n_ok=True):
                g = span[k]["gap"]
                if g is not None and g["type"] == "in":
                    g.update({"type": "lex", "source": source, "n_ok": n_ok, "left_len": k + 1,
                              "left_form": word[:k + 1]})

            for key, k in N_INSERT_WORDS.items():
                if form.startswith(key) and k < len(span) - 1:
                    mark(k, "dict")
            if base in ("VA", "VV"):
                # 맛없다·값없다: 실질 형태소 '없-' 앞의 경계 / 맛있다·멋있다
                for k in range(len(span) - 1):
                    nx = span[k + 1]["orig"]
                    if span[k]["jong"] and nx in ("없", "있") and k + 1 == len(form) - 1:
                        mark(k, "verb", n_ok=False)
                        if nx == "있" and span[k]["orig"] in ("맛", "멋"):
                            span[k]["gap"]["note"] = "mat"
            elif word not in N_INSERT_EXCEPT and form == word:
                for k in range(len(span) - 1):
                    left, right = word[:k + 1], word[k + 1:]
                    a, b = span[k], span[k + 1]
                    if not a["jong"] or b["cho"] != "ㅇ" or span[k]["gap"]["type"] != "in":
                        continue
                    if not (self.is_noun(left) and self.is_noun(right)):
                        continue
                    if self.kiwi.tokenize(right)[0].tag != "NNG":
                        continue
                    if b["jung"] in Y_VOWELS:
                        if right in N_INSERT_BAD_RIGHT or any(right.startswith(x) for x in ("요일",)):
                            continue
                        if len(right) == 1 and right not in N_INSERT_ONE_SYL:
                            continue
                        if max(len(left), len(right)) < 2:
                            continue
                        mark(k, "guess")
                    elif a["jong"] not in ("ㄱ", "ㄴ", "ㄷ", "ㄹ", "ㅁ", "ㅂ", "ㅇ"):
                        mark(k, "guess")  # 겉옷[거돋]: 고유어 합성어에서만 생기는 받침
            i = start + t.len

    # ---------- 본 분석 ----------
    def analyze(self, text):
        text = text.strip()
        tokens, syls, chunks = self._build(text)
        steps, notes = [], []
        self.text, self.syls_all = text, syls

        def render():
            out = list(self.text)
            for s in syls:
                out[s["pos"]] = compose(s["cho"], s["jung"], s["jong"]) if s["jong"] in JONG else s["orig"]
                g = s.get("gap")
                if g and g["type"] == "space" and g.get("joined"):
                    for p in range(s["pos"] + 1, s["nb"]["pos"]):
                        out[p] = ""
            return "".join(out)

        def word_of(s):
            return compose(s["cho"], s["jung"], s["jong"])

        def add(rule, cat, art, env, change, artic=None):
            before = steps[-1]["after"] if steps else text
            after = render()
            steps.append({"rule": rule, "cat": cat, "art": art, "env": env, "change": change,
                          "artic": artic or [], "before": before, "after": after})

        # ① ㅎ 관련 (제12항): 축약 · 탈락
        for ch in chunks:
            for i, a in enumerate(ch):
                g = a["gap"]
                b = a["nb"] if g else None
                jong = a["jong"]
                if jong in ("ㅎ", "ㄶ", "ㅀ") and b is not None and g["type"] != "space":
                    rest = {"ㅎ": "", "ㄶ": "ㄴ", "ㅀ": "ㄹ"}[jong]
                    w1, w2 = word_of(a), word_of(b)
                    if b["cho"] in ASPIR:
                        old = b["cho"]
                        a["jong"], b["cho"] = rest, ASPIR[old]
                        add("거센소리되기", "축약", "제12항 1",
                            f"'{w1}'의 받침 ㅎ 뒤에 예사소리 {old}{IGA(old)} 이어짐",
                            f"ㅎ + {old} → {b['cho']} (두 자음이 합쳐져 한 소리가 됨)",
                            [describe_change(old, b['cho']) + " — ㅎ의 거센 기운(기식)이 더해짐"])
                    elif b["cho"] == "ㅅ":
                        a["jong"], b["cho"] = rest, "ㅆ"
                        add("ㅎ 탈락 + 된소리되기", "교체", "제12항 2",
                            f"'{w1}'의 받침 ㅎ 뒤에 ㅅ이 이어짐",
                            "ㅎ은 소리 나지 않고 뒤의 ㅅ이 [ㅆ]으로 발음됨", [describe_change("ㅅ", "ㅆ")])
                    elif b["cho"] == "ㄴ":
                        if jong == "ㅎ":
                            a["jong"] = "ㄷ"
                            add("음절의 끝소리 규칙", "교체", "제12항 3",
                                f"'{w1}'의 받침 ㅎ이 자음 ㄴ 앞에 놓임",
                                "받침 ㅎ이 대표음 [ㄷ]으로 바뀜 (이후 비음화로 [ㄴ]이 됨)",
                                [describe_change("ㅎ", "ㄷ")])
                        else:
                            a["jong"] = rest
                            add("ㅎ 탈락", "탈락", "제12항 3 붙임",
                                f"겹받침 {jong} 뒤에 ㄴ이 이어짐", f"{jong}의 ㅎ이 발음되지 않아 [{rest}]만 남음")
                    elif b["cho"] == "ㅇ":
                        a["jong"] = rest
                        add("ㅎ 탈락", "탈락", "제12항 4",
                            f"'{w1}'의 받침 ㅎ 뒤에 모음으로 시작하는 '{w2}'{IGA(w2)} 이어짐",
                            f"받침 ㅎ이 발음되지 않음 ({jong} → {rest or '없음'})")
                elif b is not None and b["cho"] == "ㅎ" and jong:
                    first, second = DOUBLE.get(jong, (None, jong))
                    key = second if jong in ("ㄺ", "ㄼ", "ㄵ") else jong
                    w1 = word_of(a)
                    if key in ("ㅅ", "ㅆ", "ㅊ", "ㅌ") and jong not in DOUBLE:
                        a["jong"] = "ㄷ"
                        add("음절의 끝소리 규칙", "교체", "제8·9항",
                            f"'{w1}'의 받침 {jong}{IGA(jong)} 음절 끝에 놓임",
                            f"받침 {jong} → 대표음 [ㄷ]", [describe_change(jong, "ㄷ")])
                        key, first = "ㄷ", None
                    key = REP.get(key, key) if key in ("ㄲ", "ㅋ", "ㅍ") else key
                    if key in ASPIR:
                        asp = ASPIR[key]
                        a["jong"] = first if jong in ("ㄺ", "ㄼ", "ㄵ") else ""
                        b["cho"] = asp
                        if g["type"] == "space":
                            g["joined"] = True
                        add("거센소리되기", "축약", "제12항 1 붙임",
                            f"받침 {key} 뒤에 ㅎ이 이어짐",
                            f"{key} + ㅎ → {asp} (두 자음이 합쳐져 한 소리가 됨)",
                            [describe_change(key, asp) + " — 뒤의 ㅎ과 합쳐짐"])
                        nxtok = [t for t in b["toks"] if t.tag.startswith("V")]
                        if asp == "ㅌ" and g["type"] not in ("lex", "space") and (
                                b["jung"] == "ㅣ" or (b["jung"] == "ㅕ" and nxtok and nxtok[0].form.endswith("히"))):
                            b["cho"] = "ㅊ"
                            add("구개음화", "교체", "제17항 붙임",
                                "ㄷ 뒤에 접미사 '히'가 결합하여 [티]가 됨",
                                "[ㅌ]이 모음 ㅣ의 영향으로 [ㅊ]으로 바뀜",
                                [describe_change("ㅌ", "ㅊ") + " — ㅣ를 발음하는 혀의 위치(경구개)에 가까워짐"])

        # ② 구개음화 (제17항)
        for ch in chunks:
            for i, a in enumerate(ch):
                g = a["gap"]
                if not g or a["jong"] not in ("ㄷ", "ㅌ", "ㄾ"):
                    continue
                b = a["nb"]
                if b["cho"] != "ㅇ" or g["type"] in ("lex", "space"):
                    continue
                vtok = [t for t in b["toks"] if t.tag.startswith("V") and t.form.endswith("이")]
                if b["jung"] == "ㅣ" or (b["jung"] == "ㅕ" and vtok):
                    old = a["jong"]
                    w1, w2 = word_of(a), word_of(b)
                    src = "ㅌ" if old == "ㄾ" else old
                    new = "ㅈ" if src == "ㄷ" else "ㅊ"
                    a["jong"] = "ㄹ" if old == "ㄾ" else ""
                    b["cho"] = new
                    if g["type"] == "gram":
                        env = f"'{w1}'의 받침 {src} 뒤에 모음 ㅣ로 시작하는 형식 형태소 '{w2}'{IGA(w2)} 이어짐"
                    else:
                        env = (f"'{w1}'의 받침 {src} 뒤에 모음 ㅣ가 이어짐 — 분석기는 한 단어로 보지만, "
                               f"'{w2}'{'은' if _has_final(w2) else '는'} 본래 접미사(형식 형태소)에서 온 말")
                    add("구개음화", "교체", "제17항", env,
                        f"받침 {src}{IGA(src)} 뒤 음절로 넘어가며 [{new}]으로 바뀜",
                        [describe_change(src, new) + " — 모음 ㅣ를 발음하는 혀의 위치(경구개)를 닮음"])

        # ③ ㄴ 첨가 (제29항)
        guessed_n = False
        for ch in chunks:
            for i, a in enumerate(ch):
                g = a["gap"]
                if not g or g["type"] != "lex" or not g["n_ok"] or not a["jong"]:
                    continue
                b = a["nb"]
                if b["cho"] == "ㅇ" and b["jung"] in Y_VOWELS:
                    w1, w2 = word_of(a), word_of(b)
                    b["cho"] = "ㄴ"
                    if g["source"] == "guess":
                        guessed_n = True
                    add("ㄴ 첨가", "첨가", "제29항",
                        f"합성어·파생어에서 앞말이 받침 '{a['jong']}'으로 끝나고 뒷말이 '{w2}'처럼 ㅣ·ㅑ·ㅕ·ㅛ·ㅠ로 시작함",
                        f"뒷말 첫소리에 [ㄴ]이 새로 덧붙음: {w2} → {word_of(b)}")
        if guessed_n:
            notes.append("ㄴ 첨가는 단어마다 일어나기도 하고 일어나지 않기도 해요(예: 송별연[송벼련]). "
                         "사전에 없는 합성어는 규칙으로 추정했으니 표준국어대사전에서 한 번 더 확인하세요.")

        # ④ 연음 (제13~15항)
        for ch in chunks:
            for i, a in enumerate(ch):
                g = a["gap"]
                if not g or not a["jong"] or a["jong"] == "ㅇ":
                    continue
                b = a["nb"]
                if b["cho"] != "ㅇ":
                    continue
                w1, w2 = word_of(a), word_of(b)
                if g["type"] == "space":
                    if b["jung"] in Y_VOWELS:
                        notes.append("띄어 쓴 두 단어를 한 마디로 이어 발음하면 ㄴ이 덧날 수 있어요"
                                     "(제29항 붙임 2: 옷 입다[온닙따], 할 일[할릴]). 이 앱은 단어별 발음을 보여 줘요.")
                    else:
                        notes.append("띄어 쓴 다음 단어가 모음으로 시작하면, 이어 발음할 때 앞 받침을 대표음으로 바꾼 뒤 "
                                     "넘겨요(제15항: 밭 아래[바다래]). 이 앱은 단어별 발음을 보여 줘요.")
                    continue
                if g["type"] == "lex":
                    old = a["jong"]
                    simp = old
                    if old in DOUBLE:
                        simp = DOUBLE[old][0] if old not in ("ㄺ", "ㄻ", "ㄿ") else DOUBLE[old][1]
                    rep = REP.get(simp, simp)
                    if rep != old:
                        a["jong"] = rep
                        add("음절의 끝소리 규칙" if old not in DOUBLE else "자음군 단순화", "교체" if old not in DOUBLE else "탈락",
                            "제15항",
                            f"받침 뒤에 모음으로 시작하는 실질 형태소 '{w2}'{IGA(w2)} 이어짐",
                            f"받침 {old}{EUL(old)} 먼저 대표음 [{rep}]으로 바꿈",
                            [describe_change(old, rep)] if old in FEAT else [])
                    moved = a["jong"]
                    a["jong"], b["cho"] = "", moved
                    add("연음", "(음운 변동 아님)", "제15항",
                        f"대표음으로 바뀐 받침 뒤에 실질 형태소 '{w2}'{IGA(w2)} 이어짐",
                        f"대표음 [{moved}]{IGA(moved)} 뒤 음절 첫소리로 넘어감")
                    if g.get("note") == "mat":
                        notes.append("'맛있다·멋있다'는 원칙 발음 [마딛따·머딛따] 외에 [마싣따·머싣따]도 표준 발음으로 인정돼요(제15항 다만).")
                else:
                    old = a["jong"]
                    if old in DOUBLE:
                        stay, moved = DOUBLE[old]
                    else:
                        stay, moved = "", old
                    a["jong"], b["cho"] = stay, moved
                    kind = "형식 형태소" if g["type"] == "gram" else "같은 형태소 안의 모음"
                    add("연음", "(음운 변동 아님)", "제13·14항",
                        f"받침 뒤에 모음으로 시작하는 {kind} '{w2}'{IGA(w2)} 이어짐",
                        f"받침 {moved}{IGA(moved)} 그대로 뒤 음절 첫소리로 옮겨 감"
                        + (f" (겹받침 {old}의 뒤 자음만 넘어감)" if old in DOUBLE else ""))

        # ⑤ 자음군 단순화 (제10·11항)
        for ch in chunks:
            for i, a in enumerate(ch):
                jong = a["jong"]
                if jong not in DOUBLE:
                    continue
                b = a["nb"] if a["gap"] else None
                w1 = word_of(a)
                first, second = DOUBLE[jong]
                keep = first
                if jong in ("ㄺ",):
                    keep = "ㄹ" if (a["stem"] and b is not None and b["cho"] == "ㄱ") else "ㄱ"
                elif jong in ("ㄻ", "ㄿ"):
                    keep = second
                elif jong == "ㄼ":
                    keep = "ㄹ"
                    if a["orig"] == "밟" or (a["orig"] == "넓" and b is not None and b["orig"] in ("죽", "둥")):
                        keep = "ㅂ"
                a["jong"] = keep
                env = "자음 앞" if b is not None and a["gap"]["type"] != "space" else "단어 끝"
                add("자음군 단순화", "탈락", "제10·11항",
                    f"'{w1}'의 겹받침 {jong}{IGA(jong)} {env}에 놓임",
                    f"두 자음 중 하나가 탈락하여 [{keep}]만 발음됨"
                    + (" (용언 어간의 ㄺ은 ㄱ 앞에서 [ㄹ])" if jong == "ㄺ" and keep == "ㄹ" else "")
                    + (" ('밟-'은 예외적으로 [ㅂ])" if jong == "ㄼ" and keep == "ㅂ" else ""))

        # ⑥ 음절의 끝소리 규칙 (제8·9항)
        for ch in chunks:
            for i, a in enumerate(ch):
                if a["jong"] in REP:
                    old = a["jong"]
                    w1 = word_of(a)
                    a["jong"] = REP[old]
                    add("음절의 끝소리 규칙", "교체", "제8·9항",
                        f"'{w1}'의 받침 {old}{IGA(old)} {'자음 앞' if a['gap'] and a['gap']['type'] != 'space' else '단어 끝'}에 놓임",
                        f"받침 {old} → 대표음 [{REP[old]}] (받침에서는 ㄱ·ㄴ·ㄷ·ㄹ·ㅁ·ㅂ·ㅇ 일곱 소리만 남)",
                        [describe_change(old, REP[old])])

        # ⑦ ㄹ의 비음화 (제19항) / 유음화의 예외 (제20항 다만)
        for ch in chunks:
            for i, a in enumerate(ch):
                g = a["gap"]
                if not g:
                    continue
                b = a["nb"]
                if b["cho"] != "ㄹ":
                    continue
                w1, w2 = word_of(a), word_of(b)
                if a["jong"] in ("ㅁ", "ㅇ", "ㄱ", "ㄷ", "ㅂ"):
                    b["cho"] = "ㄴ"
                    add("비음화(ㄹ의 비음화)", "교체", "제19항",
                        f"받침 {a['jong']} 뒤에 ㄹ이 이어짐",
                        f"뒤 음절 첫소리 ㄹ이 [ㄴ]으로 바뀜: {w2} → {word_of(b)}",
                        [describe_change("ㄹ", "ㄴ") + " — 유음이 비음으로 바뀜"])
                elif a["jong"] == "ㄴ" and g["type"] != "space":
                    chunk_word = "".join(c["orig"] for c in ch)
                    tokw = [t for t in a["toks"] if t.tag.startswith("NN")]
                    whole = tokw[0].form if tokw else chunk_word
                    is_last = tokw and (b["pos"] == tokw[0].start + tokw[0].len - 1)
                    cond = False
                    if any(x in chunk_word for x in LATERAL_EXCEPT):
                        cond = False
                    elif g["type"] == "lex" and g.get("left_len", 1) >= 2 and b["orig"] in NON_LATERAL_SUFFIX:
                        cond = True
                    elif g["type"] == "in" and tokw and len(whole) >= 3 and is_last and b["orig"] in NON_LATERAL_SUFFIX:
                        cond = True
                    if cond:
                        b["cho"] = "ㄴ"
                        add("비음화(ㄹ의 비음화)", "교체", "제20항 다만",
                            f"두 음절 이상의 말 뒤에 '{w2}'(한자어 접미사적 요소)가 붙음",
                            f"유음화가 일어나지 않고 ㄹ이 [ㄴ]으로 바뀜: {w2} → {word_of(b)}",
                            [describe_change("ㄹ", "ㄴ")])

        # ⑧ 비음화 (제18항)
        for ch in chunks:
            for i, a in enumerate(ch):
                g = a["gap"]
                if not g:
                    continue
                b = a["nb"]
                if a["jong"] in NASAL_OF and b["cho"] in ("ㄴ", "ㅁ"):
                    old = a["jong"]
                    w1 = word_of(a)
                    a["jong"] = NASAL_OF[old]
                    add("비음화", "교체", "제18항",
                        f"받침 {old} 뒤에 비음 {b['cho']}{IGA(b['cho'])} 이어짐",
                        f"받침 {old}{IGA(old)} 비음 [{a['jong']}]으로 바뀜: {w1} → {word_of(a)}",
                        [describe_change(old, a["jong"]) + f" — 뒤의 비음 {b['cho']}{EUL(b['cho'])} 닮음(역행 동화)"])

        # ⑨ 유음화 (제20항)
        for ch in chunks:
            for i, a in enumerate(ch):
                g = a["gap"]
                if not g or g["type"] == "space":
                    continue
                b = a["nb"]
                if a["jong"] == "ㄴ" and b["cho"] == "ㄹ":
                    w1 = word_of(a)
                    a["jong"] = "ㄹ"
                    add("유음화", "교체", "제20항",
                        "받침 ㄴ 뒤에 ㄹ이 이어짐",
                        f"받침 ㄴ이 [ㄹ]로 바뀜: {w1} → {word_of(a)}",
                        [describe_change("ㄴ", "ㄹ") + " — 뒤의 ㄹ을 닮음(역행 동화)"])
                elif a["jong"] == "ㄹ" and b["cho"] == "ㄴ":
                    w2 = word_of(b)
                    b["cho"] = "ㄹ"
                    add("유음화", "교체", "제20항",
                        "받침 ㄹ 뒤에 ㄴ이 이어짐",
                        f"뒤 음절 첫소리 ㄴ이 [ㄹ]로 바뀜: {w2} → {word_of(b)}",
                        [describe_change("ㄴ", "ㄹ") + " — 앞의 ㄹ을 닮음(순행 동화)"])

        # ⑩ 된소리되기 (제23~28항)
        for ci, ch in enumerate(chunks):
            for i, a in enumerate(ch):
                g = a["gap"]
                if g:
                    b = a["nb"]
                    if b["cho"] not in TENSE:
                        continue
                    old = b["cho"]
                    w2 = word_of(b)
                    reason = None
                    nt = g.get("next_tok")
                    e_tok = [t for t in a["toks"] if t.tag.startswith("E") and t.form[:1] in ("ᆯ", "을", "ㄹ")]
                    nouns = [t for t in a["toks"] if t.tag in ("NNG", "NNP")]
                    ocho = decompose(b["orig"])[0]
                    if g["type"] == "space":
                        etm = [t for t in a["toks"] if t.tag == "ETM" and t.form in ("ᆯ", "을", "ㄹ")]
                        if etm and a["jong"] == "ㄹ":
                            reason = ("제27항", f"관형사형 어미 '-(으)ㄹ' 뒤에 오는 말의 첫소리 {old}")
                    elif a["jong"] in ("ㄱ", "ㄷ", "ㅂ"):
                        reason = ("제23항", f"받침 [{a['jong']}] 뒤의 예사소리 {old}")
                    elif a["jong"] == "ㄹ" and a["orig_jong"] == "ㄺ" and ocho == old:
                        reason = ("제23항", f"겹받침 ㄺ 뒤의 예사소리 {old}")
                    elif a["orig_jong"] in ("ㄴ", "ㄵ", "ㅁ", "ㄻ") and a["stem"] and nt is not None \
                            and nt.tag.startswith("E") and old in "ㄱㄷㅅㅈ" and ocho == old:
                        reason = ("제24항", f"용언 어간 받침 {a['orig_jong']} 뒤에 어미의 첫소리 {old}")
                    elif a["orig_jong"] in ("ㄼ", "ㄾ") and nt is not None and nt.tag.startswith("E") and old in "ㄱㄷㅅㅈ" and ocho == old:
                        reason = ("제25항", f"어간 받침 {a['orig_jong']} 뒤에 어미의 첫소리 {old}")
                    elif a["jong"] == "ㄹ" and e_tok and (
                            g["type"] == "in" or (e_tok and e_tok[-1].tag == "ETM")):
                        reason = ("제27항", f"'-(으)ㄹ'로 시작하는 어미 뒤의 {old}")
                    elif a["jong"] == "ㄹ" and old in "ㄷㅅㅈ" and g["type"] == "in" and nouns \
                            and len(nouns[0].form) >= 2 and a["orig"] != b["orig"]:
                        reason = ("제26항", f"한자어에서 받침 ㄹ 뒤의 {old}")
                        notes.append("한자어의 'ㄹ' 받침 뒤 ㄷ·ㅅ·ㅈ은 된소리로 나요(갈등[갈뜽]). "
                                     "고유어라면 해당하지 않을 수 있어요.")
                    else:
                        word = "".join(c["orig"] for c in ch)
                        for t in nouns:
                            if t.form in SAI_WORDS:
                                k = SAI_WORDS[t.form]
                                st = next((x for x in range(len(ch)) if ch[x]["pos"] == t.start), None)
                                if st is not None and st + k == i:
                                    reason = ("제28항", "합성어에서 사잇소리 현상")
                    if reason:
                        b["cho"] = TENSE[old]
                        add("된소리되기", "교체", reason[0], reason[1],
                            f"{old} → [{b['cho']}]: {w2} → {word_of(b)}", [describe_change(old, b["cho"])])

        # 사잇소리 가능성 안내
        for ch in chunks:
            for i, a in enumerate(ch):
                g = a["gap"]
                if g and g["type"] == "lex" and a["jong"] in ("ㄴ", "ㄹ", "ㅁ", "ㅇ") and a["nb"]["cho"] in TENSE:
                    notes.append(f"'{a['orig']}{a['nb']['orig']}' 사이는 합성어 경계라서 사잇소리 현상으로 "
                                 f"된소리가 날 수도 있어요. 단어마다 달라 사전 확인이 필요해요.")

        # ⑪ 이중 모음의 발음 (제5항)
        for s in syls:
            if s["cho"] in ("ㅈ", "ㅉ", "ㅊ") and s["jung"] == "ㅕ":
                w = compose(s["cho"], s["jung"], s["jong"])
                s["jung"] = "ㅓ"
                add("이중 모음의 단모음화", "교체", "제5항 다만 1",
                    f"'{w}'처럼 ㅈ·ㅉ·ㅊ 뒤에 이중 모음 ㅕ가 옴", f"[ㅕ] → [ㅓ]: {w} → {compose(s['cho'], 'ㅓ', s['jong'])}")
            elif s["cho"] != "ㅇ" and s["jung"] == "ㅢ":
                w = compose(s["cho"], s["jung"], s["jong"])
                s["jung"] = "ㅣ"
                add("이중 모음의 단모음화", "교체", "제5항 다만 3",
                    f"'{w}'처럼 자음을 첫소리로 가진 음절의 ㅢ", f"[ㅢ] → [ㅣ]: {w} → {compose(s['cho'], 'ㅣ', s['jong'])}")
        for s in syls:
            if s["orig"] == "의" and s["cho"] == "ㅇ":
                tk = [t for t in s["toks"] if t.tag == "JKG"]
                if tk:
                    notes.append("조사 '의'는 [의]가 원칙이지만 [에]로 발음하는 것도 허용돼요(제5항 다만 4).")
                elif syls and s is not syls[0] and s["pos"] - 1 >= 0 and is_hangul(text[s["pos"] - 1]):
                    notes.append("단어 첫음절이 아닌 '의'는 [이]로 발음하는 것도 허용돼요(제5항 다만 4).")
            if s["jung"] == "ㅖ" and s["cho"] not in ("ㅇ", "ㄹ"):
                notes.append(f"'{s['orig']}'의 ㅖ는 [ㅔ]로 발음하는 것도 허용돼요(제5항 다만 2).")

        final = render()
        morphs = [{"form": t.form, "tag": t.tag, "name": TAG_NAME.get(t.tag.split("-")[0], t.tag),
                   "kind": tag_kind(t.tag)} for t in tokens if t.len > 0 or t.tag == "VCP"]
        # 형태소 경계 요약 (분석기가 놓친 합성어 경계도 표시)
        bounds = []
        for ch in chunks:
            for i, a in enumerate(ch[:-1]):
                g = a["gap"]
                if g["type"] != "in":
                    bounds.append({"between": a["orig"] + "|" + ch[i + 1]["orig"],
                                   "type": "실질 형태소 경계(합성어·파생어)" if g["type"] == "lex" else "형식 형태소 앞 경계",
                                   "source": {"kiwi": "형태소 분석기", "dict": "합성어 사전",
                                              "guess": "합성어 추정", "verb": "합성 용언"}[g["source"]]})
        seen, uniq = set(), []
        for n_ in notes:
            if n_ not in seen:
                seen.add(n_)
                uniq.append(n_)
        changed = [s["orig"] != compose(s["cho"], s["jung"], s["jong"]) for s in syls]
        return {"input": text, "final": final, "steps": steps, "notes": uniq, "morphs": morphs,
                "bounds": bounds, "spelling": [s["orig"] for s in syls],
                "pron": [compose(s["cho"], s["jung"], s["jong"]) for s in syls], "changed": changed}
