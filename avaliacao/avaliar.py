import io
import json
from PIL import Image, ImageFilter
from chalicelib.pdf_service import pdf_para_imagens
from chalicelib.textract_service import ler_textract, extrair_campos
from chalicelib.bedrock_oracle import consultar_oraculo
from chalicelib.comparador import comparar, comparar_campos

CENARIOS = ["original", "baixa_resolucao", "desfoque", "jpeg_ruim"]


def degradar(png, cenario):
    imagem = Image.open(io.BytesIO(png)).convert("RGB")

    if cenario == "baixa_resolucao":
        largura, altura = imagem.size
        imagem = imagem.resize((largura // 2, altura // 2))
    elif cenario == "desfoque":
        imagem = imagem.filter(ImageFilter.GaussianBlur(radius=2))
    elif cenario == "jpeg_ruim":
        buffer = io.BytesIO()
        imagem.save(buffer, format="JPEG", quality=10)
        imagem = Image.open(io.BytesIO(buffer.getvalue()))

    saida = io.BytesIO()
    imagem.save(saida, format="PNG")
    return saida.getvalue()


def contar_acertos(valores, gabarito):
    acertos = 0
    for campo, esperado in gabarito.items():
        if comparar(valores.get(campo, ""), esperado) == "confirmado":
            acertos += 1
    return acertos


def main():
    with open("avaliacao/gabarito.json") as f:
        gabarito = json.load(f)
    with open("../experimentos/teste.pdf", "rb") as f:
        png = pdf_para_imagens(f.read())[0]

    total = len(gabarito)
    resultados = []

    for cenario in CENARIOS:
        imagem = degradar(png, cenario)

        try:
            textract = extrair_campos(ler_textract(imagem))
        except Exception:
            textract = {}
        try:
            oraculo = consultar_oraculo(imagem)
        except Exception:
            oraculo = {}

        comparacao = comparar_campos(oraculo, textract)
        linha = {
            "cenario": cenario,
            "acertos_textract": contar_acertos(textract, gabarito),
            "acertos_oraculo": contar_acertos(oraculo, gabarito),
            "concordancia": comparacao["contagem"]["confirmado"],
            "total": total,
        }
        resultados.append(linha)
        print(linha)

    with open("avaliacao/resultados_servicos.json", "w") as f:
        json.dump(resultados, f, indent=2)


main()