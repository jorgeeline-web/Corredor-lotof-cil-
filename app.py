from itertools import combinations_with_replacement, permutations
from math import comb
import random
import streamlit as st

st.set_page_config(
    page_title="Corredor Lotofácil PRO 3.0", page_icon="🍀", layout="centered"
)

st.markdown(
    "<style>.hero{background:linear-gradient(135deg,#4B0082,#7B1FA2"
    " 60%,#1B5E20);padding:20px;border-radius:16px;color:#fff;margin-bottom:16px}.card{background:#F8F9FA;border-left:5px"
    " solid"
    " #7B1FA2;padding:12px;border-radius:10px;margin-bottom:10px}.bola{display:inline-block;background:#7B1FA2;color:#fff;font-weight:700;border-radius:50%;width:27px;height:27px;line-height:27px;text-align:center;font-size:12px;margin:2px}.rep{background:#2E7D32}.pct{float:right;background:#E8F5E9;color:#1B5E20;padding:2px"
    " 8px;border-radius:12px;font-size:12px;font-weight:700;border:1px solid"
    " #A5D6A7}.meta{font-size:12px;color:#555;margin-top:6px;font-weight:600}.tbl{width:100%;border-collapse:collapse;font-size:10px;text-align:center}.tbl"
    " th,.tbl td{border:1px solid #DDD;padding:2px"
    " 1px}.cv{background:#C8E6C9;color:#1B5E20}.cf{background:#FAFAFA;color:#BBB}.cok{background:#1B5E20;color:#fff;font-weight:800}.cno{background:#C62828;color:#fff;font-weight:800}</style>",
    unsafe_allow_html=True,
)

def prob_pos(k, pos):
  if pos - 1 > k - 1 or 15 - pos > 25 - k:
    return 0.0
  return (comb(k - 1, pos - 1) * comb(25 - k, 15 - pos)) / comb(25, 15)

@st.cache_data
def calcular_corredor(min_prob):
  return [
      (
          min(k for k in range(1, 26) if prob_pos(k, p) >= min_prob),
          max(k for k in range(1, 26) if prob_pos(k, p) >= min_prob),
      )
      for p in range(1, 16)
  ]

@st.cache_data
def gerar_por_padrao(padrao_tuple, min_prob):
  corredor = calcular_corredor(min_prob)
  blocos_unicos = set(permutations(padrao_tuple))
  nb = len(padrao_tuple)
  base = [0] + [1] * (nb - 1) + [0]
  jogos = []
  for seq in blocos_unicos:
    for extras in combinations_with_replacement(range(nb + 1), 10 - (nb - 1)):
      esp = list(base)
      for e in extras:
        esp[e] += 1
      jogo, atual = [], 1
      for i in range(nb):
        atual += esp[i]
        for _ in range(seq[i]):
          jogo.append(atual)
          atual += 1
      if all(corredor[p][0] <= jogo[p] <= corredor[p][1] for p in range(15)):
        jogos.append(tuple(jogo))
  return jogos

def forca_jogo(jogo, u_set):
  probs = [prob_pos(jogo[p], p + 1) for p in range(15)]
  mprobs = [max(prob_pos(k, p + 1) for k in range(1, 26)) for p in range(15)]
  ad = (sum(probs) / sum(mprobs)) * 100
  s, pa = sum(jogo), sum(1 for n in jogo if n % 2 == 0)
  rep = len(set(jogo) & u_set) if u_set else 9
  b = (
      (6 if 185 <= s <= 205 else (3 if 178 <= s <= 212 else 0))
      + (5 if pa in (7, 8) else (2 if pa == 9 else 0))
      + (5 if rep == 9 else (3 if rep in (8, 10) else 0))
  )
  return min(99.4, round(ad * 0.85 + b, 1))

st.markdown(
    '<div class="hero"><h3 style="margin:0">🍀 Corredor Lotofácil PRO'
    ' 3.0</h3><small>Mapa do Corredor + Revezamento + Índice de Força'
    " (%)</small></div>",
    unsafe_allow_html=True,
)
t1, t2, t3, t4 = st.tabs(["🏠 Início", "🗺️ Mapa", "🎲 Gerar", "✅ Conferir"])

