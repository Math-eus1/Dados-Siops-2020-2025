import pandas as pd
import openpyxl as opxl

#----------------------------------------------------------------------------------
#2025

ind2025 = pd.read_csv("SIOPS – Despesas por Fonte, Subfunção, Natureza, Municipais, 2025, 6º Bimestre_202607211532.csv", sep=";" ,encoding="utf-8")
pd.set_option("display.max_columns", None)

municipios = ['Crato', 'Juazeiro do Norte', 'Barbalha']

df_objetivo = ind2025[ind2025['Município'].isin(municipios)]

#df_objetivo.to_excel("siops_2025_formatado.xlsx", sheet_name="Tabela_siops_2026", index=False)

#----------------------------------------------------------------------------------
#----------------------------------------------------------------------------------
#2024

ind2024 = pd.read_csv("SIOPS – Despesas por Fonte, Subfunção, Natureza, Municipais, 2024, 6º Bimestre_202607211525.csv", sep=";" ,encoding="utf-8")
pd.set_option("display.max_columns", None)

municipios = ['Crato', 'Juazeiro do Norte', 'Barbalha']

df_objetivo = ind2024[ind2024['Município'].isin(municipios)]

df_objetivo.to_excel("siops_2024_formatado.xlsx", sheet_name="Tabela_siops_2024", index=False)

#----------------------------------------------------------------------------------
#----------------------------------------------------------------------------------
#2023

ind2023 = pd.read_csv("SIOPS – Despesas por Fonte, Subfunção, Natureza, Municipais, 2023, 6º Bimestre_202607211519.csv", sep=";" ,encoding="utf-8")
pd.set_option("display.max_columns", None)

municipios = ['Crato', 'Juazeiro do Norte', 'Barbalha']

df_objetivo = ind2023[ind2023['Município'].isin(municipios)]

df_objetivo.to_excel("siops_2023_formatado.xlsx", sheet_name="Tabela_siops_2023", index=False)

#----------------------------------------------------------------------------------
#----------------------------------------------------------------------------------
#2022

ind2022 = pd.read_csv("SIOPS – Despesas por Fonte, Subfunção, Natureza, Municipais, 2022, 6º Bimestre_202607211513.csv", sep=";" ,encoding="utf-8")
pd.set_option("display.max_columns", None)

municipios = ['Crato', 'Juazeiro do Norte', 'Barbalha']

df_objetivo = ind2022[ind2022['Município'].isin(municipios)]

df_objetivo.to_excel("siops_2022_formatado.xlsx", sheet_name="Tabela_siops_2022", index=False)

#----------------------------------------------------------------------------------
#----------------------------------------------------------------------------------
#2021

ind2021 = pd.read_csv("SIOPS – Despesas por Fonte, Subfunção, Natureza, Municipais, 2021, 6º Bimestre_202607211507.csv", sep=";" ,encoding="utf-8")
pd.set_option("display.max_columns", None)

municipios = ['Crato', 'Juazeiro do Norte', 'Barbalha']

df_objetivo = ind2021[ind2021['Município'].isin(municipios)]

df_objetivo.to_excel("siops_2021_formatado.xlsx", sheet_name="Tabela_siops_2021", index=False)

#----------------------------------------------------------------------------------
#----------------------------------------------------------------------------------
#2020

ind2020 = pd.read_csv("SIOPS – Despesas por Fonte, Subfunção, Natureza, Municipais, 2020, 6º Bimestre_202607211501.csv", sep=";" ,encoding="utf-8")
pd.set_option("display.max_columns", None)

municipios = ['Crato', 'Juazeiro do Norte', 'Barbalha']

df_objetivo = ind2020[ind2020['Município'].isin(municipios)]

df_objetivo.to_excel("siops_2020_formatado.xlsx", sheet_name="Tabela_siops_2020", index=False)

#----------------------------------------------------------------------------------

