import boto3

TIPOS_ENTIDADE = ["ORGANIZATION", "DATE", "QUANTITY"]


def analisar_texto(texto):
    comprehend = boto3.client("comprehend", region_name="us-east-1")

    texto = texto.encode("utf-8")[:4800].decode("utf-8", errors="ignore")

    sentimento = comprehend.detect_sentiment(Text=texto, LanguageCode="pt")
    entidades = comprehend.detect_entities(Text=texto, LanguageCode="pt")

    entidades_por_tipo = {tipo: [] for tipo in TIPOS_ENTIDADE}
    for entidade in entidades["Entities"]:
        tipo = entidade["Type"]
        texto_entidade = " ".join(entidade["Text"].split())
        if tipo in entidades_por_tipo and entidade["Score"] > 0.9 and len(texto_entidade) <= 40:
            if texto_entidade not in entidades_por_tipo[tipo]:
                entidades_por_tipo[tipo].append(texto_entidade)

    return {
        "sentimento": sentimento["Sentiment"],
        "confianca": sentimento["SentimentScore"],
        "entidades": entidades_por_tipo,
    }