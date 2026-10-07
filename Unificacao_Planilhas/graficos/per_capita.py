import os
import matplotlib

matplotlib.use('TkAgg')  # Backend para exibição em janela nativa
import matplotlib.colors as colors
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

caminho_planilha = os.path.join(
    os.path.dirname(__file__),
    '..',
    'Planilha_Siops_CraJuBar_unificada_2020_2025.xlsx',
)
df = pd.read_excel(caminho_planilha)

populacao = {
    'Crato': {
        2020: 133031,
        2021: 133913,
        2022: 131050,
        2023: 131050,
        2024: 138232,
        2025: 139027,
    },
    'Juazeiro do Norte': {
        2020: 276264,
        2021: 278264,
        2022: 286120,
        2023: 286120,
        2024: 303004,
        2025: 305531,
    },
    'Barbalha': {
        2020: 61228,
        2021: 61662,
        2022: 75003,
        2023: 75003,
        2024: 75003,
        2025: 81441,
    },
}

#Converte o dicionário de população para DataFrame auxiliar
df_pop = (
    pd.DataFrame(populacao)
    .unstack()
    .reset_index(name='Populacao')
    .rename(columns={'level_0': 'Município', 'level_1': 'Ano'})
)

#Filtra apenas a fase de (Despesas Pagas)
df_pagas = df[df['Fase'] == 'Despesas Pagas'].copy()

df_pagas = pd.merge(df_pagas, df_pop, on=['Município', 'Ano'], how='left')

#Agrupa os valores pagos por Município, Subfunção e Ano
gasto_subfuncao_ano = (
    df_pagas.groupby(['Município', 'Subfuncao', 'Ano'], observed=True)
    .agg({'Valor': 'sum', 'Populacao': 'first'})
    .reset_index()
)

#Calcula o Gasto Per Capita no Ano (R$ por habitante)
gasto_subfuncao_ano['Gasto_Per_Capita'] = (
    gasto_subfuncao_ano['Valor'] / gasto_subfuncao_ano['Populacao']
)

#Média Anual do Gasto Per Capita por Subfunção e Município
matriz_per_capita = (
    gasto_subfuncao_ano.groupby(['Subfuncao', 'Município'], observed=True)[
        'Gasto_Per_Capita'
    ]
    .mean()
    .unstack(level='Município')
    .fillna(0)
)

#Limpa o texto das Subfunções
matriz_per_capita.index = matriz_per_capita.index.str.replace(
    'Subfunção - ', ''
)

matriz_preenchida = matriz_per_capita.fillna(0)

#Formatada em texto no padrão brasileiro
annot_matrix = matriz_preenchida.map(
    lambda x: '0,00'
    if x == 0
    else f'{x:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
)

plt.figure(figsize=(12, 7))

ax = sns.heatmap(
        matriz_per_capita,
        annot=annot_matrix,  
        fmt='',  
        cmap='YlGnBu',
        linewidths=0.8,
        linecolor='white',
        norm=colors.LogNorm(
            vmin=1, vmax=matriz_per_capita.max().max()
        ),  
        cbar_kws={'label': 'R$ / Habitante (Média Anual)'},
    )

for text in ax.texts:
    if text.get_text() == '0,00':
        text.set_color('black')  
        text.set_weight('bold')

plt.title(
    'Gasto Médio Per Capita em Saúde por Subfunção com As Despesas Pagas (2020–2025)',
    fontsize=14,
    pad=15,
    weight='bold',
)
plt.xlabel('Município', fontsize=11, labelpad=10, weight='bold')
plt.ylabel('Subfunção de Saúde', fontsize=11, labelpad=10, weight='bold')
plt.yticks(rotation=0)
plt.tight_layout()
plt.show()