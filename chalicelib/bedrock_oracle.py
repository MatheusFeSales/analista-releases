import json
import boto3
from chalicelib.campos import CAMPOS

MODELO = "us.moonshotai.kimi-k3.1"


def montar_prompt():
    linhas = []
    for chave, rotulo in CAMPOS.items():
        linhas.append(f"- {chave}: linha '{rotulo}'")
    lista = "\n".join(linhas)

    return (
        "A imagem é uma página de um release de resultados, com uma tabela de indicadores. "
        "Para cada indicador abaixo, leia o valor da coluna '3T 2026' (o trimestre atual) "
        "na linha indicada:\n"
        f"{lista}\n"
        "Responda APENAS com JSON: um objeto com exatamente essas chaves. "
        "Copie cada valor exatamente como escrito na imagem, incluindo pontos, vírgulas e %. "
        "Se não encontrar o valor, use \"\"."
    )


def consultar_oraculo(conteudo, formato="png"):
    bedrock = boto3.client("bedrock-runtime", region_name="us-east-1")

    resposta = bedrock.converse(
        modelId=MODELO,
        messages=[
            {
                "role": "user",
                "content": [
                    {"image": {"format": formato, "source": {"bytes": conteudo}}},
                    {"text": montar_prompt()},
                ],
            }
        ],
        inferenceConfig={"maxTokens": 12000},
    )

    texto = ""
    for bloco in resposta["output"]["message"]["content"]:
        if "text" in bloco:
            texto += bloco["text"]

    inicio = texto.find("{")
    fim = texto.rfind("}")
    return json.loads(texto[inicio:fim + 1])