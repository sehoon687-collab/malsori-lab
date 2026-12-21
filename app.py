# -*- coding: utf-8 -*-
"""말소리 연구소 - 채팅형 한국어 발음 분석 웹 앱 (Streamlit)"""
import html
import io
import json
import os
import sys

import streamlit as st
import streamlit.components.v1 as components

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import Analyzer  # noqa: E402

st.set_page_config(page_title="말소리 연구소", page_icon="🔬", layout="centered")

st.markdown("""
<style>
.block-container {padding-top: 2rem; max-width: 820px;}
.hero {background: linear-gradient(135deg,#1f3b73,#3a6fd8); color:#fff; border-radius:18px; padding:20px 24px; margin-bottom:12px;}
.hero h1 {color:#fff; font-size:1.8rem; margin:0;}
.hero p {margin:6px 0 0; opacity:.9;}
.pron-card {border:1px solid #d9e2f2; border-radius:16px; padding:16px 18px; background:#f7faff; margin:6px 0 10px;}
.pron-row {display:flex; gap:28px; align-items:flex-end; flex-wrap:wrap;}
.pron-label {font-size:.8rem; color:#5b6b85; margin-bottom:2px;}
.pron-text {font-size:2rem; font-weight:700; letter-spacing:2px; color:#1d2a44;}
.pron-text .chg {color:#d6336c; background:#ffe3ec; border-radius:6px; padding:0 2px;}
.arrow {font-size:1.6rem; color:#8a99b3; padding-bottom:6px;}
.step {border-left:5px solid #3a6fd8; background:#fff; border-radius:10px; padding:10px 14px; margin:8px 0;
       box-shadow:0 1px 3px rgba(0,0,0,.06);}
.step.t-교체 {border-color:#3a6fd8;} .step.t-탈락 {border-color:#e8590c;} .step.t-첨가 {border-color:#2f9e44;}
.step.t-축약 {border-color:#9c36b5;} .step.t-other {border-color:#adb5bd;}
.step-head {font-weight:700; color:#1d2a44;}
.badge {display:inline-block; font-size:.72rem; padding:1px 8px; border-radius:20px; margin-left:6px; color:#fff; vertical-align:middle;}
.b-교체 {background:#3a6fd8;} .b-탈락 {background:#e8590c;} .b-첨가 {background:#2f9e44;} .b-축약 {background:#9c36b5;} .b-other {background:#868e96;}
.art {font-size:.75rem; color:#5b6b85; margin-left:6px;}
.flow {font-family: inherit; font-size:1.05rem; margin:4px 0;}
.flow b {color:#d6336c;}
.small {font-size:.88rem; color:#34405a; margin:2px 0;}
.artic {font-size:.85rem; color:#495a7a; background:#f1f4fa; border-radius:6px; padding:4px 8px; margin-top:4px;}
table.mtab {border-collapse:collapse; width:100%; font-size:.9rem;}
table.mtab th, table.mtab td {border:1px solid #e3e8f2; padding:5px 8px; text-align:left;}
table.mtab th {background:#eef3fc;}
.chip {display:inline-block; background:#eef3fc; border-radius:14px; padding:2px 10px; margin:2px; font-size:.85rem;}
</style>
""", unsafe_allow_html=True)


@st.cache_resource(show_spinner="형태소 분석기를 불러오는 중...")
def get_analyzer():
    return Analyzer()


@st.cache_data(show_spinner=False)
def make_tts(text):
    """Google TTS로 mp3를 만든다. 인터넷이 막혀 있으면 None."""
    try:
        from gtts import gTTS
        fp = io.BytesIO()
        gTTS(text=text, lang="ko", slow=True).write_to_fp(fp)
        return fp.getvalue()
    except Exception:
        return None


def browser_tts(text, key):
    """브라우저 자체 음성 합성(Web Speech API) 버튼"""
    t = json.dumps(text)
    components.html(f"""
    <button id="b" style="background:#1f3b73;color:#fff;border:0;border-radius:10px;padding:8px 14px;
      font-size:15px;cursor:pointer">🔊 브라우저 음성으로 듣기</button>
    <span id="m" style="font-size:13px;color:#666;margin-left:8px"></span>
    <script>
    document.getElementById('b').onclick = function() {{
      if (!('speechSynthesis' in window)) {{ document.getElementById('m').innerText='이 브라우저는 음성 합성을 지원하지 않아요'; return; }}
      speechSynthesis.cancel();
      var u = new SpeechSynthesisUtterance({t}); u.lang='ko-KR'; u.rate=0.8;
      var v = speechSynthesis.getVoices().filter(function(x){{return x.lang && x.lang.indexOf('ko')===0;}});
      if (v.length) u.voice = v[0]; else document.getElementById('m').innerText='한국어 음성이 없으면 다른 언어 음성으로 읽힐 수 있어요';
      speechSynthesis.speak(u);
    }};
    </script>""", height=48)


