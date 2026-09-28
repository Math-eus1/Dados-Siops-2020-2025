import matplotlib
matplotlib.use('TkAgg')
import pandas as pd
import matplotlib.pyplot as plt

df = pd.read_excel('Unificacao_Planilhas/Planilha_Siops_CraJuBar_unificada_2020_2025.xlsx')
soma_valores_ano = df.groupby('Ano')['Valor'].sum().reset_index()
soma_valores_ano.plot(x='Ano', y='Valor', kind='bar', legend=False)
plt.title('Soma de Valores por Ano')
plt.ylabel('Soma Total')
plt.xticks(rotation=0)
plt.show()