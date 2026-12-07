import io
import pypdfium2 as pdfium


def pdf_para_imagens(conteudo_pdf, zoom=2):
    documento = pdfium.PdfDocument(conteudo_pdf)
    imagens = []
    for pagina in documento:
        imagem = pagina.render(scale=zoom).to_pil()
        buffer = io.BytesIO()
        imagem.save(buffer, format="PNG")
        imagens.append(buffer.getvalue())
    return imagens


def pagina_para_imagem(conteudo_pdf, indice, zoom=2):
    documento = pdfium.PdfDocument(conteudo_pdf)
    imagem = documento[indice].render(scale=zoom).to_pil()
    buffer = io.BytesIO()
    imagem.save(buffer, format="PNG")
    return buffer.getvalue()


def texto_da_pagina(conteudo_pdf, indice=0):
    documento = pdfium.PdfDocument(conteudo_pdf)
    pagina = documento[indice]
    return pagina.get_textpage().get_text_range()


def textos_das_paginas(conteudo_pdf):
    documento = pdfium.PdfDocument(conteudo_pdf)
    return [pagina.get_textpage().get_text_range() for pagina in documento]


def paginas_ate_anexos(textos):
    # Corta o documento na primeira página (depois da capa) que abre os "Anexos"
    for indice, texto in enumerate(textos):
        if indice > 2 and "anexos" in texto[:150].lower():
            return textos[:indice]
    return textos