with t1:
  st.info(
      "**🗺️ Mapa do Corredor:** Digite qualquer resultado e veja as 15 bolas"
      " acendendo na faixa verde de probabilidade."
  )
  st.success(
      "**🎲 Gerar Jogos:** Combina Corredor + Revezamento + Soma + Repetidas e"
      " ordena pela **Força (%)**."
  )
  st.info(
      "**✅ Conferidor:** Corrige seus volantes automaticamente e calcula o"
      " retorno financeiro."
  )

with t2:
  lm = st.selectbox(
      "Faixa do Corredor:",
      [
          ("Estreito (≥ 3% - Ideal)", 0.03),
          ("Bem Estreito (≥ 5%)", 0.05),
          ("Padrão (≥ 2%)", 0.02),
          ("Início 01-02-03 (≥ 9%)", 0.09),
      ],
      format_func=lambda x: x[0],
      key="lm",
  )[1]
  em = st.text_input(
      "Digite ou cole até 15 dezenas:",
      "01 02 06 08 10 11 12 15 16 17 20 21 22 23 24",
  )
  cm = calcular_corredor(lm)
  try:
    dm = sorted(list(set(int(x) for x in em.replace(",", " ").split())))
    dm = [d for d in dm if 1 <= d <= 25][:15]
  except Exception:
    dm = []
  dentro = sum(1 for i, d in enumerate(dm) if cm[i][0] <= d <= cm[i][1])
  if dm:
    st.metric(
        "Encaixe no Corredor Verde",
        f"{dentro} de {len(dm)} bolas ({round(dentro/len(dm)*100)}%)",
    )
  tb = (
      '<table class="tbl"><tr><th>Nº</th>'
      + "".join(f"<th>{p}ª</th>" for p in range(1, 16))
      + "</tr>"
  )
  for k in range(1, 26):
    tb += f"<tr><td><b>{k:02d}</b></td>"
    for p in range(15):
      inc = cm[p][0] <= k <= cm[p][1]
      hit = p < len(dm) and dm[p] == k
      tb += (
          f'<td class="cok">{k:02d}</td>'
          if (hit and inc)
          else (
              f'<td class="cno">{k:02d}</td>'
              if hit
              else ('<td class="cv">•</td>' if inc else '<td class="cf"></td>')
          )
      )
    tb += "</tr>"
  st.markdown(tb + "</table>", unsafe_allow_html=True)
  st.caption("🟩 Verde escuro = Dentro do corredor | 🟥 Vermelho = Fora")