def esc(x):
    return html.escape(str(x))


def _fin(w):
    w = str(w).strip()
    return bool(w) and "가" <= w[-1] <= "힣" and (ord(w[-1]) - 0xAC00) % 28 != 0


def _is_rieul(w):
    w = str(w).strip()
    return bool(w) and "가" <= w[-1] <= "힣" and (ord(w[-1]) - 0xAC00) % 28 == 8


def summary_text(r):
    rules = []
    for s in r["steps"]:
        if s["cat"].startswith("("):
            continue
        if s["rule"] not in rules:
            rules.append(s["rule"])
    if r["input"] == r["final"] and not rules:
        eun = "은" if _fin(r["input"]) else "는"
        ro = "로" if (not _fin(r["final"]) or _is_rieul(r["final"])) else "으로"
        return f"<b>'{esc(r['input'])}'</b>{eun} 적힌 그대로 <b>[{esc(r['final'])}]</b>{ro} 발음해요. 적용되는 음운 변동이 없어요."
    joined = ", ".join(rules) if rules else "연음"
    ie = "이에요" if _fin(r["final"]) else "예요"
    return f"<b>'{esc(r['input'])}'</b>의 표준 발음은 <b>[{esc(r['final'])}]</b>{ie}. 적용된 음운 변동: <b>{esc(joined)}</b>"


def render_result(r, idx):
    st.markdown(summary_text(r), unsafe_allow_html=True)
    if not r["spelling"]:
        return
    # 1) 철자 vs 발음
    st.markdown(f"""
    <div class="pron-card"><div class="pron-row">
      <div><div class="pron-label">철자</div><div class="pron-text">{esc(r['input'])}</div></div>
      <div class="arrow">→</div>
      <div><div class="pron-label">표준 발음 (바뀐 글자 강조)</div>
           <div class="pron-text">[{rebuild(r)}]</div></div>
    </div></div>""", unsafe_allow_html=True)

    # 2) 음성
    audio = make_tts(r["final"])
    c1, c2 = st.columns([1, 1])
    with c1:
        if audio:
            st.audio(audio, format="audio/mp3")
        else:
            st.caption("Google 음성을 불러오지 못했어요. 오른쪽 버튼을 써 보세요.")
    with c2:
        browser_tts(r["final"], f"tts{idx}")

    # 3) 형태소 분석
    with st.expander("① 형태소 분석 결과", expanded=True):
        rows = "".join(
            f"<tr><td>{esc(m['form'])}</td><td>{esc(m['tag'])}</td><td>{esc(m['name'])}</td><td>{esc(m['kind'])}</td></tr>"
            for m in r["morphs"])
        st.markdown(f"<table class='mtab'><tr><th>형태소</th><th>품사 태그</th><th>품사</th><th>구분</th></tr>{rows}</table>",
                    unsafe_allow_html=True)
        if r["bounds"]:
            st.markdown("**형태소 경계**")
            st.markdown(" ".join(f"<span class='chip'>{esc(b['between'])} · {esc(b['type'])} "
                                 f"<span style='color:#8a99b3'>({esc(b['source'])})</span></span>"
                                 for b in r["bounds"]), unsafe_allow_html=True)
        st.caption("음운 변동은 같은 철자라도 형태소 경계(조사·어미·접사인지, 합성어인지)에 따라 달라져요.")

    # 4) 음운 변동 과정
    with st.expander(f"② 음운 변동 과정 ({len(r['steps'])}단계)", expanded=True):
        if not r["steps"]:
            st.write("적용되는 음운 변동이 없어요.")
        for n, s in enumerate(r["steps"], 1):
            cat = s["cat"] if s["cat"] in ("교체", "탈락", "첨가", "축약") else "other"
            artic = "".join(f"<div class='artic'>🗣 {esc(a)}</div>" for a in s["artic"] if a)
            st.markdown(f"""
            <div class="step t-{cat}">
              <div class="step-head">{n}. {esc(s['rule'])}<span class="badge b-{cat}">{esc(s['cat'])}</span>
                  <span class="art">표준 발음법 {esc(s['art'])}</span></div>
              <div class="flow">{esc(s['before'])} → <b>{esc(s['after'])}</b></div>
              <div class="small">📍 <b>환경</b> {esc(s['env'])}</div>
              <div class="small">🔁 <b>변화</b> {esc(s['change'])}</div>
              {artic}
            </div>""", unsafe_allow_html=True)
        st.markdown(f"**최종 표준 발음: [{esc(r['final'])}]**")

    for n_ in r["notes"]:
        st.info(n_)


