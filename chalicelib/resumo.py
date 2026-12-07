def gerar_resumo(comparacao, analise):
    contagem = comparacao["contagem"]
    total = sum(contagem.values())

    frases = [
        f"{contagem['confirmado']} de {total} indicadores foram confirmados "
        "de forma independente pelos dois serviços de leitura."
    ]

    if comparacao["divergencias"]:
        campos = ", ".join(d["campo"] for d in comparacao["divergencias"])
        frases.append(f"Divergência nos campos: {campos}. Conferir no documento original.")
    else:
        frases.append("Não houve divergência entre os serviços.")

    frases.append(f"Tom geral do texto segundo o Comprehend: {analise['sentimento']}.")

    organizacoes = analise["entidades"]["ORGANIZATION"]
    if organizacoes:
        frases.append("Organizações citadas: " + ", ".join(organizacoes) + ".")

    frases.append(
        "Confirmado significa concordância entre dois serviços, não garantia de exatidão. "
        "Este resumo é informativo e não constitui recomendação de investimento."
    )

    return " ".join(frases)