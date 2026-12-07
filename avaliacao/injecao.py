import json
from chalicelib.comparador import comparar_campos

TIPOS = ["erro_textract", "erro_oraculo", "omissao_textract", "erro_correlacionado"]

VARIACOES_FORMATO = {
     "receita_total": "10812",
    "lucro_liquido": "5091",
    "lucro_liquido_ajustado": "5327",
    "roae_anualizado": "26,40%",
    "indice_eficiencia": "37,80%",
    "patrimonio_liquido": "81659",
    "indice_basileia": "16,30%",
    "ativos_totais": "944,80",
}

def corromper(valor):
    for i, caractere in enumerate(valor):
        if caractere.isdigit():
            novo = "1" if caractere != "1" else "2"
            return valor[:i] + novo + valor[i + 1:]
    return valor


def taxa_deteccao(tipo, gabarito):
    detectados = 0
    for campo, correto in gabarito.items():
        textract = dict(gabarito)
        oraculo = dict(gabarito)

        if tipo == "erro_textract":
            textract[campo] = corromper(correto)
        elif tipo == "erro_oraculo":
            oraculo[campo] = corromper(correto)
        elif tipo == "omissao_textract":
            textract[campo] = ""
        elif tipo == "erro_correlacionado":
            textract[campo] = corromper(correto)
            oraculo[campo] = corromper(correto)

        resultado = comparar_campos(oraculo, textract)
        campos_divergentes = [d["campo"] for d in resultado["divergencias"]]
        if campo in campos_divergentes:
            detectados += 1

    return detectados


def main():
    with open("avaliacao/gabarito.json") as f:
        gabarito = json.load(f)

    total = len(gabarito)
    resultados = {}

    for tipo in TIPOS:
        detectados = taxa_deteccao(tipo, gabarito)
        resultados[tipo] = {"detectados": detectados, "injetados": total}
        print(tipo, f"{detectados}/{total}")

    resultado = comparar_campos(VARIACOES_FORMATO, gabarito)
    alarmes = len(resultado["divergencias"])
    resultados["alarme_falso"] = {"alarmes": alarmes, "pares_corretos": total}
    print("alarme_falso", f"{alarmes}/{total}")

    with open("avaliacao/resultados_injecao.json", "w") as f:
        json.dump(resultados, f, indent=2)


main()