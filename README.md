# Analista de Releases de Resultados

Aplicação **serverless** na AWS (Chalice) que lê um release de resultados em PDF, extrai indicadores financeiros por **dois caminhos independentes** e mostra onde eles concordam ou divergem.

Trabalho IV da disciplina de Computação em Nuvem, PPGIA/UNIFOR.

> Aviso: o resumo gerado é informativo e **não constitui recomendação de investimento**.

## Ideia central

Um único leitor pode errar sem que ninguém perceba. Por isso o documento é lido duas vezes, de formas diferentes:

1. **Amazon Textract** extrai a tabela de indicadores (OCR estruturado).
2. **Amazon Bedrock** (modelo Kimi K3.1) atua como **oráculo independente**: lê a mesma página como imagem e devolve os mesmos campos.
3. Um **comparador** marca cada campo como `confirmado`, `divergente` ou `nao_encontrado`.
4. **Amazon Comprehend** analisa o texto da página (sentimento e entidades) e um resumo informativo é montado.

> **"Confirmado" significa concordância entre dois serviços, não garantia de exatidão.** A exatidão só é medida contra um gabarito manual (ver Avaliação).

## Arquitetura

![Arquitetura](docs/arquitetura.png)

Fluxo: cliente → API Gateway → Lambda (Chalice) → Textract + Bedrock + Comprehend → resposta JSON.

Serviços: API Gateway, Lambda, Textract, Bedrock, Comprehend, IAM, CloudWatch Logs.

## Campos extraídos

Receita total, lucro líquido, lucro líquido ajustado, ROAE anualizado, índice de eficiência ajustado, patrimônio líquido, índice de Basileia e ativos totais (coluna 3T 2026 da tabela "Resumo financeiro e principais indicadores").

## Como usar

`POST /analisar` com o PDF em base64:

```json
{ "pdf_base64": "<PDF em base64>", "pagina": 2 }
```

- `pagina` é opcional (começa em 0) e indica a página a analisar.

Exemplo:

```bash
echo "{\"pdf_base64\": \"$(base64 -i dados/release_btg_3t26_pagina3.pdf | tr -d '\n')\"}" > requisicao.json
curl -X POST https://<id>.execute-api.us-east-1.amazonaws.com/api/analisar \
  -H "Content-Type: application/json" -d @requisicao.json
```

Resposta: `contagem`, `divergencias`, valores lidos por cada serviço (`textract`, `oraculo`), `analise_texto` e `resumo`.

## Como rodar

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install boto3 chalice pytest
pip install -r requirements.txt
pytest                      # testes unitários
chalice local               # API local em http://127.0.0.1:8000
chalice deploy              # publica na AWS
```

Requer credenciais AWS configuradas e acesso aos modelos no Bedrock. A política IAM usada está em `.chalice/policy-dev.json`.

## Estrutura

| Pasta/arquivo | Conteúdo |
|---|---|
| `app.py` | Rotas do Chalice |
| `chalicelib/` | Textract, oráculo (Bedrock), comparador, Comprehend, resumo, PDF |
| `tests/` | Testes unitários do comparador |
| `avaliacao/` | Gabarito, cenários degradados, injeção de falhas e resultados |
| `dados/` | PDF de teste (página 3 do release do BTG Pactual, 3T26) |

## Avaliação

Gabarito manual de 8 campos, conferido no texto do PDF.

### Acurácia por serviço em documentos degradados

| Cenário | Textract | Oráculo | Concordância |
|---|---|---|---|
| Original | 8/8 | 8/8 | 8/8 |
| Baixa resolução (metade) | 4/8 | 8/8 | 4/8 |
| Desfoque | 1/8 | 7/8 | 1/8 |
| JPEG de baixa qualidade | 4/8 | 8/8 | 4/8 |

### Injeção de falhas (detecção pelo comparador)

| Tipo de falha | Detectadas |
|---|---|
| Erro de leitura só no Textract | 8/8 |
| Erro de leitura só no oráculo | 8/8 |
| Omissão do Textract | 8/8 |
| Erro igual nos dois (correlacionado) | 0/8 |
| Alarme falso (formatos diferentes, valores corretos) | 0/8 |

Leitura dos resultados:
- O Textract se mostrou frágil a imagens ruins; o oráculo, mais robusto.
- Quando o Textract erra, a concordância cai junto: a divergência funciona como alarme.
- **Limite do método:** se os dois serviços erram do mesmo jeito, o comparador não percebe.
- É uma avaliação descritiva (um documento, 8 campos, 4 cenários), não estatística.

## Decisões de projeto

- **Tolerância zero** na comparação numérica: são números financeiros, então qualquer diferença é divergência. A normalização trata `10.812` e `10812` como iguais, `(708.320)` como negativo e `-` como zero.
- **PyMuPDF trocado por pypdfium2 + Pillow:** o pacote com PyMuPDF chegou a 110,8 MB, acima do limite de 50 MB do Lambda.
- **Política IAM explícita** (`autogen_policy: false`), porque o Chalice só deduz permissões a partir do `app.py`.
- Tempo de resposta medido na nuvem: cerca de 7 s por análise, abaixo do limite de 29 s do API Gateway.

## Limitações

- Analisa **uma página por requisição**; os campos e rótulos são os da tabela de indicadores do release.
- O Comprehend retorna sentimento NEUTRAL para textos financeiros formais, então informa o tom do texto, não se o resultado foi bom ou ruim.
- Algumas entidades do tipo quantidade trazem linhas inteiras da tabela.
- Os modelos Claude e GPT não estavam liberados na conta durante o desenvolvimento; usou-se o Kimi K3.1 (Nova Lite foi usado nos experimentos iniciais).
- A API não tem autenticação (uso acadêmico). Não deve ficar exposta.

## Trabalho futuro

- Processamento assíncrono com S3 para PDFs de várias páginas.
- Autenticação (API key ou Cognito).
- Localização automática da página de indicadores.
- Comparar diferentes modelos como oráculo.