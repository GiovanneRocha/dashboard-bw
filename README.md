# Dashboard BW — Villares (Python + Dash)

Dashboard interativo (estilo Power BI) para análise de dados a partir de **Excel** e **SAP BW**.

## Recursos
- Filtros laterais (Data, Cliente, Produto, Planta, Região).
- KPIs: Receita, Margem (R$), Margem (%), Ticket Médio.
- Gráficos: série temporal por mês, Top Clientes, Receita por Produto.
- Tabela detalhada com exportação CSV.
- Tema com as cores oficiais da Villares.

## Estrutura
````
dashboard-bw-villares/
├─ app.py
├─ data_pipeline.py
├─ configs/
│  └─ .env.example
├─ data/
│  ├─ excel/
│  ├─ sap_bw/
│  └─ curated/
├─ assets/
│  └─ style.css
├─ requirements.txt
├─ .gitignore
└─ README.md
````

## Como rodar
```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
python app.py
# Acesse http://localhost:8050
```

> Se as pastas `data/` estiverem vazias, o app usa **dados fictícios** para validação do layout.

## Integração de dados
1. Excel: coloque arquivos `.xlsx` em `data/excel/`.
2. SAP BW (mais simples para iniciar): exporte a Query em CSV/XLSX e salve em `data/sap_bw/`.
3. Clique em Reprocessar Dados no topo para reconstruir o dataset consolidado.

### Conexão direta RFC (opcional)
- Requer SAP NetWeaver RFC SDK instalado.
- Instale `pyrfc` somente após configurar o SDK (variáveis `SAPNWRFC_HOME`, etc.).
- Depois criamos uma função `load_sap_bw_rfc()` para coletar da sua InfoQuery/Provider.

## Ajustes de mapeamento de colunas
Edite `normalize_columns()` em `data_pipeline.py` para padronizar nomes dos seus campos reais (ex.: `data_emissao -> data`, `valor -> receita`).

## Dicas
- Use o botão Reprocessar Dados após trocar arquivos.
- As medidas estão em `MEASURES` no `app.py` e em `compute_measures()` no `data_pipeline.py`.
- Cores e estilos no `assets/style.css`.

