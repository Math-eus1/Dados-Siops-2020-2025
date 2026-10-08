import os
import matplotlib
matplotlib.use('TkAgg')

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

caminho_planilha = os.path.dirname(os.path.abspath(__file__))

caminho_arquivo = os.path.join(
    caminho_planilha,
    '..',
    'Planilha_Siops_CraJuBar_unificada_2020_2025.xlsx'
)

caminho_arquivo = os.path.abspath(caminho_arquivo)

print("Arquivo que será lido:")
print(caminho_arquivo)

if not os.path.exists(caminho_arquivo):
    raise FileNotFoundError(
        f"\nA planilha não foi encontrada em:\n{caminho_arquivo}"
    )

df = pd.read_excel(caminho_arquivo)

df.columns = df.columns.str.strip()

print("\nColunas encontradas:")
print(df.columns.tolist())

df = df.rename(columns={
    'Municipio': 'Município',
    'Município ': 'Município',
    'Subfunção': 'Subfuncao',
    'Subfunção ': 'Subfuncao'
})


# Verificação das colunas necessárias
colunas_necessarias = [
    'Ano',
    'Município',
    'Subfuncao',
    'Fase',
    'Valor'
]

for coluna in colunas_necessarias:
    if coluna not in df.columns:

        raise KeyError(
            f"A coluna '{coluna}' não foi encontrada.\n"
            f"Colunas disponíveis: {df.columns.tolist()}"
        )

df['Fase'] = df['Fase'].replace({
    'Despesas Orçadas': 'Dotação Inicial',
    'Despesas Atualizadas': 'Dotação Atualizada'
})

df_filtrado = df[
    df['Subfuncao'].str.contains(
        'Subfunção',
        case=False,
        na=False
    )
    &
    ~df['Subfuncao'].str.contains(
        'Total|Demais',
        case=False,
        na=False
    )
].copy()

fases_interesse = [
    'Dotação Atualizada',
    'Despesas Empenhadas',
    'Despesas Liquidadas',
    'Despesas Pagas'
]

df_filtrado = df_filtrado[
    df_filtrado['Fase'].isin(fases_interesse)
].copy()

df_filtrado['Valor'] = pd.to_numeric(
    df_filtrado['Valor'],
    errors='coerce'
)

df_filtrado = df_filtrado.dropna(
    subset=['Valor', 'Município']
).copy()

# Q1 — Primeiro Quartil
df_filtrado['Q1'] = (
    df_filtrado
    .groupby('Município')['Valor']
    .transform(
        lambda x: x.quantile(0.25)
    )
)


# Q2 — Mediana
df_filtrado['Mediana'] = (
    df_filtrado
    .groupby('Município')['Valor']
    .transform(
        lambda x: x.quantile(0.50)
    )
)


# Q3 — Terceiro Quartil
df_filtrado['Q3'] = (
    df_filtrado
    .groupby('Município')['Valor']
    .transform(
        lambda x: x.quantile(0.75)
    )
)


# IQR = Q3 - Q1
df_filtrado['IQR'] = (
    df_filtrado['Q3']
    -
    df_filtrado['Q1']
)

df_filtrado['Limite_Inferior'] = (
    df_filtrado['Q1']
    -
    1.5 * df_filtrado['IQR']
)

df_filtrado['Limite_Superior'] = (
    df_filtrado['Q3']
    +
    1.5 * df_filtrado['IQR']
)

df_filtrado['Outlier_IQR'] = (
    (df_filtrado['Valor'] < df_filtrado['Limite_Inferior'])
    |
    (df_filtrado['Valor'] > df_filtrado['Limite_Superior'])
)

resumo_iqr = (
    df_filtrado
    .groupby('Município')
    .agg(
        Q1=('Q1', 'first'),
        Mediana=('Mediana', 'first'),
        Q3=('Q3', 'first'),
        IQR=('IQR', 'first'),
        Limite_Inferior=('Limite_Inferior', 'first'),
        Limite_Superior=('Limite_Superior', 'first'),
        Total_Registros=('Valor', 'count'),
        Total_Outliers=('Outlier_IQR', 'sum')
    )
    .reset_index()
)

