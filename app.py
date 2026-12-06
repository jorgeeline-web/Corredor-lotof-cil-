from itertools import combinations_with_replacement, permutations
from math import comb
import random
import streamlit as st

st.set_page_config(
    page_title="Corredor Lotofácil PRO 3.1", page_icon="🍀", layout="centered"
)

# ---------------------------------------------------------------- constantes
TOTAL = comb(25, 15)  # 3.268.760 combinações possíveis
PRECO_JOGO = 3.50
ULTIMO_PADRAO = "01 02 06 08 10 11 12 15 16 17 20 21 22 23 24"

SOMA_MIN, SOMA_MAX = 178, 212
PARES_MIN, PARES_MAX = 7, 9
REP_MIN, REP_MAX = 8, 10

LARGURAS = [
    ("Estreito (≥ 3% - Ideal)", 0.03),
    ("Bem Estreito (≥ 5%)", 0.05),
    ("Padrão (≥ 2%)", 0.02),
    ("Início 01-02-03 (≥ 9%)", 0.09),
]

PADROES = {
    "Base": (1, 1, 1, 1, 2, 2, 3, 4),
    "Fragmentado": (1, 1, 1, 2, 2, 2, 3, 3),
    "Bloco 5": (1, 1, 1, 2, 2, 3, 5),
}

ESTRATEGIAS = {
    "Revezamento Campeão (4 Base + 3 Frag. + 3 Bloco 5)": [
        "Base",
        "Fragmentado",
        "Bloco 5",
    ],
    "Apenas Base (1·1·1·1·2·2·3·4)": ["Base"],
    "Apenas Fragmentado (1·1·1·2·2·2·3·3)": ["Fragmentado"],
    "Apenas Bloco 5 (1·1·1·2·2·3·5)": ["Bloco 5"],
}

