from chalicelib.comparador import normalizar_numero, comparar, comparar_campos


def test_normalizar_numero():
    assert normalizar_numero("62.376.667") == 62376667
    assert normalizar_numero("(708.320)") == -708320
    assert normalizar_numero("-") == 0
    assert normalizar_numero("12,5") == 12.5
    assert normalizar_numero("") is None
    assert normalizar_numero("62,376,667") is None


def test_comparar():
    assert comparar("62.376.667", "62.376.667") == "confirmado"
    assert comparar("62,376,667", "62.376.667") == "divergente"
    assert comparar("1.000", "1.100") == "divergente"
    assert comparar("", "62.376.667") == "divergente"
    assert comparar("", "") == "nao_encontrado"

def test_normalizar_percentual():
    assert normalizar_numero("26,4%") == 26.4
    assert normalizar_numero("16,3%") == 16.3


def test_comparar_campos():
    oraculo = {"receita_total": "10.812", "roae_anualizado": "26,4%", "indice_basileia": "16,3%"}
    textract = {"receita_total": "10.812", "roae_anualizado": "26,4%", "indice_basileia": "16,8%"}

    resultado = comparar_campos(oraculo, textract)

    assert resultado["contagem"] == {"confirmado": 2, "divergente": 1, "nao_encontrado": 0}
    assert resultado["divergencias"][0]["campo"] == "indice_basileia"