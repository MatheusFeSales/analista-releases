import json
import time
from chalicelib.pdf_service import textos_das_paginas
from chalicelib.pontos_service import extrair_pontos

MODELOS = [
    "us.amazon.nova-pro-v1:0",
    "us.anthropic.claude-haiku-4-5-20251001-v1:0",
]
PAGINAS = [2, 3, 4, 5, 6, 7, 20, 23, 25]


def main():
    textos = textos_das_paginas(open("../release.pdf", "rb").read())
    resultados = {}
    for modelo in MODELOS:
        inicio = time.time()
        try:
            pontos = extrair_pontos(textos, PAGINAS, modelo)
        except Exception as erro:
            print(modelo, "ERRO", type(erro).__name__, str(erro)[:150])
            continue
        segundos = round(time.time() - inicio, 1)
        ancorados = [p["ancorado"] for p in pontos]
        print(
            modelo, segundos, "s", len(pontos), "pontos | ancorado true:",
            ancorados.count(True), "false:", ancorados.count(False),
            "null:", ancorados.count(None),
        )
        resultados[modelo] = {"segundos": segundos, "pontos": pontos}
    with open("avaliacao/resultados_pontos.json", "w", encoding="utf-8") as arquivo:
        json.dump(resultados, arquivo, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()