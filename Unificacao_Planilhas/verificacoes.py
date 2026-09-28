import pandas as pd

df = pd.read_excel('Planilha_Siops_CraJuBar_unificada_2020_2025.xlsx')
celulas_vazias = df.isna().any()  #Conferencia geral se há celulas vazias no dataframe
print(celulas_vazias)