# ---------------------------------------------------------------- estilo
st.markdown(
    """
<style>
.hero{background:linear-gradient(135deg,#4B0082,#7B1FA2 60%,#1B5E20);
  padding:20px;border-radius:16px;color:#fff;margin-bottom:16px}
.card{background:#F8F9FA;color:#222;border-left:5px solid #7B1FA2;
  padding:12px;border-radius:10px;margin-bottom:10px}
.card.fora{border-left-color:#EF6C00}
.bola{display:inline-block;background:#7B1FA2;color:#fff;font-weight:700;
  border-radius:50%;width:27px;height:27px;line-height:27px;
  text-align:center;font-size:12px;margin:2px}
.rep{background:#2E7D32}
.pct{float:right;background:#E8F5E9;color:#1B5E20;padding:2px 8px;
  border-radius:12px;font-size:12px;font-weight:700;border:1px solid #A5D6A7}
.meta{font-size:12px;color:#555;margin-top:6px;font-weight:600}
.tbl{width:100%;border-collapse:collapse;font-size:10px;text-align:center}
.tbl th,.tbl td{border:1px solid #DDD;padding:2px 1px}
.cv{background:#C8E6C9;color:#1B5E20}
.cf{background:#FAFAFA;color:#BBB}
.cok{background:#1B5E20;color:#fff;font-weight:800}
.cno{background:#C62828;color:#fff;font-weight:800}
</style>
""",
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------- matemática
def _prob_pos(k, pos):
    """Chance de a dezena k ser a 'pos'-ésima menor dentre as 15 sorteadas."""
    if pos - 1 > k - 1 or 15 - pos > 25 - k:
        return 0.0
    return (comb(k - 1, pos - 1) * comb(25 - k, 15 - pos)) / TOTAL


# Tabela calculada uma única vez
PROB = {(k, p): _prob_pos(k, p) for k in range(1, 26) for p in range(1, 16)}
MAXP = [max(PROB[(k, p)] for k in range(1, 26)) for p in range(1, 16)]
SOMA_MAXP = sum(MAXP)


@st.cache_data
def calcular_corredor(min_prob):
    faixa = []
    for p in range(1, 16):
        ks = [k for k in range(1, 26) if PROB[(k, p)] >= min_prob]
        faixa.append((min(ks), max(ks)) if ks else (1, 25))
    return faixa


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
    """Aderência ao padrão (NÃO é chance de acertar)."""
    ad = sum(PROB[(jogo[p], p + 1)] for p in range(15)) / SOMA_MAXP * 100
    s = sum(jogo)
    pa = sum(1 for n in jogo if n % 2 == 0)
    bonus = 6 if 185 <= s <= 205 else (3 if SOMA_MIN <= s <= SOMA_MAX else 0)
    bonus += 5 if pa in (7, 8) else (2 if pa == 9 else 0)
    if u_set:
        rep = len(set(jogo) & u_set)
        bonus += 5 if rep == 9 else (3 if rep in (8, 10) else 0)
    return min(99.4, round(ad * 0.85 + bonus, 1))


def passa_filtro(j, uset):
    pares = sum(1 for n in j if n % 2 == 0)
    if not (PARES_MIN <= pares <= PARES_MAX):
        return False
    if not (SOMA_MIN <= sum(j) <= SOMA_MAX):
        return False
    if uset and not (REP_MIN <= len(set(j) & uset) <= REP_MAX):
        return False
    return True


# ---------------------------------------------------------------- utilidades
def ler_dezenas(txt):
    """Devolve (lista, erro). Aceita espaço ou vírgula, valida 01-25."""
    try:
        nums = [int(x) for x in txt.replace(",", " ").split()]
    except ValueError:
        return None, "Use só números separados por espaço."
    if any(n < 1 or n > 25 for n in nums):
        return None, "As dezenas devem estar entre 01 e 25."
    if len(set(nums)) != len(nums):
        return None, "Há dezenas repetidas."
    return nums, None


def brl(v):
    sinal = "-" if v < 0 else ""
    s = f"{abs(v):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{sinal}R$ {s}"


# ---------------------------------------------------------------- cabeçalho
st.markdown(
    '<div class="hero"><h3 style="margin:0">🍀 Corredor Lotofácil PRO 3.1</h3>'
    "<small>Mapa do Corredor + Revezamento + Índice de Força (%)</small></div>",
    unsafe_allow_html=True,
)
t1, t2, t3, t4 = st.tabs(["🏠 Início", "🗺️ Mapa", "🎲 Gerar", "✅ Conferir"])

# ---------------------------------------------------------------- INÍCIO
with t1:
    st.info(
        "**🗺️ Mapa do Corredor:** digite qualquer resultado e veja as 15 bolas"
        " na faixa verde de probabilidade."
    )
    st.success(
        "**🎲 Gerar Jogos:** combina Corredor + Revezamento + Soma + Pares +"
        " Repetidas e ordena pela **Força (%)**."
    )
    st.info(
        "**✅ Conferidor:** corrige seus volantes, calcula custo, retorno e"
        " saldo."
    )
    st.warning(
        "**Importante:** a Força (%) mede só o quanto o jogo se parece com o"
        " padrão. Todo jogo de 15 dezenas tem a mesma chance real:"
        f" 1 em {TOTAL:,}.".replace(",", ".")
        + " O filtro muda o perfil dos jogos, não a probabilidade."
    )

# ---------------------------------------------------------------- MAPA
with t2:
    lm = st.selectbox(
        "Faixa do Corredor:", LARGURAS, format_func=lambda x: x[0], key="lm"
    )[1]
    em = st.text_input("Digite ou cole até 15 dezenas:", ULTIMO_PADRAO)
    cm = calcular_corredor(lm)

    nums, err = ler_dezenas(em)
    if err:
        st.warning(err)
        dm = []
    else:
        dm = sorted(nums)
        if len(dm) > 15:
            st.warning(
                f"Você digitou {len(dm)} dezenas. O mapa usa só as 15 menores."
            )
            dm = dm[:15]

    if dm:
        dentro = sum(1 for i, d in enumerate(dm) if cm[i][0] <= d <= cm[i][1])
        st.metric(
            "Encaixe no Corredor Verde",
            f"{dentro} de {len(dm)} bolas ({round(dentro / len(dm) * 100)}%)",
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
            if hit and inc:
                tb += f'<td class="cok">{k:02d}</td>'
            elif hit:
                tb += f'<td class="cno">{k:02d}</td>'
            elif inc:
                tb += '<td class="cv">•</td>'
            else:
                tb += '<td class="cf"></td>'
        tb += "</tr>"
    st.markdown(tb + "</table>", unsafe_allow_html=True)
    st.caption("🟩 Verde escuro = dentro do corredor | 🟥 Vermelho = fora")

# ---------------------------------------------------------------- GERAR
with t3:
    modo = st.selectbox("📐 Estratégia:", list(ESTRATEGIAS))
    larg = st.selectbox("🎯 Largura:", LARGURAS, format_func=lambda x: x[0])[1]
    qtd = st.slider("🎟️ Quantidade:", 5, 30, 10)
    ult = st.text_input("🔄 Último sorteio:", ULTIMO_PADRAO)
    completar = st.checkbox(
        "Completar com jogos fora do filtro se faltar",
        value=False,
        help=(
            "Desligado: entrega só jogos que passaram em soma, pares e"
            " repetidas (pode vir menos que o pedido)."
        ),
    )

    if st.button(
        "🚀 Gerar Jogos Filtrados", type="primary", use_container_width=True
    ):
        avisos = []
        uset = set()
        lido, err = ler_dezenas(ult)
        if err or lido is None or len(lido) != 15:
            avisos.append(
                "⚠️ Último sorteio inválido (precisa de 15 dezenas distintas"
                " entre 01 e 25). O filtro de repetidas ficou DESLIGADO."
            )
        else:
            uset = set(lido)

        nomes = ESTRATEGIAS[modo]
        with st.spinner("Gerando jogos..."):
            brutos = {n: gerar_por_padrao(PADROES[n], larg) for n in nomes}
        filtrados = {
            n: [j for j in brutos[n] if passa_filtro(j, uset)] for n in nomes
        }

        if len(nomes) == 3:
            q1, q2 = round(qtd * 0.4), round(qtd * 0.3)
            cotas = {nomes[0]: q1, nomes[1]: q2, nomes[2]: qtd - q1 - q2}
        else:
            cotas = {nomes[0]: qtd}

        sel = []
        for n in nomes:
            pool = filtrados[n]
            sel += random.sample(pool, min(cotas[n], len(pool)))

        # redistribui a sobra dentro dos jogos que passaram no filtro
        if len(sel) < qtd:
            ja = set(sel)
            resto = [j for n in nomes for j in filtrados[n] if j not in ja]
            sel += random.sample(resto, min(qtd - len(sel), len(resto)))

        fora = set()
        if len(sel) < qtd and completar:
            ja = set(sel)
            resto = [j for n in nomes for j in brutos[n] if j not in ja]
            extra = random.sample(resto, min(qtd - len(sel), len(resto)))
            fora = set(extra)
            sel += extra
            avisos.append(
                f"⚠️ {len(extra)} jogo(s) NÃO passaram nos filtros e foram"
                " adicionados para completar a quantidade (borda laranja)."
            )

        mtot = sum(len(filtrados[n]) for n in nomes)
        if len(sel) < qtd:
            avisos.append(
                f"⚠️ Só {len(sel)} de {qtd} jogos passaram nos filtros"
                f" (soma {SOMA_MIN}-{SOMA_MAX}, {PARES_MIN}-{PARES_MAX} pares,"
                f" {REP_MIN}-{REP_MAX} repetidas). Para ter mais, escolha uma"
                " largura maior (ex.: ≥ 2%) ou ative 'Completar'."
            )
        for n in nomes:
            if len(filtrados[n]) < cotas[n]:
                avisos.append(
                    f"ℹ️ Padrão {n}: só {len(filtrados[n])} jogos passaram"
                    f" (cota era {cotas[n]})."
                )

        sel.sort(key=lambda j: forca_jogo(j, uset), reverse=True)
        st.session_state["j31"] = sel
        st.session_state["u31"] = uset
        st.session_state["m31"] = mtot
        st.session_state["a31"] = avisos
        st.session_state["f31"] = fora

    if "j31" in st.session_state:
        jg = st.session_state["j31"]
        us = st.session_state.get("u31", set())
        mt = st.session_state.get("m31", 0)
        fora = st.session_state.get("f31", set())
        for a in st.session_state.get("a31", []):
            st.warning(a)

        n = len(jg)
        c1, c2, c3 = st.columns(3)
        c1.metric("Matriz filtrada", f"{mt:,}".replace(",", "."))
        c2.metric("14 pts (real)", f"{n * 150 / TOTAL * 100:.4f}%")
        c3.metric("15 pts (real)", f"{n / TOTAL * 100:.6f}%")
        cond = f"{n / mt * 100:.3f}%" if mt else "—"
        st.caption(
            f"Chance real com {n} jogo(s). É igual para qualquer jogo: o filtro"
            " muda o perfil, não a probabilidade. Só SE o sorteio cair dentro"
            f" da matriz filtrada, a chance de 15 pts seria ≈ {cond}."
        )

        for idx, j in enumerate(jg, 1):
            pa = sum(1 for x in j if x % 2 == 0)
            bh = "".join(
                f'<span class="bola{" rep" if x in us else ""}">{x:02d}</span>'
                for x in j
            )
            rep = len(set(j) & us) if us else 0
            classe = "card fora" if j in fora else "card"
            st.markdown(
                f'<div class="{classe}"><b>Jogo {idx:02d}</b>'
                f'<span class="pct">🔥 Força: {forca_jogo(j, us)}%</span>'
                f'<div style="margin-top:6px">{bh}</div>'
                f'<div class="meta">Soma: {sum(j)} • {pa}P/{15 - pa}Í •'
                f" {rep} Repetidas</div></div>",
                unsafe_allow_html=True,
            )

        txt = "\n".join(" ".join(f"{x:02d}" for x in j) for j in jg)
        st.text_area("📋 Copie seus jogos:", txt, height=150)
        st.download_button(
            "📥 Baixar Jogos (.txt)",
            txt,
            file_name="jogos_corredor_pro.txt",
            use_container_width=True,
        )

# ---------------------------------------------------------------- CONFERIR
with t4:
    rt = st.text_input("🎯 15 dezenas sorteadas:", ULTIMO_PADRAO)
    jt = st.text_area(
        "🎟️ Seus jogos (1 por linha):",
        value="\n".join(
            " ".join(f"{x:02d}" for x in j)
            for j in st.session_state.get("j31", [])
        ),
        height=180,
    )
    st.caption("Valores dos prêmios e do jogo (confira no site da Caixa):")
    p1, p2, p3, p4 = st.columns(4)
    v11 = p1.number_input("11 pts", min_value=0.0, value=7.0, step=0.5)
    v12 = p2.number_input("12 pts", min_value=0.0, value=14.0, step=0.5)
    v13 = p3.number_input("13 pts", min_value=0.0, value=35.0, step=0.5)
    custo = p4.number_input("Custo/jogo", min_value=0.0, value=PRECO_JOGO, step=0.5)

    if st.button("🔍 Conferir Agora", type="primary", use_container_width=True):
        res, err = ler_dezenas(rt)
        if err or res is None or len(res) != 15:
            st.error(
                "O resultado precisa ter 15 dezenas distintas entre 01 e 25."
                + (f" ({err})" if err else "")
            )
        else:
            res = set(res)
            premios = {11: v11, 12: v12, 13: v13}
            linhas = [x.strip() for x in jt.strip().splitlines() if x.strip()]
            saida, erros = [], []
            retorno, premiados, n14, n15 = 0.0, 0, 0, 0
            for i, linha in enumerate(linhas, 1):
                nums, e = ler_dezenas(linha)
                if e or nums is None or len(nums) != 15:
                    motivo = e or f"tem {len(nums or [])} dezenas (precisa de 15)"
                    erros.append(f"Jogo {i:02d}: {motivo}")
                    continue
                ac = len(set(nums) & res)
                if ac >= 11:
                    premiados += 1
                if ac == 15:
                    n15 += 1
                    tag = "💎 **15 PONTOS** (prêmio por rateio)"
                elif ac == 14:
                    n14 += 1
                    tag = "💎 **14 PONTOS** (prêmio por rateio)"
                elif ac >= 11:
                    retorno += premios[ac]
                    tag = f"🏆 **{ac} PONTOS** ({brl(premios[ac])})"
                else:
                    tag = f"{ac} pontos"
                saida.append((i, tag))

            for e in erros:
                st.warning(e)

            validos = len(saida)
            gasto = validos * custo
            m1, m2, m3 = st.columns(3)
            m1.metric("Conferidos", validos)
            m2.metric("Premiados", premiados)
            m3.metric("Retorno fixo", brl(retorno))
            m4, m5 = st.columns(2)
            m4.metric("Custo", brl(gasto))
            m5.metric("Saldo", brl(retorno - gasto))
            if n14 or n15:
                st.info(
                    f"Você tem {n14} jogo(s) com 14 pts e {n15} com 15 pts. Esses"
                    " prêmios variam por concurso e NÃO estão somados no retorno."
                )
            for i, tag in saida:
                st.write(f"**Jogo {i:02d}:** {tag}")
