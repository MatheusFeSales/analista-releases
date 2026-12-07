from chalicelib.comparador_texto import comparar_texto


def comprehend(sentimento, orgs):
    return {"sentimento": sentimento, "entidades": {"ORGANIZATION": orgs}}


def test_sentimento_confirmado():
    r = comparar_texto(comprehend("NEUTRAL", []), {"sentimento": "neutral", "organizacoes": []})
    assert r["sentimento"]["status"] == "confirmado"


def test_sentimento_divergente():
    r = comparar_texto(comprehend("NEUTRAL", []), {"sentimento": "POSITIVE", "organizacoes": []})
    assert r["sentimento"]["status"] == "divergente"
    assert r["sentimento"]["comprehend"] == "NEUTRAL"
    assert r["sentimento"]["oraculo"] == "POSITIVE"


def test_organizacoes_com_sobreposicao_parcial():
    r = comparar_texto(
        comprehend("NEUTRAL", ["Banco BTG Pactual S.A", "Consumer Finance & Banking"]),
        {"sentimento": "POSITIVE", "organizacoes": ["Banco BTG Pactual S.A", "Banco Pan"]},
    )
    assert r["organizacoes"]["em_ambos"] == ["Banco BTG Pactual S.A"]
    assert r["organizacoes"]["so_comprehend"] == ["Consumer Finance & Banking"]
    assert r["organizacoes"]["so_oraculo"] == ["Banco Pan"]


def test_nome_vazio_nao_casa_com_nada():
    r = comparar_texto(comprehend("NEUTRAL", [""]), {"sentimento": "NEUTRAL", "organizacoes": ["Banco Pan"]})
    assert r["organizacoes"]["em_ambos"] == []