# Sistema de Conversão de PDF de Questões para Excel (.xlsx)

Aplicação modular de alta fidelidade desenvolvida em Python para recepção, interpretação, reconstrução e exportação estruturada de questões de múltipla escolha a partir de documentos PDF (digitais ou escaneados) para planilhas Excel (`.xlsx`), acompanhada de relatório de auditoria e interface web interativa.

---

## 1. Estrutura da Planilha Excel Gerada

O arquivo `.xlsx` gerado possui uma única planilha (`Questions`) contendo exatamente as seguintes 10 colunas, com formatação profissional, alinhamento ajustado e quebra automática de linha:

| Question Text | Question Type | Option 1 | Option 2 | Option 3 | Option 4 | Option 5 | Correct Answer | Time in seconds | Question Number |
|---|---|---|---|---|---|---|---|---|---|

- **`Question Text`**: Enunciado limpo e contínuo da questão (sem números de questão, letras de alternativas ou cabeçalhos).
- **`Question Type`**: Classificação automática baseada na contagem de gabaritos:
  - 1 alternativa correta → `Multiple Choice`
  - 2 ou mais alternativas corretas → `Checkbox`
- **`Option 1` a `Option 5`**: Conteúdo de cada alternativa (colunas não utilizadas permanecem vazias).
- **`Correct Answer`**: Posição numérica da alternativa correta (ex: `1`, `4` ou `1, 3` para questões com múltiplas respostas / `Checkbox`), garantindo correspondência direta com as colunas Option 1 a 5.
- **`Time in seconds`**: Tempo padrão definido em `60` segundos (configurável).
- **`Question Number`**: Número original da questão extraído do PDF (ex: `1`, `2`, `175`) para fins de rastreabilidade e auditoria.

---

## 2. Decisões Arquiteturais e Boas Práticas

O projeto foi construído sob os princípios **SOLID**, **Clean Code** e **Separation of Concerns**:

1. **Ordenação Espacial por Coordenadas (BBox Sorting) e Fallback de Leitura**:
   - PDFs complexos podem armazenar textos de cards e caixas de perguntas em streams ou camadas gráficas fora da ordem de leitura. O extrator utiliza geometria vetorial (`y0`, `x0`) via `PyMuPDF` para ordenar espacialmente todos os blocos no fluxo natural de leitura top-to-bottom antes do parsing, com fallback automático para `pypdf` caso o `PyMuPDF` esteja indisponível ou falhe.
2. **Máquina de Estados para Reconstrução entre Páginas (`DocumentParser`)**:
   - Questões divididas entre páginas (enunciado quebrado no rodapé, opções particionadas ou resposta isolada no topo da página seguinte) são rastreadas continuamente por uma máquina de estados com rastreamento de página inicial e final (`page_start`, `page_end`, `spans_pages`).
3. **Regex Line-Anchored para Prevenção de Falsos Positivos**:
   - Padrões de gabarito e alternativas são estritamente ancorados em início de linha (`^`) para evitar que menções textuais no meio de enunciados (como *"answers about"* ou *"key claims"*) corrompam o fluxo de extração.
4. **Camada de Abstração para OCR (`BaseOcrEngine`)**:
   - A interface plugável `BaseOcrEngine` inclui `TesseractOcrEngine` (via dependências opcionais `pytesseract`, `Pillow` e binário do Tesseract) e `MockOcrEngine` para testes, podendo ser estendida para outros motores. Quando um `ocr_engine` é injetado no `PdfExtractor` ou `PdfQuestionProcessor`, páginas com densidade textual inferior ao limiar configurado (`OCR_MIN_CHARS_PER_PAGE = 50`) acionam automaticamente o fallback de OCR.
5. **Sistema de Validação e Confiança (0.0 a 1.0)**:
   - Nenhuma informação é inventada. Se uma questão estiver incompleta ou sem resposta, é sinalizada como inconsistente (`UNRESOLVED`) no relatório detalhado sem quebrar o processamento do restante do documento.

---

## 3. Estrutura do Projeto

```text
pdf2Excel/
├── app/
│   ├── core/
│   │   ├── config.py             # Configurações centralizadas e constantes
│   │   └── models.py             # Modelos de domínio (Option, ExtractedQuestion, ExtractionReport)
│   ├── extractors/
│   │   ├── base.py               # Abstração de extratores e TextBlock/PageData
│   │   ├── pdf_extractor.py      # Extração vetorial com PyMuPDF e ordenação espacial
│   │   └── ocr_extractor.py      # Interface e implementações de OCR
│   ├── parsers/
│   │   ├── normalizer.py         # Limpeza de texto, união de hifenizações e remoção de headers
│   │   ├── question_detector.py  # Detecção de início de questões (Question X, Q1, 1.)
│   │   ├── option_detector.py    # Detecção e parsing de alternativas (A., A), a., 1.)
│   │   ├── answer_detector.py    # Detecção de respostas e classificação Multiple Choice / Checkbox
│   │   └── continuation_detector.py # Máquina de estados para reconstrução entre quebras de página
│   ├── validators/
│   │   └── question_validator.py # Validações de integridade e cálculo de confiança
│   ├── exporters/
│   │   ├── excel_exporter.py     # Geração do arquivo .xlsx estrito
│   │   └── report_exporter.py    # Geração dos relatórios em Markdown e JSON
│   ├── pipeline/
│   │   └── processor.py          # Orquestrador ponta a ponta
│   └── ui/
│       ├── web_app.py            # Servidor FastAPI com endpoints REST e download
│       └── static/
│           └── index.html        # Interface web moderna com Tailwind CSS e drag-and-drop
├── tests/
│   ├── conftest.py               # Fixtures de teste do pytest
│   └── test_scenarios.py         # Suite completa com 11 testes automatizados
├── input/                        # Diretório local para PDFs de entrada (ignorado pelo Git)
├── output/                       # Diretório local para arquivos gerados (ignorado pelo Git)
├── .gitignore                    # Regras de arquivos ignorados pelo Git
├── main.py                       # Ponto de entrada (CLI e Web)
├── requirements.txt              # Dependências do projeto
└── README.md                     # Documentação completa
```

