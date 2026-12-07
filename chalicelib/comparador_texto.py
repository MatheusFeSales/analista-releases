import re


def normalizar_nome(nome):
    return re.sub(r"\s+", " ", nome).strip().lower()


def mesma_organizacao(a, b):
    a, b = normalizar_nome(a), normalizar_nome(b)
    if not a or not b:
        return False
    return a == b or a in b or b in a


def comparar_texto(analise_comprehend, verificacao):
    sentimento_comprehend = analise_comprehend["sentimento"]
    sentimento_oraculo = str(verificacao.get("sentimento", "")).upper()
    status = "confirmado" if sentimento_comprehend == sentimento_oraculo else "divergente"

    orgs_comprehend = analise_comprehend["entidades"].get("ORGANIZATION", [])
    orgs_oraculo = verificacao.get("organizacoes", [])

    em_ambos = [c for c in orgs_comprehend if any(mesma_organizacao(c, o) for o in orgs_oraculo)]
    so_comprehend = [c for c in orgs_comprehend if c not in em_ambos]
    so_oraculo = [o for o in orgs_oraculo if not any(mesma_organizacao(c, o) for c in orgs_comprehend)]

    return {
        "sentimento": {
            "comprehend": sentimento_comprehend,
            "oraculo": sentimento_oraculo,
            "status": status,
        },
        "organizacoes": {
            "em_ambos": em_ambos,
            "so_comprehend": so_comprehend,
            "so_oraculo": so_oraculo,
        },
    }


def frase_verificacao(resultado):
    sentimento = resultado["sentimento"]
    if sentimento["status"] == "confirmado":
        return (
            "O tom do texto (" + sentimento["comprehend"] + ") foi confirmado "
            "pela leitura independente do modelo de linguagem."
        )
    return (
        "O tom do texto divergiu entre os serviços: o Comprehend indicou "
        + sentimento["comprehend"] + " e o modelo de linguagem indicou "
        + sentimento["oraculo"] + ". A divergência é apenas sinalizada, "
        "sem afirmar qual leitura está correta."
    )