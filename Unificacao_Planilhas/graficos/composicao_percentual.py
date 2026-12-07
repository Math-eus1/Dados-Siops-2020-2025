import os
import matplotlib

matplotlib.use('TkAgg')
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

caminho_planilha = os.path.join(
    os.path.dirname(__file__),
    '..',
    'Planilha_Siops_CraJuBar_unificada_2020_2025.xlsx',
)
df = pd.read_excel(caminho_planilha)


def classificacao_fonte(fonte):
    fonte_str = str(fonte).strip()

    proprios = [
        'Receitas de Impostos e Transferencia de Impostos',
        'Recursos Ordinários - Fonte Livre',
    ]

    federal = [
        'Transferência Fundo a Fundo de Recursos do SUS Provenientes do Governo Federal',
        'Despesas Totais Transferências da União - inciso I do art. 5º da Lei Complementar 173 de 2020',
    ]

    estadual = [
        'Transferência Fundo a Fundo de Recursos do SUS Provenientes do Governo Estadual'
    ]

    if fonte_str in proprios:
        return 'Recursos Próprios (Municipal)'
    elif fonte_str in federal:
        return 'Repasses SUS (Federal)'
    elif fonte_str in estadual:
        return 'Repasses SUS (Estadual)'
    else:
        return 'Outros'


df['Categoria_Fonte'] = df['Fonte'].apply(classificacao_fonte)

estagio_alvo = 'Despesas Pagas'

df_filtrado = df[
    (df['Fase'] == estagio_alvo)
    & df['Subfuncao'].str.contains('Subfunção', na=False)
    & ~df['Subfuncao'].str.contains('Total|Demais', case=False, na=False)
].copy()

# Agrupamento por Município, Ano e Categoria da Fonte
df_agrupado = (
    df_filtrado.groupby(['Município', 'Ano', 'Categoria_Fonte'], observed=True)[
        'Valor'
    ]
    .sum()
    .reset_index()
)

# Cálculo das Proporções Percentuais (100%)
df_totais = (
    df_agrupado.groupby(['Município', 'Ano'])['Valor'].sum().reset_index()
)
df_agrupado = df_agrupado.merge(
    df_totais, on=['Município', 'Ano'], suffixes=('', '_Total')
)
df_agrupado['Percentual'] = (
    df_agrupado['Valor'] / df_agrupado['Valor_Total']
) * 100

cores = {
    'Recursos Próprios (Municipal)': '#1F4E78',  # Azul Escuro
    'Repasses SUS (Federal)': '#2E8B57',         # Verde
    'Repasses SUS (Estadual)': '#D9534F',        # Vermelho / Laranja
    'Outros': '#F0AD4E',                         # Amarelo / Laranja claro
}

# Nota Metodológica Detalhada
nota_fontes = (
    'Nota Metodológica: O gráfico avalia a dependência de financiamento da Saúde para a fase de '
    f'{estagio_alvo}.\n'
    '• Recursos Próprios (Municipal): Impostos e Transferências Constitucionais (mínimo de 15%) e Recursos Ordinários / Fonte Livre.\n'
    '• Repasses SUS (Federal): Transferências Fundo a Fundo da União e auxílios extraordinários (ex: LC 173 / COVID-19).\n'
    '• Repasses SUS (Estadual): Cofinanciamento do Governo do Estado (Fundo a Fundo).\n'
    '• Outros: Outros recursos vinculados, convênios/contratos de repasse, royalties do petróleo (pré-sal) e operações de crédito.'
)

# Geração dos Gráficos por Município
sns.set_theme(style='whitegrid')
municipios = df_agrupado['Município'].unique()

for municipio in municipios:
    df_muni = df_agrupado[df_agrupado['Município'] == municipio]

    pivot_df = df_muni.pivot(
        index='Ano', columns='Categoria_Fonte', values='Percentual'
    ).fillna(0)

    # Ordenação das colunas conforme o dicionário de cores
    ordem_cols = [c for c in cores.keys() if c in pivot_df.columns]
    pivot_df = pivot_df[ordem_cols]

    # Altura ajustada para 9 para dar espaço limpo entre legenda e nota metodológica
    fig, ax = plt.subplots(figsize=(12, 9))

    bottom = None
    for col in pivot_df.columns:
        ax.bar(
            pivot_df.index,
            pivot_df[col],
            bottom=bottom,
            label=col,
            color=cores.get(col, '#95A5A6'),
            width=0.55,
        )
        if bottom is None:
            bottom = pivot_df[col].copy()
        else:
            bottom += pivot_df[col]

    # Exibe fatias a partir de 0.1% com fundo escuro nas menores que 2.5%
    for year in pivot_df.index:
        cum_val = 0
        for col in pivot_df.columns:
            val = pivot_df.loc[year, col]

            if val >= 0.1:
                if val < 2.5:
                    ax.text(
                        year,
                        cum_val + val / 2,
                        f'{val:.1f}%',
                        ha='center',
                        va='center',
                        color='white',
                        weight='bold',
                        fontsize=7,
                        bbox=dict(
                            boxstyle='round,pad=0.15',
                            facecolor='black',
                            edgecolor='none',
                            alpha=0.75,
                        ),
                    )
                else:
                    ax.text(
                        year,
                        cum_val + val / 2,
                        f'{val:.1f}%',
                        ha='center',
                        va='center',
                        color='white',
                        weight='bold',
                        fontsize=8.5,
                    )
            cum_val += val

    ax.set_title(
        f'Composição e Dependência das Fontes de Financiamento da Saúde ({estagio_alvo})\n{municipio} (2020–2025)',
        fontsize=13,
        pad=15,
        weight='bold',
    )
    ax.set_xlabel('Ano', fontsize=11, labelpad=10, weight='bold')
    ax.set_ylabel(
        'Participação Relativa no Orçamento (%)',
        fontsize=11,
        labelpad=10,
        weight='bold',
    )
    ax.set_ylim(0, 108)
    ax.set_xticks([2020, 2021, 2022, 2023, 2024, 2025])

    # Legenda logo abaixo do rótulo "Ano"
    ax.legend(
        title='Origem dos Recursos',
        loc='upper center',
        bbox_to_anchor=(0.5, -0.10),
        ncol=2,
        frameon=True,
    )

    # Reserva 33% da margem inferior para acomodar legenda e nota sem sobreposição
    fig.subplots_adjust(bottom=0.33, right=0.95, top=0.90, left=0.08)

    # Nota metodológica bem abaixo da legenda
    fig.text(
        0.08,
        0.015,
        nota_fontes,
        ha='left',
        va='bottom',
        fontsize=8.5,
        style='italic',
        bbox=dict(
            boxstyle='round,pad=0.6',
            facecolor='#F8F9FA',
            alpha=0.95,
            edgecolor='#BDC3C7',
        ),
    )

    # Salva automaticamente cada gráfico
    nome_arquivo = f"Composicao_Fontes_{municipio.replace(' ', '_')}.png"
    plt.savefig(nome_arquivo, dpi=300, bbox_inches='tight', pad_inches=0.2)

    plt.show()
    plt.close(fig)