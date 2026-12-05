from itertools import combinations_with_replacement, permutations
from math import comb
import random
import pandas as pd
import streamlit as st

st.set_page_config(page_title='Corredor Lotofácil PRO', layout='centered')
st.title('🎯 Corredor Lotofácil PRO')
st.caption(
    'Gerador Estatístico: Corredor Posicional + Blocos + Revezamento +'
    ' Equilíbrio'
)


@st.cache_data
def calcular_corredor(min_prob):
  def prob_pos(k, pos):
    if pos - 1 > k - 1 or 15 - pos > 25 - k:
      return 0.0
    return (comb(k - 1, pos - 1) * comb(25 - k, 15 - pos)) / comb(25, 15)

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
  num_blocos = len(padrao_tuple)
  num_espacos = num_blocos + 1
  pulos_obrigatorios = num_blocos - 1
  extras_totais = 10 - pulos_obrigatorios

  jogos = []
  base_espacos = [0] + [1] * pulos_obrigatorios + [0]
  for seq in blocos_unicos:
    for extras in combinations_with_replacement(
        range(num_espacos), extras_totais
    ):
      espacos = list(base_espacos)
      for e in extras:
        espacos[e] += 1
      jogo = []
      atual = 1
      for i in range(num_blocos):
        atual += espacos[i]
        for _ in range(seq[i]):
          jogo.append(atual)
          atual += 1
      if all(corredor[p][0] <= jogo[p] <= corredor[p][1] for p in range(15)):
        jogos.append(tuple(jogo))
  return jogos


aba1, aba2 = st.tabs(['🎲 Gerar Jogos', '✅ Conferidor'])

with aba1:
  modo = st.radio(
      'Modo de Geração:',
      [
          'Revezamento Campeão (4 Base + 3 Frag. + 3 Bloco 5)',
          'Apenas Padrão Base (1·1·1·1·2·2·3·4)',
          'Apenas Fragmentado (1·1·1·2·2·2·3·3)',
          'Apenas Com Bloco de 5 (1·1·1·2·2·3·5)',
      ],
  )

  largura = st.selectbox(
      'Largura do Corredor:',
      [
          ('Estreito (≥ 3% - Ideal)', 0.03),
          ('Bem Estreito (≥ 5%)', 0.05),
          ('Padrão (≥ 2%)', 0.02),
          ('Início 01, 02 e 03 (≥ 9%)', 0.09),
      ],
      format_func=lambda x: x[0],
  )[1]

  qtd = st.slider('Quantidade de Jogos:', 5, 30, 10)

  ultimo_txt = st.text_input(
      'Último sorteio (opcional, para filtrar 8 a 10 repetidas):',
      '01 02 06 08 10 11 12 15 16 17 20 21 22 23 24',
  )

  if st.button('🚀 Gerar Jogos Filtrados', use_container_width=True):
    try:
      ultimo_set = set(int(x) for x in ultimo_txt.replace(',', ' ').split())
      if len(ultimo_set) != 15:
        ultimo_set = set()
    except:
      ultimo_set = set()

    def filtrar_equilibrio(lista):
      filtrados = []
      for j in lista:
        pares = sum(1 for n in j if n % 2 == 0)
        soma = sum(j)
        rep = len(set(j) & ultimo_set) if ultimo_set else 9
        if (
            7 <= pares <= 9
            and 178 <= soma <= 212
            and (not ultimo_set or 8 <= rep <= 10)
        ):
          filtrados.append(j)
      return filtrados if len(filtrados) >= qtd else lista

    selecionados = []
    if 'Revezamento' in modo:
      b1 = filtrar_equilibrio(
          gerar_por_padrao((1, 1, 1, 1, 2, 2, 3, 4), largura)
      )
      b2 = filtrar_equilibrio(
          gerar_por_padrao((1, 1, 1, 2, 2, 2, 3, 3), largura)
      )
      b3 = filtrar_equilibrio(gerar_por_padrao((1, 1, 1, 2, 2, 3, 5), largura))
      q1 = round(qtd * 0.4)
      q2 = round(qtd * 0.3)
      q3 = qtd - q1 - q2
      selecionados = (
          random.sample(b1, min(q1, len(b1)))
          + random.sample(b2, min(q2, len(b2)))
          + random.sample(b3, min(q3, len(b3)))
      )
    else:
      mapa = {
          'Base': (1, 1, 1, 1, 2, 2, 3, 4),
          'Fragmentado': (1, 1, 1, 2, 2, 2, 3, 3),
          'Bloco de 5': (1, 1, 1, 2, 2, 3, 5),
      }
      chave = [k for k in mapa if k in modo][0]
      pool = filtrar_equilibrio(gerar_por_padrao(mapa[chave], largura))
      selecionados = random.sample(pool, min(qtd, len(pool)))

    st.session_state['jogos'] = selecionados
    st.success(
        f'✅ {len(selecionados)} jogos gerados e equilibrados com sucesso!'
    )

  if 'jogos' in st.session_state:
    texto_copiar = '\n'.join(
        ' '.join(f'{n:02d}' for n in j) for j in st.session_state['jogos']
    )
    st.text_area('📋 Copie seus jogos:', texto_copiar, height=250)

with aba2:
  res_txt = st.text_input(
      'Cole as 15 dezenas sorteadas:',
      '01 02 06 08 10 11 12 15 16 17 20 21 22 23 24',
  )
  jogos_txt = st.text_area('Cole seus jogos (1 por linha):', height=200)
  if st.button('🔍 Conferir Resultados', use_container_width=True):
    res = set(int(x) for x in res_txt.replace(',', ' ').split())
    for idx, linha in enumerate(jogos_txt.strip().splitlines(), 1):
      nums = set(int(x) for x in linha.replace(',', ' ').split())
      acertos = len(nums & res)
      tag = '🏆 PREMIOU!' if acertos >= 11 else ''
      st.write(f'**Jogo {idx:02d}:** {acertos} pontos {tag}')