---

## 4. Instalação

Requer **Python 3.9+**.

```bash
# Clonar ou navegar até a pasta do projeto
cd pdf2Excel

# (Opcional) Criar e ativar ambiente virtual
python -m venv .venv

# Instalar as dependências
python -m pip install -r requirements.txt
```

> **OCR opcional:** Para habilitar OCR com `TesseractOcrEngine`, instale também `pytesseract`, `Pillow` e o binário do Tesseract no sistema operacional.

---

## 5. Como Executar

### 5.1 Linha de Comando (CLI)

Para converter qualquer arquivo PDF diretamente pelo terminal:

```bash
# Conversão padrão (gera <arquivo>_questoes.xlsx e <arquivo>_relatorio.md/.json na pasta do PDF)
python main.py input/seu_arquivo.pdf

# Especificando caminhos personalizados para o Excel e Relatórios:
python main.py input/seu_arquivo.pdf -o output/resultado.xlsx -r output/relatorio
```

Ao término, o sistema exibirá o resumo no console e gerará (por padrão `<arquivo>_questoes.xlsx` e `<arquivo>_relatorio.md`/`.json` na mesma pasta do PDF de entrada quando `-o` e `-r` não são informados):
- O arquivo `.xlsx` formatado
- O relatório em `.md` (Markdown legível)
- O relatório em `.json` (Estruturado para integrações)

### 5.2 Interface Web Interativa

Para iniciar o servidor web:

```bash
python main.py --ui

# Opcionalmente, definindo host e porta (padrões: 127.0.0.1 e 8000):
python main.py --ui --host 127.0.0.1 -p 8000
```

Ou simplesmente execute `python main.py` sem argumentos.

Acesse no navegador:
```text
http://127.0.0.1:8000
```

A interface web oferece:
- Upload por arrastar e soltar (drag & drop) ou seletor de arquivos.
- Indicador visual de progresso do envio e processamento.
- Cards informativos com contagem de páginas, questões encontradas, exportadas, inconsistências e quebras de página reconstruídas.
- Tabela interativa com prévia de todas as questões, alternativas, gabaritos e badges de confiança.
- Botões de download instantâneo para:
  - **Excel (`.xlsx`)**
  - **Relatório (`.md`)**
  - **Relatório (`.json`)**

---

## 6. Testes Automatizados

A suíte de testes cobre integralmente os 10 cenários especificados e o teste de conformidade da planilha:

```bash
python -m pytest tests/ -v
```

### Cenários cobertos:
1. **Teste 1 — Questão simples**: 4 opções, 1 resposta (`Multiple Choice`, `Time=60`).
2. **Teste 2 — Questão com 5 alternativas**: Suporte a 5 alternativas completas.
3. **Teste 3 — Questão com múltiplas respostas**: Respostas múltiplas (`Checkbox`, ex: `1, 3`).
4. **Teste 4 — Questão dividida entre páginas**: Enunciado na página N e alternativas na página N+1.
5. **Teste 5 — Alternativa dividida entre páginas**: Texto de uma alternativa particionado na quebra de página.
6. **Teste 6 — PDF com cabeçalho e rodapé**: Parser remove e ignora artefatos de paginação e cabeçalhos.
7. **Teste 7 — Resposta inválida**: Gabarito referenciando opção inexistente é sinalizado em auditoria.
8. **Teste 8 — Questão sem resposta**: Sinalizada como `UNRESOLVED` sem interromper o restante do lote.
9. **Teste 9 — PDF escaneado (OCR)**: Ativação do fluxo de OCR sob baixa densidade textual.
10. **Teste 10 — Padrões variados de alternativas**: Valida `A)` e `a.` na suíte de testes (o parser também suporta `A.`, `(A)`, `[A]`, `1.` e `1)`).
11. **Teste 11 — Conformidade estrita do Excel**: Validação dos cabeçalhos, tipos e coluna `Question Number`.

---

## 7. Referência de Validação em Documento Real

Métricas obtidas durante validação com um PDF real de certificação (63 páginas, 175 questões), **não versionado no repositório**:

- **Total de páginas processadas:** 63
- **Total de questões identificadas:** 175 de 175 (100% de cobertura)
- **Questões que atravessaram páginas:** 42 (reconstruídas com sucesso)
- **Inconsistências críticas:** 0
- **Taxa de fidelidade:** 100%
