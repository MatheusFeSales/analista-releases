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

def texto_da_pagina(conteudo_pdf, indice=0):
    documento = pdfium.PdfDocument(conteudo_pdf)
    pagina = documento[indice]
    return pagina.get_textpage().get_text_range()