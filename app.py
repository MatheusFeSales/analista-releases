import base64
import time
from concurrent.futures import ThreadPoolExecutor

from chalice import BadRequestError, Chalice

from chalicelib.bedrock_oracle import consultar_oraculo
from chalicelib.bedrock_texto import verificar_texto
from chalicelib.comparador import comparar_campos
from chalicelib.comparador_texto import comparar_texto, frase_verificacao
from chalicelib.comprehend_service import analisar_texto
from chalicelib.localizador import localizar_pagina_indicadores
from chalicelib.pdf_service import (
    pagina_para_imagem,
    paginas_ate_anexos,
    textos_das_paginas,
)
from chalicelib.pontos_service import extrair_pontos_com_reserva
from chalicelib.resumo import gerar_resumo
from chalicelib.textract_service import extrair_campos, ler_textract

app = Chalice(app_name="analista-releases")


def tentar(funcao, *args):
    # Partes opcionais não derrubam a análise principal
    try:
        return funcao(*args), None
    except Exception as erro:
        return None, type(erro).__name__ + ": " + str(erro)[:200]


@app.route("/")
def index():
    return {"servico": "analista-releases", "status": "ok"}


@app.route("/analisar", methods=["POST"])
def analisar():
    inicio = time.time()
    corpo = app.current_request.json_body or {}
    if "pdf_base64" not in corpo:
        raise BadRequestError("Campo 'pdf_base64' é obrigatório.")

    try:
        conteudo = base64.b64decode(corpo["pdf_base64"], validate=True)
        textos = textos_das_paginas(conteudo)
    except Exception:
        raise BadRequestError("PDF inválido ou base64 corrompido.")

    if "pagina" in corpo:
        indice = corpo["pagina"]
        if not isinstance(indice, int) or not 0 <= indice < len(textos):
            raise BadRequestError("Página fora do intervalo do documento.")
    else:
        indice = localizar_pagina_indicadores(textos)
        if indice is None:
            raise BadRequestError(
                "Não encontrei a página de indicadores; informe o campo 'pagina'."
            )

    fim = len(paginas_ate_anexos(textos))
    paginas_pontos = list(range(2, fim + 1)) if fim > 1 else None

    imagem = pagina_para_imagem(conteudo, indice)
    texto_pagina = textos[indice]

    with ThreadPoolExecutor(max_workers=5) as pool:
        f_textract = pool.submit(ler_textract, imagem)
        f_oraculo = pool.submit(consultar_oraculo, imagem)
        f_comprehend = pool.submit(analisar_texto, texto_pagina)
        f_verificacao = pool.submit(tentar, verificar_texto, texto_pagina)
        f_pontos = pool.submit(tentar, extrair_pontos_com_reserva, textos, paginas_pontos)

        valores_textract = extrair_campos(f_textract.result())
        valores_oraculo = f_oraculo.result()
        analise = f_comprehend.result()
        verificacao, erro_verificacao = f_verificacao.result()
        resultado_pontos, erro_pontos = f_pontos.result()

    comparacao = comparar_campos(valores_oraculo, valores_textract)

    resposta = dict(comparacao)
    resposta["pagina_indicadores"] = indice + 1
    resposta["textract"] = valores_textract
    resposta["oraculo"] = valores_oraculo
    resposta["analise_texto"] = analise

    if verificacao:
        comparado = comparar_texto(analise, verificacao)
        resposta["verificacao_texto"] = comparado
        resposta["resumo_verificacao"] = frase_verificacao(comparado)
    else:
        resposta["verificacao_texto_erro"] = erro_verificacao

    if resultado_pontos:
        pontos, modelo = resultado_pontos
        resposta["pontos"] = [p for p in pontos if p["ancorado"] is not False]
        resposta["pontos_nao_verificados"] = [p for p in pontos if p["ancorado"] is False]
        resposta["modelo_pontos"] = modelo
    else:
        resposta["pontos_erro"] = erro_pontos

    resposta["resumo"] = gerar_resumo(comparacao, analise)
    resposta["tempo_segundos"] = round(time.time() - inicio, 1)
    return resposta