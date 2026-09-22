import glob
import os
from openpyxl.styles import Alignment
import pandas as pd

pasta_do_script = os.path.dirname(os.path.abspath(__file__))

caminho_pasta_planilhas = os.path.join(
    pasta_do_script, '..', 'SIOPS COM FORMATACAO'
)

arquivos = sorted(glob.glob(os.path.join(caminho_pasta_planilhas, '*.xlsx')))

# Leitura e tratativa individual para cada planilha
lista_planilhas = []
for arquivo in arquivos:
    df_temporario = pd.read_excel(arquivo, dtype=str)

    # Tratando a coluna 'Valor':
    if 'Valor' in df_temporario.columns:
        df_temporario['Valor'] = (
            df_temporario['Valor']
            .astype(str)
            .str.replace('R$', '', regex=False)
            .str.replace('.', '', regex=False)
            .str.replace(',', '.', regex=False)
            .str.strip()
            .astype(float)
        )

    lista_planilhas.append(df_temporario)

# Empilhando as planilhas em uma só
df_concreto = pd.concat(lista_planilhas, ignore_index=True)

df_concreto['Ano'] = df_concreto['Ano'].astype(int)

# Variáveis Qualitativas Nominais
colunas_categoria = [
    'Estado',
    'UF',
    'Município',
    'Fonte',
    'Subfuncao',
    'Descricao',
]

for col in colunas_categoria:
    if col in df_concreto.columns:
        df_concreto[col] = df_concreto[col].astype('category')

# Variável Qualitativa Ordinal
fases_ordem = [
    'Dotação Inicial',
    'Dotação Atualizada',
    'Despesas Orçadas',
    'Despesas Empenhadas',
    'Despesas Liquidadas',
    'Despesas Pagas',
]

if 'Fase' in df_concreto.columns:
    df_concreto['Fase'] = pd.Categorical(
        df_concreto['Fase'], categories=fases_ordem, ordered=True
    )

# Variáveis Temporais
if 'Data_Transmissao' in df_concreto.columns:
    df_concreto['Data_Transmissao'] = pd.to_datetime(
        df_concreto['Data_Transmissao'], errors='coerce'
    )

if 'Data_Homologacao' in df_concreto.columns:
    df_concreto['Data_Homologacao'] = pd.to_datetime(
        df_concreto['Data_Homologacao'], errors='coerce'
    )

#Ordenação
df_concreto = df_concreto.sort_values(
    by=['Ano', 'Município', 'Subfuncao', 'Fase']
).reset_index(drop=True)

# Organizando as colunas
ordem_colunas = [
    'Ano',
    'Município',
    'Subfuncao',
    'Fase',
    'Valor',
    'Fonte',
    'Descricao',
    'Codigo',
    'Cód.Município',
    'Cod_IBGE',
    'UF',
    'Estado',
    'Data_Transmissao',
    'Data_Homologacao',
]

ordem_colunas = [col for col in ordem_colunas if col in df_concreto.columns]
df_concreto = df_concreto[ordem_colunas]

# Cópia para o Excel mantendo a data e o horário completo
df_excel = df_concreto.copy()
if 'Data_Transmissao' in df_excel.columns:
    df_excel['Data_Transmissao'] = df_excel['Data_Transmissao'].dt.strftime(
        '%Y-%m-%d %H:%M:%S'
    )
if 'Data_Homologacao' in df_excel.columns:
    df_excel['Data_Homologacao'] = df_excel['Data_Homologacao'].dt.strftime(
        '%Y-%m-%d %H:%M:%S'
    )

arquivo_em_xlsx = os.path.join(
    pasta_do_script, 'Planilha_Siops_CraJuBar_unificada_2020_2025.xlsx'
)

# Salvar com formatação de moeda e colunas expansíveis
with pd.ExcelWriter(arquivo_em_xlsx, engine='openpyxl') as writer:
    df_excel.to_excel(writer, index=False, sheet_name='Dados_Consolidados')
    worksheet = writer.sheets['Dados_Consolidados']

    alinhamento_central = Alignment(
        horizontal='center', vertical='center', wrap_text=True
    )
    alinhamento_esquerda = Alignment(
        horizontal='left', vertical='center', wrap_text=True
    )

    for col in worksheet.columns:
        max_len = 0
        col_letter = col[0].column_letter
        nome_cabecalho = str(col[0].value)

        for cell in col:
            # Aplica alinhamento
            if nome_cabecalho in ['Fonte', 'Descricao', 'Subfuncao']:
                cell.alignment = alinhamento_esquerda
            else:
                cell.alignment = alinhamento_central

            if nome_cabecalho == 'Valor' and cell.row > 1:
                cell.number_format = (
                    'R$ #,##0.00'  # Exibe como R$ 800.000,00 no Excel
                )

            val_str = str(cell.value) if cell.value is not None else ''
            if len(val_str) > max_len:
                max_len = len(val_str)

        # Ajuste de largura proporcional até o limite de 100 caracteres
        largura_calculada = min(max_len + 5, 100)
        worksheet.column_dimensions[col_letter].width = max(
            largura_calculada, 15
        )

print('\n--- PLANILHA UNIFICADA E FORMATADA COM SUCESSO! ---')
print(f'Total de registros processados: {len(df_concreto)} linhas.')


