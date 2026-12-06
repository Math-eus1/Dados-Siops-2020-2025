import pandas as pd
import numpy as np
import scipy.stats as stats
import matplotlib.pyplot as plt
from pathlib import Path

caminho_arquivo = Path(__file__).resolve().parent.parent / "Planilha_Siops_CraJuBar_unificada_2020_2025.xlsx"
df = pd.read_excel(caminho_arquivo)
fases_alvo = ["Despesas Empenhadas","Despesas Pagas"]

df_analise = df[(df['Valor'] > 0) & (df['Fase'].isin(fases_alvo))].copy()

#Cálculo do Log-Normal por Município e Fase
df_analise['Log_Valor'] = np.log(df_analise['Valor'])
df_analise['Media_Log'] = df_analise.groupby(['Município','Fase'])['Log_Valor'].transform('mean')
df_analise['Desvio_Padrao_Log'] = df_analise.groupby(['Município', 'Fase'])['Log_Valor'].transform('std')
df_analise['Z_Score'] = (df_analise['Log_Valor'] - df_analise['Media_Log']) / df_analise['Desvio_Padrao_Log']

#Limiares Empíricos via Quartis Anuais
agrupamento = df_analise.groupby(['Município','Fase','Ano'])['Log_Valor']
status_anuais = pd.DataFrame({
    'Q1': agrupamento.quantile(0.25),
    'Q3': agrupamento.quantile(0.75)

}).reset_index()

status_anuais['IQR'] = status_anuais['Q3'] - status_anuais['Q1']
status_anuais['Lim_Sup_Anual'] = status_anuais['Q3'] + 1.5 * status_anuais['IQR']
status_anuais['Lim_Inf_Anual'] = status_anuais['Q1'] - 1.5 * status_anuais['IQR']

media_dos_limites = (status_anuais.groupby(['Município', 'Fase'])[['Lim_Sup_Anual', 'Lim_Inf_Anual']]
                     .mean()
                     .rename(columns={
                         'Lim_Sup_Anual': 'Media_Lim_Sup',
                         'Lim_Inf_Anual': 'Media_Lim_Inf'
                     })
                     .reset_index()
)

#Definição do Limiar superior e inferior pelo Z-Score
df_analise = pd.merge(df_analise, media_dos_limites, on=['Município', 'Fase'])
df_analise['Z_Corte_Sup'] = (df_analise['Media_Lim_Sup'] - df_analise['Media_Log']) / df_analise['Desvio_Padrao_Log']
df_analise['Z_Corte_Inf'] = (df_analise['Media_Lim_Inf'] - df_analise['Media_Log']) / df_analise['Desvio_Padrao_Log']

df_analise['Anomalias'] = np.where(
    (df_analise['Z_Score'] >= df_analise['Z_Corte_Sup']) | (df_analise['Z_Score'] <= df_analise['Z_Corte_Inf']),
    1,
    0
)

# 1. Resumo dos Limiares Empíricos e Contagem de Anomalias por Grupo
resumo_limiares = (
    df_analise.groupby(['Município', 'Fase'])
    .agg(
        Z_Corte_Inf=('Z_Corte_Inf', 'first'),
        Z_Corte_Sup=('Z_Corte_Sup', 'first'),
        Total_Lancamentos=('Anomalias', 'count'),
        Qtd_Anomalias=('Anomalias', 'sum')
    )
    .reset_index()
)
print("=== RESUMO DOS LIMIARES EMPÍRICOS E ANOMALIAS (ETAPA 1) ===")
print(resumo_limiares.to_string(index=False))

# Listar os registros classificados como Anomalia
anomalias_detectadas = df_analise[df_analise['Anomalias'] == 1]
print("\n=== REGISTROS FLAGRADO COMO ANOMALIA ===")
print(anomalias_detectadas[['Município', 'Ano', 'Fase', 'Valor', 'Z_Score', 'Z_Corte_Inf', 'Z_Corte_Sup']].to_string(index=False))

# Painel Visual: Distribuição dos Resíduos (Z-Score) vs Curva Normal e Cortes Empíricos
municipios = sorted(df_analise['Município'].unique())
fig, axes = plt.subplots(len(municipios), len(fases_alvo), figsize=(14, 12), sharex=True)

x_norm = np.linspace(-4, 4, 300)
y_norm = stats.norm.pdf(x_norm, 0, 1)

for i, mun in enumerate(municipios):
    for j, fase in enumerate(fases_alvo):
        ax = axes[i, j]
        subset = df_analise[(df_analise['Município'] == mun) & (df_analise['Fase'] == fase)]
        
        if subset.empty:
            continue
            
        z_inf = subset['Z_Corte_Inf'].iloc[0]
        z_sup = subset['Z_Corte_Sup'].iloc[0]
        
        # Histograma empírico
        ax.hist(subset['Z_Score'], bins=15, density=True, alpha=0.6, color='#2b5c8f', edgecolor='black', label='Dados (Z-Score)')
        # Curva Normal Teórica N(0,1)
        ax.plot(x_norm, y_norm, 'k-', lw=2, label='Normal Padrão N(0,1)')
        ax.axvline(z_inf, color='#d9534f', linestyle='--', lw=1.8, label=f'Corte Inf ({z_inf:.2f})')
        ax.axvline(z_sup, color='#d9534f', linestyle='--', lw=1.8, label=f'Corte Sup ({z_sup:.2f})')
        
        ax.set_title(f"{mun} — {fase}", fontsize=11, fontweight='bold')
        ax.set_ylabel("Densidade")
        if i == len(municipios) - 1:
            ax.set_xlabel("Z-Score Padronizado")
        ax.legend(loc='upper right', fontsize=8)
        ax.grid(alpha=0.25)

plt.suptitle("Distribuição Log-Normal Padronizada dos Gastos Públicos em Saúde e Limiares Empíricos de Anomalia no CraJuBar (2020–2025)", fontsize=13, fontweight='bold', y=0.995)
plt.tight_layout()
plt.savefig("Painel_Etapa1_LogNormal_CraJuBar.png", dpi=300)
plt.show()