resumo_iqr['Percentual_Outliers'] = (
    resumo_iqr['Total_Outliers']
    /
    resumo_iqr['Total_Registros']
    *
    100
)

def formatar_reais(valor):

    if valor >= 1_000_000_000:

        return f"R$ {valor / 1_000_000_000:.2f} bi"

    elif valor >= 1_000_000:

        return f"R$ {valor / 1_000_000:.2f} mi"

    elif valor >= 1_000:

        return f"R$ {valor / 1_000:.2f} mil"

    else:

        return f"R$ {valor:.2f}"

print("\n")
print("=" * 90)
print("RESUMO ESTATÍSTICO — IQR POR MUNICÍPIO")
print("=" * 90)

print(
    resumo_iqr.to_string(
        index=False
    )
)

outliers = df_filtrado[
    df_filtrado['Outlier_IQR']
].copy()


print("\n")
print("=" * 90)
print("REGISTROS CLASSIFICADOS COMO OUTLIERS PELO IQR")
print("=" * 90)

if len(outliers) == 0:

    print("Nenhum outlier identificado.")

else:

    colunas_outliers = [
        'Ano',
        'Município',
        'Subfuncao',
        'Fase',
        'Valor',
        'Q1',
        'Mediana',
        'Q3',
        'IQR',
        'Limite_Inferior',
        'Limite_Superior'
    ]

    print(
        outliers[
            colunas_outliers
        ].to_string(
            index=False
        )
    )

fig, ax = plt.subplots(
    figsize=(15, 9)
)

# Boxplot
sns.boxplot(
    data=df_filtrado,
    x='Município',
    y='Valor',
    hue='Município',
    legend=False,
    ax=ax
)


# Escala logarítmica
ax.set_yscale('log')

maior_valor = df_filtrado['Valor'].max()

# Define o limite superior do gráfico
limite_superior_grafico = maior_valor * 8

ax.set_ylim(
    bottom=max(df_filtrado['Valor'].min() * 0.5, 0.001),
    top=limite_superior_grafico
)

for posicao, municipio in enumerate(resumo_iqr['Município']):

    dados = resumo_iqr[
        resumo_iqr['Município'] == municipio
    ].iloc[0]

    q1 = dados['Q1']
    mediana = dados['Mediana']
    q3 = dados['Q3']
    iqr = dados['IQR']
    lim_inf = max(0, dados['Limite_Inferior'])  # Ajusta limites negativos para R$ 0,00
    lim_sup = dados['Limite_Superior']
    percentual_outliers = dados['Percentual_Outliers']

    y_texto = q3 * 2.2

    # Evita que o texto ultrapasse o limite superior
    if y_texto > limite_superior_grafico / 1.5:

        y_texto = limite_superior_grafico / 1.5

    texto = (
        f"Q1: {formatar_reais(q1)}\n"
        f"Mediana: {formatar_reais(mediana)}\n"
        f"Q3: {formatar_reais(q3)}\n"
        f"IQR: {formatar_reais(iqr)}\n"
        f"Lim. Inf: {formatar_reais(lim_inf)}\n"
        f"Lim. Sup: {formatar_reais(lim_sup)}\n"
        f"Outliers: {percentual_outliers:.2f}%"
    )

    ax.text(
        posicao,
        y_texto,
        texto,
        ha='center',
        va='bottom',
        fontsize=8.5,
        bbox=dict(
            boxstyle='round,pad=0.5',
            facecolor='white',
            edgecolor='gray',
            alpha=0.9
        )
    )

ax.set_title(
    'Distribuição dos Valores Orçamentários por Município(BoxPlot) — CraJuBar (2020–2025)',
    fontsize=14,
    pad=20,
    weight='bold'
)

ax.set_xlabel(
    'Município',
    fontsize=11,
    weight='bold'
)

ax.set_ylabel(
    'Valor Financeiro (R$) — Escala Logarítmica',
    fontsize=11,
    weight='bold'
)

ax.grid(
    axis='y',
    linestyle='--',
    alpha=0.3
)

plt.tight_layout()
plt.show()