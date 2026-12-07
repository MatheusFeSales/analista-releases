import json
import re
import boto3
from botocore.config import Config

MODELO_PONTOS = "us.anthropic.claude-haiku-4-5-20251001-v1:0"

cliente = boto3.client(
    "bedrock-runtime",
    region_name="us-east-1",
    config=Config(read_timeout=120, retries={"max_attempts": 1}),
)

LIMITE_CARACTERES = 60000

TEMAS = {
    "resultado": "Resultado e rentabilidade: receita total, lucro contábil e ajustado, ROAE",
    "receita_negocios": "Receita por linha de negócio: quais cresceram e quais caíram",
    "despesas": "Despesas e eficiência: índice de eficiência, despesas, alíquota, headcount",
    "credito": "Crédito e qualidade da carteira",
    "capital_liquidez": "Capital, liquidez e funding: Basileia, LCR, VaR",
    "captacao": "Captação e escala: net new money, ativos sob gestão e custódia",
    "eventos_riscos": "Eventos relevantes e riscos citados no texto (qualitativo)",
}


def montar_texto(textos, paginas=None):
    numeros_pagina = paginas or range(1, len(textos) + 1)
    partes = []
    for numero in numeros_pagina:
        partes.append("[PÁGINA " + str(numero) + "]\n" + textos[numero - 1].strip())
    return "\n\n".join(partes)[:LIMITE_CARACTERES]


def montar_prompt(texto_documento):
    temas = "\n".join("- " + chave + ": " + desc for chave, desc in TEMAS.items())
    return (
        "Abaixo está o texto de um release de resultados, com marcadores [PÁGINA n].\n"
        "Extraia os principais pontos, no máximo 2 por tema, usando estes temas:\n"
        + temas + "\n\n"
        "Responda SOMENTE com um objeto JSON no formato:\n"
        '{"pontos": [{"tema": "<chave do tema>", "titulo": "<título curto>", '
        '"resumo": "<uma frase factual>", "valor": "<número principal copiado do texto>", '
        '"variacao": "<variação copiada do texto, ou vazio>", "pagina": <número da página de origem>}]}\n'
        "Regras: copie os números exatamente como aparecem no texto, mantendo a vírgula decimal; "
        "NUNCA calcule diferenças nem arredonde; cada número deve existir literalmente no texto; "
        "indique a página onde o número aparece; para pontos qualitativos deixe valor e variacao vazios; "
        "descreva fatos, sem opinião nem recomendação de investimento.\n\n"
        "TEXTO:\n" + texto_documento
    )


def numeros(texto):
    return [n.rstrip(".,") for n in re.findall(r"\d[\d.,]*", texto or "")]


def aparece(numero, texto):
    padrao = r"(?<![\d.,])" + re.escape(numero) + r"(?!\d|[.,]\d)"
    return re.search(padrao, texto) is not None


def esta_ancorado(ponto, textos, paginas=None):
    valores = numeros(str(ponto.get("valor", "")))
    achados = valores + numeros(str(ponto.get("variacao", "")))
    if not achados:
        return None
    enviadas = list(paginas) if paginas else list(range(1, len(textos) + 1))
    onde = {n: [p for p in enviadas if aparece(n, textos[p - 1])] for n in achados}
    if any(not locais for locais in onde.values()):
        return False
    referencia = valores[0] if valores else achados[0]
    citada = ponto.get("pagina")
    if citada not in onde[referencia]:
        ponto["pagina_original"] = citada
        ponto["pagina"] = onde[referencia][0]
    return True


def extrair_pontos(textos, paginas=None, modelo=MODELO_PONTOS):
    resposta = cliente.converse(
        modelId=modelo,
        messages=[{"role": "user", "content": [{"text": montar_prompt(montar_texto(textos, paginas))}]}],
        inferenceConfig={"maxTokens": 4000},
    )
    blocos = resposta["output"]["message"]["content"]
    saida = "".join(b["text"] for b in blocos if "text" in b)
    dados = json.loads(saida[saida.find("{"): saida.rfind("}") + 1])
    pontos = dados.get("pontos", [])
    for ponto in pontos:
        ponto["ancorado"] = esta_ancorado(ponto, textos, paginas)
    return pontos

MODELO_RESERVA = "us.amazon.nova-pro-v1:0"


def extrair_pontos_com_reserva(textos, paginas=None):
    try:
        return extrair_pontos(textos, paginas, MODELO_PONTOS), MODELO_PONTOS
    except Exception:
        return extrair_pontos(textos, paginas, MODELO_RESERVA), MODELO_RESERVA