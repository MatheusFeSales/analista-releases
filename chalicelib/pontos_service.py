import json
import re
from concurrent.futures import ThreadPoolExecutor

import boto3
from botocore.config import Config

MODELO_PONTOS = "us.amazon.nova-pro-v1:0"
MODELO_RESERVA = "us.anthropic.claude-haiku-4-5-20251001-v1:0"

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

GRUPOS = [
    ["resultado", "receita_negocios", "despesas"],
    ["credito", "capital_liquidez", "captacao", "eventos_riscos"],
]


def montar_texto(textos, paginas=None):
    numeros_pagina = paginas or range(1, len(textos) + 1)
    partes = []
    for numero in numeros_pagina:
        partes.append("[PÁGINA " + str(numero) + "]\n" + textos[numero - 1].strip())
    return "\n\n".join(partes)[:LIMITE_CARACTERES]


def montar_prompt(texto_documento, chaves):
    temas = "\n".join("- " + chave + ": " + TEMAS[chave] for chave in chaves)
    return (
        "Abaixo está o texto de um release de resultados, com marcadores [PÁGINA n].\n"
        "Extraia os principais pontos, no máximo 2 por tema, usando SOMENTE estes temas:\n"
        + temas + "\n\n"
        "Responda SOMENTE com um objeto JSON no formato:\n"
        '{"pontos": [{"tema": "<chave do tema>", "titulo": "<título curto>", '
        '"valor": "<número principal copiado do texto>", '
        '"variacao": "<variação copiada do texto, ou vazio>", '
        '"trecho": "<cópia LITERAL, de até 150 caracteres, de uma frase do texto que contém o valor>", '
        '"pagina": <número da página de origem>}]}\n'
        "Regras: copie os números exatamente como aparecem no texto, mantendo a vírgula decimal e a unidade original; "
        "NUNCA calcule diferenças, converta unidades nem arredonde; "
        "o trecho deve ser copiado palavra por palavra de uma única página, sem alterar nada; "
        "para pontos qualitativos deixe valor e variacao vazios, mas informe o trecho; "
        "descreva fatos, sem opinião nem recomendação de investimento.\n\n"
        "TEXTO:\n" + texto_documento
    )


def numeros(texto):
    return [n.rstrip(".,") for n in re.findall(r"\d[\d.,]*", texto or "")]


def aparece(numero, texto):
    padrao = r"(?<![\d.,])" + re.escape(numero) + r"(?!\d|[.,]\d)"
    return re.search(padrao, texto) is not None


def normalizar_espacos(texto):
    return re.sub(r"\s+", " ", texto or "").strip().lower()


def achar_trecho(trecho, textos, enviadas):
    alvo = normalizar_espacos(trecho).strip(" .\"'…")
    if not alvo:
        return []
    return [p for p in enviadas if alvo in normalizar_espacos(textos[p - 1])]


def esta_ancorado(ponto, textos, paginas=None):
    enviadas = list(paginas) if paginas else list(range(1, len(textos) + 1))
    trecho = str(ponto.get("trecho", "") or "")
    valores = numeros(str(ponto.get("valor", "")))
    achados = valores + numeros(str(ponto.get("variacao", "")))

    if not trecho:
        return None if not achados else False

    onde_trecho = achar_trecho(trecho, textos, enviadas)
    if not onde_trecho:
        return False
    if any(not aparece(n, trecho) for n in valores):
        return False
    for n in achados:
        if not any(aparece(n, textos[p - 1]) for p in enviadas):
            return False

    citada = ponto.get("pagina")
    if citada not in onde_trecho:
        ponto["pagina_original"] = citada
        ponto["pagina"] = onde_trecho[0]
    return True


def extrair_pontos(textos, paginas=None, modelo=MODELO_PONTOS, chaves=None):
    chaves = chaves or list(TEMAS)
    resposta = cliente.converse(
        modelId=modelo,
        messages=[{"role": "user", "content": [{"text": montar_prompt(montar_texto(textos, paginas), chaves)}]}],
        inferenceConfig={"maxTokens": 3000},
    )
    blocos = resposta["output"]["message"]["content"]
    saida = "".join(b["text"] for b in blocos if "text" in b)
    dados = json.loads(saida[saida.find("{"): saida.rfind("}") + 1])
    pontos = dados.get("pontos", [])
    for ponto in pontos:
        ponto["ancorado"] = esta_ancorado(ponto, textos, paginas)
    return pontos


def extrair_grupo(textos, paginas, chaves):
    try:
        return extrair_pontos(textos, paginas, MODELO_PONTOS, chaves), MODELO_PONTOS
    except Exception:
        return extrair_pontos(textos, paginas, MODELO_RESERVA, chaves), MODELO_RESERVA


def extrair_pontos_com_reserva(textos, paginas=None):
    with ThreadPoolExecutor(max_workers=len(GRUPOS)) as pool:
        futuros = [pool.submit(extrair_grupo, textos, paginas, grupo) for grupo in GRUPOS]
        resultados = [futuro.result() for futuro in futuros]
    pontos = [ponto for pontos_grupo, _ in resultados for ponto in pontos_grupo]
    modelos = sorted({modelo for _, modelo in resultados})
    return pontos, " + ".join(modelos)