import os
import matplotlib

matplotlib.use('TkAgg')
from adjustText import adjust_text
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

caminho_planilha = os.path.join(
    os.path.dirname(__file__),
    '..',
    'Planilha_Siops_CraJuBar_unificada_2020_2025.xlsx',
)
df = pd.read_excel(caminho_planilha)


df['Fase'] = df['Fase'].replace({
    'Despesas Orçadas': 'Dotação Inicial',
    'Despesas Atualizadas': 'Dotação Atualizada',
})

estagios_desejados = [
    'Dotação Atualizada',
    'Despesas Empenhadas',
    'Despesas Liquidadas',
    'Despesas Pagas',
]

#Filtro de Subfunções
df_filtrado = df[
    df['Subfuncao'].str.contains('Subfunção', na=False)
    & ~df['Subfuncao'].str.contains('Total|Demais', case=False, na=False)
].copy()

df_estagios = df_filtrado[df_filtrado['Fase'].isin(estagios_desejados)].copy()

df_estagios_ano = (
    df_estagios.groupby(['Município', 'Ano', 'Fase'], observed=True)['Valor']
    .sum()
    .reset_index()
)

df_estagios_ano['Valor_Milhoes'] = df_estagios_ano['Valor'] / 1e6

df_estagios_ano['Fase'] = pd.Categorical(
    df_estagios_ano['Fase'], categories=estagios_desejados, ordered=True
)
df_estagios_ano = df_estagios_ano.sort_values(['Município', 'Ano', 'Fase'])

#Nota Metodológica 
nota_fontes = (
    'Nota Metodológica: O gráfico apresenta a evolução dos estágios do ciclo orçamentário (Dotação Atualizada,\n'
    'Despesas Empenhadas, Liquidadas e Pagas), considerando o montante consolidado de todas as fontes de financiamento da Saúde:\n'
    '• Receitas de Impostos e Transferências de Impostos: Recursos Próprios (constitucionais - mínimo de 15%).\n'
    '• Transferência Fundo a Fundo do SUS: Recursos provenientes do Governo Federal e do Governo Estadual.\n'
    '• Outros Recursos Vinculados / Convênios / LC 173: Aportes e transferências de convênios, contratos de repasse e auxílios extraordinários (ex: combate à COVID-19).\n'
    '• Recursos Ordinários / Royalties / Operações de Crédito: Fontes complementares e recursos do pré-sal vinculados à Saúde.'
)

#Geração dos Gráficos
sns.set_theme(style='whitegrid')
municipios = df_estagios_ano['Município'].unique()

for municipio in municipios:
    df_muni = df_estagios_ano[df_estagios_ano['Município'] == municipio]

    fig, ax = plt.subplots(figsize=(13, 8.5))

    sns.lineplot(
        data=df_muni,
        x='Ano',
        y='Valor_Milhoes',
        hue='Fase',
        marker='o',
        linewidth=2.5,
        markersize=8,
        palette='Blues_d',
        ax=ax,
    )

    texts = []
    for _, row in df_muni.iterrows():
        texto_formatado = f'R$ {row["Valor_Milhoes"]:,.1f} M'.replace(
            ',', 'X'
        ).replace('.', ',').replace('X', '.')
        t = ax.text(
            row['Ano'],
            row['Valor_Milhoes'],
            texto_formatado,
            fontsize=8.5,
            weight='bold',
        )
        texts.append(t)

    adjust_text(
        texts,
        ax=ax,
        arrowprops=dict(arrowstyle='-', color='gray', lw=0.6),
        expand_text=(1.2, 1.4),
        force_text=(0.5, 0.8),
    )

    ax.set_title(
        f'Evolução da Execução Orçamentária em Saúde — {municipio} (2020–2025)',
        fontsize=13,
        pad=15,
        weight='bold',
    )
    ax.set_xlabel('Ano', fontsize=11, labelpad=10, weight='bold')
    ax.set_ylabel(
        'Valor Acumulado de Fontes (Milhões de R$)',
        fontsize=11,
        labelpad=10,
        weight='bold',
    )
    ax.set_xticks([2020, 2021, 2022, 2023, 2024, 2025])

    ax.set_ylim(
        df_muni['Valor_Milhoes'].min() * 0.85,
        df_muni['Valor_Milhoes'].max() * 1.15,
    )

    ax.legend(
        title='Estágio Orçamentário',
        loc='upper left',
        bbox_to_anchor=(1.01, 1),
        frameon=True,
    )

    fig.subplots_adjust(bottom=0.22, right=0.82, top=0.93, left=0.08)

    fig.text(
        0.08,
        0.02,
        nota_fontes,
        ha='left',
        va='bottom',
        fontsize=9,
        style='italic',
        bbox=dict(
            boxstyle='round,pad=0.6',
            facecolor='#F8F9FA',
            alpha=0.95,
            edgecolor='#BDC3C7',
        ),
    )

    plt.show()