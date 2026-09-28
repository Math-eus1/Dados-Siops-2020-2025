import glob
import os
from openpyxl.styles import Alignment
import pandas as pd

pasta_do_script = os.path.dirname(os.path.abspath(__file__))
caminho_pasta_planilhas = os.path.join(
    pasta_do_script, '..', 'SIOPS COM FORMATACAO'
)

arquivos = sorted(glob.glob(os.path.join(caminho_pasta_planilhas, '*.xlsx')))

lista_planilhas = []
for arquivo in arquivos:
    df_temporario = pd.read_excel(arquivo)
    df_temporario.columns = df_temporario.columns.str.strip()

    lista_planilhas.append(df_temporario)

df_concreto = pd.concat(lista_planilhas, ignore_index=True)

# Tipagem do Ano
if 'Ano' in df_concreto.columns:
    df_concreto['Ano'] = pd.to_numeric(
        df_concreto['Ano'], errors='coerce'
    ).astype('Int64')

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
    'Inscritas em Restos a Pagar Não Processados',
]

if 'Fase' in df_concreto.columns:
    df_concreto['Fase'] = pd.Categorical(
        df_concreto['Fase'], categories=fases_ordem, ordered=True
    )

# Variáveis Temporais
for col_data in ['Data_Transmissao', 'Data_Homologacao']:
    if col_data in df_concreto.columns:
        valores_originais = df_concreto[col_data].copy()
        datas_convertidas = pd.to_datetime(
            df_concreto[col_data], errors='coerce'
        )
    
        df_concreto[col_data] = datas_convertidas.fillna(valores_originais)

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

colunas_finais = []

for coluna in ordem_colunas:
    if coluna in df_concreto.columns:
        colunas_finais.append(coluna)

for coluna in df_concreto.columns:
    if coluna not in ordem_colunas:
        colunas_finais.append(coluna)

df_concreto = df_concreto[colunas_finais]

df_excel = df_concreto.copy()
for col_data in ['Data_Transmissao', 'Data_Homologacao']:
    if col_data in df_excel.columns and pd.api.types.is_datetime64_any_dtype(
        df_excel[col_data]
    ):
        df_excel[col_data] = df_excel[col_data].dt.strftime(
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
        horizontal='center', vertical='center', wrap_text=False
    )
    alinhamento_esquerda = Alignment(
        horizontal='left', vertical='center', wrap_text=False
    )
    alinhamento_direita = Alignment(
        horizontal='right', vertical='center', wrap_text=False
    )

    for col in worksheet.columns:
        max_len = 0
        col_letter = col[0].column_letter
        nome_cabecalho = str(col[0].value)

        for cell in col:
            # Aplica alinhamento dinâmico
            if nome_cabecalho in ['Fonte', 'Descricao', 'Subfuncao']:
                cell.alignment = alinhamento_esquerda
            elif nome_cabecalho == 'Valor':
                cell.alignment = alinhamento_direita
            else:
                cell.alignment = alinhamento_central

            # Formatação de Moeda no Excel mantendo os valores intactos
            if (
                nome_cabecalho == 'Valor'
                and cell.row > 1
                and cell.value is not None
            ):
                cell.number_format = 'R$ #,##0.00'

            val_str = str(cell.value) if cell.value is not None else ''
            if len(val_str) > max_len:
                max_len = len(val_str)

        # Ajuste proporcional de largura com respiro extra para o Valor
        folga = 12 if nome_cabecalho == 'Valor' else 5
        largura_calculada = min(max_len + folga, 100)
        worksheet.column_dimensions[col_letter].width = max(
            largura_calculada, 18
        )

print('\n--- PLANILHA UNIFICADA E FORMATADA COM SUCESSO! ---')
print(f'Total de registros processados: {len(df_concreto)} linhas.')


