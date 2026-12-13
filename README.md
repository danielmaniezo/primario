# Primário

Jornal diário pessoal, montado todo dia pelo Claude e publicado aqui como catálogo OPDS para o KOReader (Kindle).

- Catálogo OPDS: https://danielmaniezo.github.io/primario/opds.xml
- Página: https://danielmaniezo.github.io/primario/

## Como funciona

1. A tarefa agendada gera `Primario_AAAA-MM-DD.epub`, `.pdf` e a capa `.jpg` em `edicoes/`.
2. Roda `python3 scripts/atualizar_catalogo.py`, que mantém as 14 edições mais recentes e regenera `opds.xml` e `index.html`.
3. Faz commit e push em `main`; o GitHub Pages publica em seguida.

## Leituras avulsas

EPUBs colocados em `leituras/` entram no catálogo (depois das edições) e nunca são podados. Para incluir um novo, basta salvar o arquivo lá e rodar o script.

## No Kindle (KOReader)

Pesquisa → Catálogo OPDS → `+` → nome "Primário", URL `https://danielmaniezo.github.io/primario/opds.xml`. Depois é só abrir o catálogo e baixar a edição do dia.
