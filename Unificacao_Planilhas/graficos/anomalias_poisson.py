import pandas as pd
import numpy as np
import scipy as sc
import scipy.stats as st
import seaborn as sns
import matplotlib.pyplot as plt
        
ALPHA = 0.05            
LIMITE_CAUDA = ALPHA / 2  
MIN_ANOS = 3  

df = pd.read_excel("Unificacao_Planilhas/Planilha_Siops_CraJuBar_unificada_2020_2025.xlsx")

def nivel_codigo(codigo):
    nivel = 0
    for i, segmento in enumerate(str(codigo).split(".")):
        if set(segmento) != {"0"}:
            nivel = i + 1
    return nivel

df["Nivel"] = df["Codigo"].map(nivel_codigo)
base = df[df["Nivel"] == 4]

DE = base[base['Fase'] == 'Despesas Empenhadas']
DP = base[base['Fase'] == 'Despesas Pagas']

columns_target_DE = DE.groupby(['Ano', 'Município'])['Valor'].mean()
columns_target_DP = DP.groupby(['Ano', 'Município'])['Valor'].mean()

columns_count_DE = DE.groupby(['Ano', 'Município'])['Valor'].count()
columns_count_DP = DP.groupby(['Ano', 'Município'])['Valor'].count()

print("######################################")
print("Media de Despesas Empenhadas:")
print(f"{columns_target_DE}")
print("*" * 50)
print("Media de Despesas pagas")
print(f"{columns_target_DP}\n")
print("######################################")

print("######################################")
print("Numero de registros de Despesas Empenhadas:")
print(columns_count_DE)
print("*" * 50)
print("Numero de registros de Despesas pagas")
print(f"{columns_count_DP}\n")
print("######################################")

series_DE = DE.groupby(['Ano', 'Município'])['Valor'].apply(list)
series_DP = DP.groupby(['Ano', 'Município'])['Valor'].apply(list)

dict_DE = series_DE.to_dict()
dict_DP = series_DP.to_dict()

def limits_per_city(df_fase, fator=1.5):
    limits = {}
    for mun, g in df_fase.groupby("Município"):
        logv = np.log10(g.loc[g["Valor"] > 1, "Valor"])
        q1, q3 = logv.quantile(0.25), logv.quantile(0.75)
        iqr = q3 - q1
        limits[mun] = (10 ** (q1 - fator * iqr), 10 ** (q3 + fator * iqr))
    return limits


limits_DE = limits_per_city(DE)
limits_DP = limits_per_city(DP)

outliers_DE = []
outliers_DP = []

k_DE = {key: 0 for key in dict_DE}
k_DP = {key: 0 for key in dict_DP}

for (ano, mun), values in dict_DE.items():
    lower_limit_DE, upper_limit_DE = limits_DE[mun]
    for v in values:
        if v > 1 and (v < lower_limit_DE or v > upper_limit_DE):
            outliers_DE.append((ano, mun, v))
            k_DE[(ano, mun)] += 1

for (ano, mun), values in dict_DP.items():
    lower_limit_DP, upper_limit_DP = limits_DP[mun]
    for v in values:
        if v > 1 and (v < lower_limit_DP or v > upper_limit_DP):
            outliers_DP.append((ano, mun, v))
            k_DP[(ano, mun)] += 1

counter_outliers_DE = len(outliers_DE)
counter_outliers_DP = len(outliers_DP)

print(f"Número de outliers de Despesas empenhadas: {counter_outliers_DE}\n")
print(f"Número de outliers de Despesas pagas: {counter_outliers_DP}\n")

n_DE = columns_count_DE.to_dict()
n_DP = columns_count_DP.to_dict()

def poisson_diagnostic(k_dict, n_dict):
    results = []
    cities = sorted({mun for (ano, mun) in k_dict})

    for mun in cities:
        years = sorted(ano for (ano, m) in k_dict if m == mun)
        if len(years) < MIN_ANOS:
            continue

        for ano in years:
            outros = [a for a in years if a != ano]
            k_outros = sum(k_dict[(a, mun)] for a in outros)
            n_outros = sum(n_dict[(a, mun)] for a in outros)
            taxa = k_outros / n_outros

            k = k_dict[(ano, mun)]
            n = n_dict[(ano, mun)]
            lam = max(taxa * n, 1e-9)  

            p_sup = st.poisson.sf(k - 1, lam)
            p_inf = st.poisson.cdf(k, lam)

            if p_sup < LIMITE_CAUDA:
                status = "Excesso de anomalias"
            elif p_inf < LIMITE_CAUDA:
                status = "Escassez de anomalias"
            else:
                status = "Dentro do padrão"

            results.append(
                {
                    "Município": mun,
                    "Ano": ano,
                    "n": n,
                    "k": k,
                    "lambda": lam,
                    "p_sup": p_sup,
                    "p_inf": p_inf,
                    "p_min": min(p_sup, p_inf),
                    "status": status,
                }
            )
    return pd.DataFrame(results)


