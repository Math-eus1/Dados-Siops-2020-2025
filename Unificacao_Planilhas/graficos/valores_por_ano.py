import matplotlib
matplotlib.use('TkAgg')
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

df = pd.read_excel('Unificacao_Planilhas/Planilha_Siops_CraJuBar_unificada_2020_2025.xlsx')

soma_valores_ano = df.groupby('Ano')['Valor'].sum().reset_index()

fig, ax = plt.subplots(figsize=(10, 6))
bars = ax.bar(soma_valores_ano['Ano'].astype(str), soma_valores_ano['Valor'], color='#1f77b4', width=0.5)

#Títulos e rótulos dos eixos
plt.title('Soma de Valores por Ano', fontsize=14, fontweight='bold', pad=15)
plt.xlabel('Ano', fontsize=11)
plt.ylabel('Soma Total (R$)', fontsize=11)

#Transforma 12.500.000.000 em "R$ 12,5 Bi"
ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, pos: f'R$ {x/1e9:.1f} Bi'))

#Adiciona o valor exato no topo de cada barra
for bar in bars:
    altura = bar.get_height()
    ax.annotate(f'R$ {altura/1e9:.2f} Bi',
                xy=(bar.get_x() + bar.get_width() / 2, altura),
                xytext=(0, 5),
                textcoords="offset points",
                ha='center', va='bottom', fontsize=10, fontweight='bold')

plt.xticks(rotation=0)
plt.tight_layout()
plt.show()