with t3:
  modo = st.selectbox(
      "📐 Estratégia:",
      [
          "Revezamento Campeão (4 Base + 3 Frag. + 3 Bloco 5)",
          "Apenas Base (1·1·1·1·2·2·3·4)",
          "Apenas Fragmentado (1·1·1·2·2·2·3·3)",
          "Apenas Bloco 5 (1·1·1·2·2·3·5)",
      ],
  )
  larg = st.selectbox(
      "🎯 Largura:",
      [
          ("Estreito (≥ 3% - Ideal)", 0.03),
          ("Bem Estreito (≥ 5%)", 0.05),
          ("Padrão (≥ 2%)", 0.02),
          ("Início 01-02-03 (≥ 9%)", 0.09),
      ],
      format_func=lambda x: x[0],
  )[1]
  qtd = st.slider("🎟️ Quantidade:", 5, 30, 10)
  ult = st.text_input(
      "🔄 Último sorteio:", "01 02 06 08 10 11 12 15 16 17 20 21 22 23 24"
  )
  if st.button(
      "🚀 Gerar Jogos Filtrados", type="primary", use_container_width=True
  ):
    try:
      uset = set(int(x) for x in ult.replace(",", " ").split())
      if len(uset) != 15:
        uset = set()
    except Exception:
      uset = set()

    def filt(lst):
      out = [
          j
          for j in lst
          if 7 <= sum(1 for n in j if n % 2 == 0) <= 9
          and 178 <= sum(j) <= 212
          and (not uset or 8 <= len(set(j) & uset) <= 10)
      ]
      return out if len(out) >= qtd else lst

    if "Revezamento" in modo:
      b1, b2, b3 = (
          filt(gerar_por_padrao((1, 1, 1, 1, 2, 2, 3, 4), larg)),
          filt(gerar_por_padrao((1, 1, 1, 2, 2, 2, 3, 3), larg)),
          filt(gerar_por_padrao((1, 1, 1, 2, 2, 3, 5), larg)),
      )
      mtot = len(b1) + len(b2) + len(b3)
      q1, q2 = round(qtd * 0.4), round(qtd * 0.3)
      sel = (
          random.sample(b1, min(q1, len(b1)))
          + random.sample(b2, min(q2, len(b2)))
          + random.sample(b3, min(qtd - q1 - q2, len(b3)))
      )
    else:
      mp = {
          "Base": (1, 1, 1, 1, 2, 2, 3, 4),
          "Fragmentado": (1, 1, 1, 2, 2, 2, 3, 3),
          "Bloco 5": (1, 1, 1, 2, 2, 3, 5),
      }
      pool = filt(gerar_por_padrao(mp[[k for k in mp if k in modo][0]], larg))
      mtot = len(pool)
      sel = random.sample(pool, min(qtd, len(pool)))
    sel.sort(key=lambda j: forca_jogo(j, uset), reverse=True)
    st.session_state["jv3"], st.session_state["uv3"], st.session_state["mv3"] = (
        sel,
        uset,
        mtot,
    )

  if "jv3" in st.session_state:
    jg, us, mt = (
        st.session_state["jv3"],
        st.session_state["uv3"],
        st.session_state["mv3"],
    )
    c1, c2, c3 = st.columns(3)
    c1.metric("Matriz Filtrada", f"{mt:,}".replace(",", "."))
    c2.metric("14 pts (Filtro)", f"{min(99.9,(len(jg)*150/max(1,mt))*100):.1f}%")
    c3.metric("15 pts (Filtro)", f"{min(99.9,(len(jg)/max(1,mt))*100):.3f}%")
    for idx, j in enumerate(jg, 1):
      pa = sum(1 for n in j if n % 2 == 0)
      bh = "".join(
          f'<span class="bola {"rep" if n in us else ""}">{n:02d}</span>'
          for n in j
      )
      st.markdown(
          f'<div class="card"><b>Jogo {idx:02d}</b><span class="pct">🔥 Força:'
          f' {forca_jogo(j,us)}%</span><div'
          f' style="margin-top:6px">{bh}</div><div class="meta">Soma: {sum(j)}'
          f" • {pa}P/{15-pa}Í • {len(set(j)&us) if us else 0}"
          " Repetidas</div></div>",
          unsafe_allow_html=True,
      )
    txt = "\n".join(" ".join(f"{n:02d}" for n in j) for j in jg)
    st.text_area("📋 Copie seus jogos:", txt, height=150)
    st.download_button(
        "📥 Baixar Jogos (.txt)",
        txt,
        file_name="jogos_corredor_pro.txt",
        use_container_width=True,
    )

with t4:
  rt = st.text_input(
      "🎯 15 dezenas sorteadas:", "01 02 06 08 10 11 12 15 16 17 20 21 22 23 24"
  )
  jt = st.text_area(
      "🎟️ Seus jogos (1 por linha):",
      value="\n".join(
          " ".join(f"{n:02d}" for n in j)
          for j in st.session_state.get("jv3", [])
      ),
      height=180,
  )
  if st.button("🔍 Conferir Agora", type="primary", use_container_width=True):
    try:
      res = set(int(x) for x in rt.replace(",", " ").split())
      lns = [l.strip() for l in jt.strip().splitlines() if l.strip()]
      pf = {11: 7.0, 12: 14.0, 13: 35.0}
      tg, pr, out = 0.0, 0, []
      for i, l in enumerate(lns, 1):
        ac = len(set(int(x) for x in l.replace(",", " ").split()) & res)
        if ac >= 11:
          pr += 1
          v = pf.get(ac, 0.0)
          tg += v
          tag = (
              f"🏆 **{ac} PONTOS** (R$ {v:,.2f})"
              if v > 0
              else f"💎 **{ac} PONTOS (Rateio!)**"
          )
        else:
          tag = f"{ac} pontos"
        out.append((i, tag, ac))
      m1, m2, m3 = st.columns(3)
      m1.metric("Conferidos", len(lns))
      m2.metric("Premiados", pr)
      m3.metric("Retorno Fixo", f"R$ {tg:,.2f}".replace(".", ","))
      for i, tag, ac in out:
        st.write(f"**Jogo {i:02d}:** {tag}")
        
    except Exception:
      st.error("Erro")
        




    