def rebuild(r):
    """최종 발음을 원문 모양(띄어쓰기 포함)으로 만들면서 바뀐 음절에 강조 표시"""
    out = []
    chars = list(r["final"])
    pron_iter = iter(zip(r["pron"], r["changed"]))
    for c in chars:
        if "가" <= c <= "힣":
            try:
                p, ch = next(pron_iter)
            except StopIteration:
                p, ch = c, False
            out.append(f'<span class="chg">{esc(p)}</span>' if ch else esc(p))
        else:
            out.append(esc(c))
    return "".join(out)


# ───────────── 화면 ─────────────
st.markdown("""<div class="hero"><h1>🔬 말소리 연구소</h1>
<p>단어나 문장을 입력하면 형태소를 분석하고, 어떤 음운 변동이 왜 일어나는지 단계별로 설명해요.</p></div>""",
            unsafe_allow_html=True)

with st.sidebar:
    st.header("🧪 예시로 해 보기")
    examples = ["국물", "신라", "같이", "국립", "꽃잎", "밭이", "굳히다", "닭을", "읽는", "솜이불", "생산량", "할 것을"]
    cols = st.columns(3)
    for i, ex in enumerate(examples):
        if cols[i % 3].button(ex, key=f"ex{i}", use_container_width=True):
            st.session_state["pending"] = ex
    st.divider()
    if st.button("🗑 대화 지우기", use_container_width=True):
        st.session_state["messages"] = []
    st.divider()
    st.markdown("""**분석 순서**
1. Kiwi로 형태소 분석
2. 형태소 경계 판단 (+합성어 사전)
3. 표준 발음법 규칙을 순서대로 적용
   - ㅎ 축약·탈락 → 구개음화 → ㄴ 첨가 → 연음 → 자음군 단순화 → 끝소리 규칙 → ㄹ의 비음화 → 비음화 → 유음화 → 된소리되기 → 이중 모음
4. 표준 발음 출력 + 음성 재생""")
    st.caption("한계: 소리의 길이(장단)는 표시하지 않아요. ㄴ 첨가·사잇소리처럼 단어마다 다른 현상은 "
               "사전에 등록한 단어와 규칙 추정으로 처리하므로, 안내 문구가 뜨면 사전을 확인하세요.")

if "messages" not in st.session_state:
    st.session_state["messages"] = []

analyzer = get_analyzer()

with st.chat_message("assistant", avatar="🔬"):
    st.markdown("안녕하세요! 발음이 궁금한 **단어나 문장**을 입력해 보세요. 예: `국물`, `꽃잎`, `닭을 삶고`")

for i, m in enumerate(st.session_state["messages"]):
    with st.chat_message(m["role"], avatar="🧑‍🎓" if m["role"] == "user" else "🔬"):
        if m["role"] == "user":
            st.markdown(esc(m["text"]))
        else:
            render_result(m["result"], i)

prompt = st.chat_input("단어나 문장을 입력하세요 (예: 국립, 같이, 밭이랑 꽃잎)")
if not prompt and st.session_state.get("pending"):
    prompt = st.session_state.pop("pending")

if prompt:
    prompt = prompt.strip()[:200]
    st.session_state["messages"].append({"role": "user", "text": prompt})
    with st.chat_message("user", avatar="🧑‍🎓"):
        st.markdown(esc(prompt))
    with st.chat_message("assistant", avatar="🔬"):
        if not any("가" <= c <= "힣" for c in prompt):
            st.markdown("한글 단어나 문장을 입력해 주세요. 😊")
        else:
            with st.spinner("분석 중..."):
                r = analyzer.analyze(prompt)
            st.session_state["messages"].append({"role": "assistant", "result": r})
            render_result(r, len(st.session_state["messages"]) - 1)
