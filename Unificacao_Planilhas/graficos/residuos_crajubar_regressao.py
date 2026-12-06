import pandas as pd
import numpy as np
import scipy.stats as stats
import statsmodels.formula.api as smf
import matplotlib.pyplot as plt
from pathlib import Path

caminho_arquivo = Path(__file__).resolve().parent.parent / "Planilha_Siops_CraJuBar_unificada_2020_2025.xlsx"
df = pd.read_excel(caminho_arquivo)

fases_alvo = ["Despesas Empenhadas", "Despesas Pagas"]
df_reg = df[(df['Valor'] > 0) & (df['Fase'].isin(fases_alvo))].copy()

# 2. Transformação Logarítmica e Identificador Único da Rubrica Contábil
df_reg['Log_Valor'] = np.log(df_reg['Valor'])
df_reg['Rubrica_ID'] = (
    df_reg['Codigo'].astype(str) + "_" + 
    df_reg['Subfuncao'].astype(str) + "_" + 
    df_reg['Fonte'].astype(str)
)

# Estimação da Regressão Log-Linear por Município e Fase
# Controla a tendência temporal (Ano) e o efeito fixo de cada rubrica
resultados_grupos = []

for (mun, fase), grupo in df_reg.groupby(['Município', 'Fase']):
    grupo = grupo.copy()
    
    # Ajusta OLS: Log_Valor ~ Ano + Efeito Fixo da Rubrica
    modelo = smf.ols('Log_Valor ~ Ano + C(Rubrica_ID)', data=grupo).fit()
    
    # Extrai os resíduos brutos e os padroniza (Z-Score dos resíduos)
    grupo['Residuo_Reg'] = modelo.resid
    grupo['Z_Residuo'] = (grupo['Residuo_Reg'] - grupo['Residuo_Reg'].mean()) / grupo['Residuo_Reg'].std()
    grupo['R2_Modelo'] = modelo.rsquared
    grupo['Taxa_Cresc_Anual_%'] = (np.exp(modelo.params['Ano']) - 1) * 100
    
    resultados_grupos.append(grupo)

df_reg = pd.concat(resultados_grupos, ignore_index=True)

# Limiares Empíricos via Quartis Anuais aplicados sobre o Z_Residuo
agrupamento = df_reg.groupby(['Município', 'Fase', 'Ano'])['Z_Residuo']
status_anuais = pd.DataFrame({
    'Q1': agrupamento.quantile(0.25),
    'Q3': agrupamento.quantile(0.75)
}).reset_index()

status_anuais['IQR'] = status_anuais['Q3'] - status_anuais['Q1']
status_anuais['Z_Corte_Sup_Anual'] = status_anuais['Q3'] + 1.5 * status_anuais['IQR']
status_anuais['Z_Corte_Inf_Anual'] = status_anuais['Q1'] - 1.5 * status_anuais['IQR']

media_cortes = (
    status_anuais.groupby(['Município', 'Fase'])[['Z_Corte_Sup_Anual', 'Z_Corte_Inf_Anual']]
    .mean()
    .rename(columns={
        'Z_Corte_Sup_Anual': 'Z_Corte_Sup',
        'Z_Corte_Inf_Anual': 'Z_Corte_Inf'
    })
    .reset_index()
)

# Classificação Binária das Anomalias (0 = Normal, 1 = Anomalia)
df_reg = pd.merge(df_reg, media_cortes, on=['Município', 'Fase'])
df_reg['Anomalias_Reg'] = np.where(
    (df_reg['Z_Residuo'] >= df_reg['Z_Corte_Sup']) | (df_reg['Z_Residuo'] <= df_reg['Z_Corte_Inf']),
    1,
    0
)

resumo_reg = (
    df_reg.groupby(['Município', 'Fase'])
    .agg(
        R2=('R2_Modelo', 'first'),
        Cresc_Anual_Pct=('Taxa_Cresc_Anual_%', 'first'),
        Z_Corte_Inf=('Z_Corte_Inf', 'first'),
        Z_Corte_Sup=('Z_Corte_Sup', 'first'),
        Total_Registros=('Anomalias_Reg', 'count'),
        Qtd_Anomalias=('Anomalias_Reg', 'sum')
    )
    .reset_index()
)

print("=== RESUMO DA ABORDAGEM COM REGRESSÃO LOG-LINEAR ===")
print(resumo_reg.to_string(index=False))

print("\n=== CONTAGEM DE ANOMALIAS POR ANO (PREPARA ETAPA 2 - POISSON) ===")
tabela_anual = df_reg.pivot_table(
    index=['Município', 'Fase'], 
    columns='Ano', 
    values='Anomalias_Reg', 
    aggfunc='sum', 
    fill_value=0
)
print(tabela_anual)

municipios = sorted(df_reg['Município'].unique())

