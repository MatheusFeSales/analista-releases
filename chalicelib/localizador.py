from chalicelib.campos import CAMPOS


def localizar_pagina_indicadores(textos, minimo=5):
    rotulos = [rotulo.lower() for rotulo in CAMPOS.values()]
    melhor, melhor_pontos = None, 0
    for indice, texto in enumerate(textos):
        baixo = texto.lower()
        pontos = sum(1 for rotulo in rotulos if rotulo in baixo)
        if pontos > melhor_pontos:
            melhor, melhor_pontos = indice, pontos
    return melhor if melhor_pontos >= minimo else None