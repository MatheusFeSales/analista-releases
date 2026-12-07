from chalicelib.comparador import comparar_tabelas

def test_comparar_tabelas():
    oraculo = [
        {"descricao": "Depósitos", "banco_atual": "100", "banco_anterior": "200",
         "consolidado_atual": "300", "consolidado_anterior": "400"},
    ]
    textract = {(3, 3): "100", (3, 4): "200", (3, 5): "999", (3, 6): ""}

    resultado = comparar_tabelas(oraculo, textract)

    assert resultado["contagem"] == {"confirmado": 2, "divergente": 2, "nao_encontrado": 0}
    assert len(resultado["divergencias"]) == 2