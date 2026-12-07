import boto3
from chalicelib.campos import CAMPOS

def ler_textract(conteudo):
    textract = boto3.client("textract", region_name="us-east-1")

    resposta = textract.analyze_document(
        Document={"Bytes": conteudo},
        FeatureTypes=["TABLES"],
    )

    blocos_por_id = {}
    for bloco in resposta["Blocks"]:
        blocos_por_id[bloco["Id"]] = bloco

    tabela = {}
    for bloco in resposta["Blocks"]:
        if bloco["BlockType"] == "CELL":
            palavras = []
            for relacao in bloco.get("Relationships", []):
                if relacao["Type"] == "CHILD":
                    for id_filho in relacao["Ids"]:
                        palavras.append(blocos_por_id[id_filho].get("Text", ""))
            tabela[(bloco["RowIndex"], bloco["ColumnIndex"])] = " ".join(palavras)

    return tabela


def extrair_campos(tabela, coluna=4):
    linhas_por_rotulo = {}
    for (linha, col), texto in tabela.items():
        if col == 1:
            linhas_por_rotulo[texto.strip().lower()] = linha

    valores = {}
    for chave, rotulo in CAMPOS.items():
        linha = linhas_por_rotulo.get(rotulo.lower())
        valores[chave] = tabela.get((linha, coluna), "") if linha else ""

    return valores