def dispersion_index(results):
    lines = []
    for mun, g in results[results["lambda"] > 1e-6].groupby("Município"):
        estat = (((g["k"] - g["lambda"]) ** 2) / g["lambda"]).sum()
        gl = len(g) - 1
        lines.append(
            {
                "Município": mun,
                "anos": len(g),
                "indice_dispersao": estat / gl,
                "p_valor_aprox": st.chi2.sf(estat, gl),
            }
        )
    return pd.DataFrame(lines)


result_DE = poisson_diagnostic(k_DE, n_DE)
result_DP = poisson_diagnostic(k_DP, n_DP)

for title, results in [("Despesas Empenhadas", result_DE), ("Despesas Pagas", result_DP)]:
    print("######################################")
    print(f"Diagnóstico de Poisson - {title} (cauda de {LIMITE_CAUDA:.1%} em cada lado)")
    print(
        results[["Município", "Ano", "n", "k", "lambda", "p_sup", "p_inf", "status"]]
        .to_string(index=False, float_format=lambda x: f"{x:.4f}")
    )
    print("\nÍndice de dispersão (Poisson ~ 1):")
    print(dispersion_index(results).to_string(index=False, float_format=lambda x: f"{x:.2f}"))
    print("######################################\n")

sum_DE = DE.groupby(['Ano', 'Município'])['Valor'].sum()
sum_DP = DP.groupby(['Ano', 'Município'])['Valor'].sum()

execution = pd.DataFrame(
    {
        "Empenhado": sum_DE,
        "Pago": sum_DP,
        "Taxa_Execucao_%": 100 * sum_DP / sum_DE,
    }
)

print("######################################")
print("Taxa de execução (Despesas Pagas / Despesas Empenhadas):")
print(execution.to_string(float_format=lambda x: f"{x:,.2f}"))
print("######################################\n")

#GRAFICOS A SEGUIR, GALERA, CLAUDE FEZ A BOA AQUI PORQUE TAVA COMPLICADO

sns.set_theme(style="whitegrid")
CORES_STATUS = {"dentro do padrão": "#4c72b0", "excesso de anomalias": "#c0392b", "escassez de anomalias": "#e69f00"}

fig, axes = plt.subplots(2, 3, figsize=(15, 8), sharex=True)
for line, (title, results) in enumerate(
    [("Despesas Empenhadas", result_DE), ("Despesas Pagas", result_DP)]
):
    cities = sorted(results["Município"].unique())
    for col, mun in enumerate(cities):
        ax = axes[line, col]
        d = results[results["Município"] == mun]
        anos = d["Ano"].astype(str)
        ax.bar(anos, d["k"], color=[CORES_STATUS[s] for s in d["status"]])
        ax.plot(anos, d["lambda"], color="black", marker="o", label="λ esperado")
        ax.set_title(f"{title} | {mun}")
        ax.set_ylabel("Anomalias (k)" if col == 0 else "")
        ax.yaxis.get_major_locator().set_params(integer=True) 
        if line == 0 and col == 0:
            ax.legend(loc="upper left")
fig.suptitle("Anomalias observadas (barras; cor indica o diagnóstico) e λ esperado (line)", y=1.0)
fig.tight_layout()
fig.savefig("grafico_anomalias_poisson.png", dpi=150, bbox_inches="tight")

map = pd.concat(
    [
        result_DE.assign(Serie=lambda d: d["Município"] + " | Empenhadas"),
        result_DP.assign(Serie=lambda d: d["Município"] + " | Pagas"),
    ]
).pivot(index="Serie", columns="Ano", values="p_min")

plt.figure(figsize=(8, 5))
sns.heatmap(map, annot=True, fmt=".3f", cmap="Reds_r", vmin=0, vmax=0.5,
            cbar_kws={"label": "menor probabilidade de cauda"})
plt.title(f"Probabilidade de Poisson (valores < {LIMITE_CAUDA:.3f} indicam ruptura)")
plt.tight_layout()
plt.savefig("grafico_probabilidades_poisson.png", dpi=150)

# 7.3 - Taxa de execucao por municipio
plt.figure(figsize=(8, 4.5))
dados_exec = execution.reset_index()
sns.lineplot(data=dados_exec, x="Ano", y="Taxa_Execucao_%", hue="Município", marker="o")
plt.title("Taxa de execução (Despesas Pagas / Despesas Empenhadas)")
plt.ylabel("%")
plt.tight_layout()
plt.savefig("grafico_taxa_execucao.png", dpi=150)

plt.show()