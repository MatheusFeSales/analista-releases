import base64
from chalice import Chalice, BadRequestError
from chalicelib.pdf_service import pdf_para_imagens, texto_da_pagina
from chalicelib.textract_service import ler_textract, extrair_campos
from chalicelib.bedrock_oracle import consultar_oraculo
from chalicelib.comparador import comparar_campos
from chalicelib.comprehend_service import analisar_texto
from chalicelib.resumo import gerar_resumo

app = Chalice(app_name="analista-releases")


@app.route("/")
def index():
    return {"status": "ok"}


@app.route("/analisar", methods=["POST"])
def analisar():
    corpo = app.current_request.json_body or {}
    if "pdf_base64" not in corpo:
        raise BadRequestError("Envie o campo pdf_base64")

    pdf = base64.b64decode(corpo["pdf_base64"])
    paginas = pdf_para_imagens(pdf)

    indice = corpo.get("pagina", 0)
    if indice >= len(paginas):
        raise BadRequestError(f"O PDF tem {len(paginas)} página(s)")
    imagem = paginas[indice]

    valores_textract = extrair_campos(ler_textract(imagem))
    valores_oraculo = consultar_oraculo(imagem)
    resultado = comparar_campos(valores_oraculo, valores_textract)

    analise = analisar_texto(texto_da_pagina(pdf, indice))

    resultado["textract"] = valores_textract
    resultado["oraculo"] = valores_oraculo
    resultado["analise_texto"] = analise
    resultado["resumo"] = gerar_resumo(resultado, analise)
    return resultado