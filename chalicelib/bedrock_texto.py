import json
import boto3

MODELO_TEXTO = "us.amazon.nova-pro-v1:0"

cliente = boto3.client("bedrock-runtime", region_name="us-east-1")


def preparar_texto(texto, limite=4800):
    # Mesmo corte de bytes usado no Comprehend, para os dois lerem a mesma entrada
    return texto.encode("utf-8")[:limite].decode("utf-8", errors="ignore")


def montar_prompt(texto):
    return (
        "Leia o texto abaixo, extraído de um release de resultados de uma empresa.\n"
        "Responda SOMENTE com um objeto JSON com exatamente estas duas chaves:\n"
        '"sentimento": o tom geral do texto, exatamente um destes valores: '
        "POSITIVE, NEGATIVE, NEUTRAL ou MIXED;\n"
        '"organizacoes": lista com os nomes das organizações (empresas, bancos) '
        "citadas no texto, sem repetir.\n"
        "Não escreva explicações fora do JSON.\n\n"
        "TEXTO:\n" + texto
    )


def verificar_texto(texto, modelo=MODELO_TEXTO):
    texto = preparar_texto(texto)
    resposta = cliente.converse(
        modelId=modelo,
        messages=[{"role": "user", "content": [{"text": montar_prompt(texto)}]}],
        inferenceConfig={"maxTokens": 1000},
    )
    blocos = resposta["output"]["message"]["content"]
    saida = "".join(b["text"] for b in blocos if "text" in b)
    return json.loads(saida[saida.find("{"): saida.rfind("}") + 1])