# GRÁFICO 1: Distribuição dos Resíduos da Regressão vs Normal Padrão
fig1, axes1 = plt.subplots(len(municipios), len(fases_alvo), figsize=(14, 12), sharex=True)

x_norm = np.linspace(-4, 4, 300)
y_norm = stats.norm.pdf(x_norm, 0, 1)

for i, mun in enumerate(municipios):
    for j, fase in enumerate(fases_alvo):
        ax = axes1[i, j]
        subset = df_reg[(df_reg['Município'] == mun) & (df_reg['Fase'] == fase)]
        
        z_inf = subset['Z_Corte_Inf'].iloc[0]
        z_sup = subset['Z_Corte_Sup'].iloc[0]
        r2 = subset['R2_Modelo'].iloc[0]
        
        ax.hist(subset['Z_Residuo'], bins=20, density=True, alpha=0.6, color='#2e7d32', edgecolor='black', label='Resíduos Regressão')
        ax.plot(x_norm, y_norm, 'k-', lw=2, label='Normal Padrão N(0,1)')
        ax.axvline(z_inf, color='#d9534f', linestyle='--', lw=1.8, label=f'Corte Inf ({z_inf:.2f})')
        ax.axvline(z_sup, color='#d9534f', linestyle='--', lw=1.8, label=f'Corte Sup ({z_sup:.2f})')
        
        ax.set_title(f"{mun} — {fase} (R² = {r2:.2f})", fontsize=11, fontweight='bold')
        ax.set_ylabel("Densidade")
        if i == len(municipios) - 1:
            ax.set_xlabel("Resíduo Padronizado da Regressão (Z)")
        ax.legend(loc='upper right', fontsize=8)
        ax.grid(alpha=0.25)

plt.suptitle("Distribuição dos Resíduos Log-Lineares e Limiares Empíricos — CraJuBar (2020–2025)", fontsize=13, fontweight='bold', y=0.995)
plt.tight_layout()
plt.savefig("Painel_Etapa1_Regressao_CraJuBar.png", dpi=300)

# GRÁFICO 2: Evolução Temporal das Anomalias por Exercício Financeiro (2020–2025)
fig2, axes2 = plt.subplots(len(municipios), len(fases_alvo), figsize=(15, 12), sharex=True, sharey=True)
np.random.seed(42)

for i, mun in enumerate(municipios):
    for j, fase in enumerate(fases_alvo):
        ax = axes2[i, j]
        subset = df_reg[(df_reg['Município'] == mun) & (df_reg['Fase'] == fase)].copy()
        
        z_inf = subset['Z_Corte_Inf'].iloc[0]
        z_sup = subset['Z_Corte_Sup'].iloc[0]
        r2 = subset['R2_Modelo'].iloc[0]
        
        normais = subset[subset['Anomalias_Reg'] == 0]
        anomalias = subset[subset['Anomalias_Reg'] == 1]
        
        jitter_norm = np.random.uniform(-0.18, 0.18, size=len(normais))
        jitter_anom = np.random.uniform(-0.18, 0.18, size=len(anomalias))
        
        ax.axhspan(z_inf, z_sup, color='#2e7d32', alpha=0.08, label='Zona de Normalidade')
        ax.axhline(0, color='black', linestyle=':', lw=1, alpha=0.6)
        ax.axhline(z_inf, color='#d9534f', linestyle='--', lw=1.5, label=f'Corte Inf ({z_inf:.2f})')
        ax.axhline(z_sup, color='#d9534f', linestyle='--', lw=1.5, label=f'Corte Sup ({z_sup:.2f})')
        
        ax.scatter(normais['Ano'] + jitter_norm, normais['Z_Residuo'], 
                   color='#6c757d', alpha=0.35, s=18, label='Execução Regular')
        ax.scatter(anomalias['Ano'] + jitter_anom, anomalias['Z_Residuo'], 
                   color='#d9534f', edgecolor='black', linewidth=0.5, alpha=0.85, s=36, 
                   label=f'Anomalias (n={len(anomalias)})')
        
        ax.set_title(f"{mun} — {fase} (R² = {r2:.2f})", fontsize=11, fontweight='bold')
        ax.set_xticks([2020, 2021, 2022, 2023, 2024, 2025])
        ax.set_ylabel("Resíduo Padronizado (Z)")
        if i == len(municipios) - 1:
            ax.set_xlabel("Exercício Financeiro (Ano)")
        ax.legend(loc='lower left', fontsize=8, framealpha=0.9)
        ax.grid(alpha=0.25)

plt.suptitle("Evolução Temporal dos Resíduos Log-Lineares e Anomalias Orçamentárias — CraJuBar (2020–2025)", 
             fontsize=13, fontweight='bold', y=0.995)
plt.tight_layout()
plt.savefig("Painel_Temporal_Anomalias_CraJuBar.png", dpi=300)

plt.show()