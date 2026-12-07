def normalizar_numero(texto):

    if not texto:
        return None

    # Remove any whitespace
    texto = texto.strip()
    texto = texto.replace('%', '').strip()

    if texto == "-":
        return 0

    # Handle negative numbers in parentheses
    if texto.startswith('(') and texto.endswith(')'):
        texto = '-' + texto[1:-1]

    # Remove thousands separators (dots)
    texto = texto.replace('.', '')

    # Replace comma with dot for decimal point
    if ',' in texto:
        if texto.count(',') > 1:
            return None  # Invalid format with multiple commas
        texto = texto.replace(',', '.')

    try:
        return float(texto) if '.' in texto else int(texto)
    except ValueError:
        return None

def comparar(texto1, texto2):
    numero1 = normalizar_numero(texto1)
    numero2 = normalizar_numero(texto2)

    if numero1 is None and numero2 is None:
        return "nao_encontrado"
    elif numero1 is None and numero2 is not None:
        return "divergente"
    elif numero1 is not None and numero2 is None:
        return "divergente"
    elif numero1 == numero2:
        return "confirmado"
    else:
        return "divergente"

COLUNAS = {
    "banco_atual": 3,
    "banco_anterior": 4,
    "consolidado_atual": 5,
    "consolidado_anterior": 6,
}

def comparar_tabelas(linhas_oraculo, tabela_textract):
    contagem = {"confirmado": 0, "divergente": 0, "nao_encontrado": 0}
    divergencias = []

    for i, linha in enumerate(linhas_oraculo):
        numero_linha = i + 3
        for chave, coluna in COLUNAS.items():
            valor_oraculo = linha[chave]
            valor_textract = tabela_textract.get((numero_linha, coluna), "")
            resultado = comparar(valor_textract, valor_oraculo)
            contagem[resultado] += 1
            if resultado == "divergente":
                divergencias.append({
                    "descricao": linha["descricao"],
                    "campo": chave,
                    "textract": valor_textract,
                    "oraculo": valor_oraculo,
                })

    return {"contagem": contagem, "divergencias": divergencias}

def comparar_campos(valores_oraculo, valores_textract):
    contagem = {"confirmado": 0, "divergente": 0, "nao_encontrado": 0}
    divergencias = []

    for campo, valor_oraculo in valores_oraculo.items():
        valor_textract = valores_textract.get(campo, "")
        resultado = comparar(valor_textract, valor_oraculo)
        contagem[resultado] += 1
        if resultado == "divergente":
            divergencias.append({
                "campo": campo,
                "textract": valor_textract,
                "oraculo": valor_oraculo,
            })

    return {"contagem": contagem, "divergencias": divergencias}
