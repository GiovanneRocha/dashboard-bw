import os
import pandas as pd
import dash
import dash_bootstrap_components as dbc
from dash import html, dcc, Input, Output, dash_table
from data_pipeline import load_curated_cached, build_curated, generate_fake

# ======== Load data ========
df = load_curated_cached()
if df.empty:
    df = generate_fake()  # fallback enquanto você não subir os arquivos

# Campos padrão
DIM_CLIENTE = 'cliente' if 'cliente' in df.columns else None
DIM_PRODUTO = 'produto' if 'produto' in df.columns else None
DIM_PLANTA  = 'planta' if 'planta' in df.columns else None
DIM_REGIAO  = 'regiao' if 'regiao' in df.columns else None
DATE_COL    = 'data' if 'data' in df.columns else None

MEASURES = {
    'receita_total': lambda x: x['receita'].sum() if 'receita' in x else 0.0,
    'margem_valor':  lambda x: x['margem_valor'].sum() if 'margem_valor' in x else 0.0,
    'margem_pct':    lambda x: (x['margem_valor'].sum()/x['receita'].sum()) if ('margem_valor' in x and 'receita' in x and x['receita'].sum()!=0) else 0.0,
    'volume':        lambda x: x['quantidade'].sum() if 'quantidade' in x else 0.0,
    'ticket_medio':  lambda x: (x['receita'].sum()/x['quantidade'].sum()) if ('receita' in x and 'quantidade' in x and x['quantidade'].sum()!=0) else 0.0,
}

def kpi_card(label, id_value, id_delta=None):
    return dbc.Col(
        html.Div([
            html.Div(label, className='label'),
            html.Div(id=id_value, className='value'),
            (html.Div(id=id_delta, className='delta') if id_delta else None)
        ], className='kpi'),
        md=3, sm=6, xs=12
    )

app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP], suppress_callback_exceptions=True)
app.title = 'Dashboard BW — Villares'

# ======== Layout ========
app.layout = dbc.Container([
    html.Div([
        html.Div([
            html.H4('Dashboard Comercial / Produção', style={'margin':0, 'fontWeight':'700'}),
            html.Div('Atualizado a cada carga de dados (Excel + SAP BW)', className='footer-note')
        ]),
        html.Div([
            dbc.Button('Reprocessar Dados', id='btn-rebuild', color='light', size='sm',
                       style={'color':'#045494', 'fontWeight':'600'})
        ])
    ], className='header'),

    dbc.Row([
        # Sidebar (Filtros)
        dbc.Col([
            html.Div([
                html.H6('Filtros', style={'fontWeight':'700'}),
                (dcc.DatePickerRange(
                    id='flt-date',
                    display_format='DD/MM/YYYY',
                    start_date=df[DATE_COL].min() if DATE_COL else None,
                    end_date=df[DATE_COL].max() if DATE_COL else None
                ) if DATE_COL else html.Div('Sem coluna de data')),
                html.Hr(),
                (dcc.Dropdown(
                    id='flt-cliente',
                    options=sorted([{"label": c, "value": c} for c in df[DIM_CLIENTE].dropna().unique()]),
                    multi=True, placeholder='Cliente'
                ) if DIM_CLIENTE else None),
                (dcc.Dropdown(
                    id='flt-produto',
                    options=sorted([{"label": c, "value": c} for c in df[DIM_PRODUTO].dropna().unique()]),
                    multi=True, placeholder='Produto'
                ) if DIM_PRODUTO else None),
                (dcc.Dropdown(
                    id='flt-planta',
                    options=sorted([{"label": c, "value": c} for c in df[DIM_PLANTA].dropna().unique()]),
                    multi=True, placeholder='Planta'
                ) if DIM_PLANTA else None),
                (dcc.Dropdown(
                    id='flt-regiao',
                    options=sorted([{"label": c, "value": c} for c in df[DIM_REGIAO].dropna().unique()]),
                    multi=True, placeholder='Região'
                ) if DIM_REGIAO else None),
            ], className='card sidebar')
        ], md=3),

        # Main content
        dbc.Col([
            dbc.Row([
                kpi_card('Receita (R$)', 'kpi-receita'),
                kpi_card('Margem (R$)', 'kpi-margem'),
                kpi_card('Margem (%)', 'kpi-margem-pct'),
                kpi_card('Ticket Médio (R$)', 'kpi-ticket'),
            ], className='mb-2'),

            dbc.Row([
                dbc.Col(html.Div([
                    html.H6('Receita por Mês', style={'fontWeight':'700'}),
                    dcc.Graph(id='chart-temporal', config={'displaylogo': False})
                ], className='card'), md=6),
                dbc.Col(html.Div([
                    html.H6('Top Clientes por Receita', style={'fontWeight':'700'}),
                    dcc.Graph(id='chart-top-clientes', config={'displaylogo': False})
                ], className='card'), md=6),
            ]),

            dbc.Row([
                dbc.Col(html.Div([
                    html.H6('Receita por Produto', style={'fontWeight':'700'}),
                    dcc.Graph(id='chart-produto', config={'displaylogo': False})
                ], className='card'), md=6),
                dbc.Col(html.Div([
                    html.H6('Detalhamento', style={'fontWeight':'700'}),
                    dash_table.DataTable(
                        id='tb-detalhe',
                        page_size=10,
                        style_table={'height':'380px','overflowY':'auto'},
                        style_cell={'fontSize':'12px', 'padding':'6px'},
                        export_format='csv'
                    )
                ], className='card'), md=6),
            ]),
        ], md=9),
    ], className='g-2')
], fluid=True)

# ======== Helpers ========
def apply_filters(data: pd.DataFrame, date_range, clientes, produtos, plantas, regioes):
    df_f = data.copy()
    if DATE_COL and date_range and date_range[0] and date_range[1]:
        start, end = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
        df_f = df_f[(df_f[DATE_COL] >= start) & (df_f[DATE_COL] <= end)]
    if DIM_CLIENTE and clientes:
        df_f = df_f[df_f[DIM_CLIENTE].isin(clientes)]
    if DIM_PRODUTO and produtos:
        df_f = df_f[df_f[DIM_PRODUTO].isin(produtos)]
    if DIM_PLANTA and plantas:
        df_f = df_f[df_f[DIM_PLANTA].isin(plantas)]
    if DIM_REGIAO and regioes:
        df_f = df_f[df_f[DIM_REGIAO].isin(regioes)]
    return df_f

# ======== Callbacks ========
@app.callback(
    Output('kpi-receita', 'children'),
    Output('kpi-margem', 'children'),
    Output('kpi-margem-pct', 'children'),
    Output('kpi-ticket', 'children'),
    Input('flt-date', 'start_date'),
    Input('flt-date', 'end_date'),
    Input('flt-cliente', 'value'),
    Input('flt-produto', 'value'),
    Input('flt-planta', 'value'),
    Input('flt-regiao', 'value'),
)
def update_kpis(start_date, end_date, c, p, pl, r):
    date_range = (start_date, end_date)
    dff = apply_filters(df, date_range, c, p, pl, r)
    rec = MEASURES['receita_total'](dff)
    mar = MEASURES['margem_valor'](dff)
    mpct = MEASURES['margem_pct'](dff)
    tkt = MEASURES['ticket_medio'](dff)
    def br_money(v):
        return f'R$ {v:,.0f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
    return (br_money(rec), br_money(mar), f'{mpct*100:,.1f}%'.replace(',', 'X').replace('.', ',').replace('X', '.'), br_money(tkt))

@app.callback(
    Output('chart-temporal', 'figure'),
    Output('chart-top-clientes', 'figure'),
    Output('chart-produto', 'figure'),
    Output('tb-detalhe', 'data'),
    Output('tb-detalhe', 'columns'),
    Input('flt-date', 'start_date'),
    Input('flt-date', 'end_date'),
    Input('flt-cliente', 'value'),
    Input('flt-produto', 'value'),
    Input('flt-planta', 'value'),
    Input('flt-regiao', 'value'),
)
def update_charts(start_date, end_date, c, p, pl, r):
    import plotly.express as px
    date_range = (start_date, end_date)
    dff = apply_filters(df, date_range, c, p, pl, r)
    if 'mes' in dff.columns and 'receita' in dff.columns and not dff.empty:
        tmp = dff.groupby('mes', as_index=False)['receita'].sum().sort_values('mes')
        fig_time = px.line(tmp, x='mes', y='receita', markers=True, color_discrete_sequence=['#045494'])
        fig_time.update_layout(margin=dict(l=10,r=10,t=10,b=10), xaxis_title='', yaxis_title='Receita (R$)')
    else:
        fig_time = px.line()
    if ('cliente' in dff.columns) and ('receita' in dff.columns) and (not dff.empty):
        topc = dff.groupby('cliente', as_index=False)['receita'].sum().sort_values('receita', ascending=False).head(10)
        fig_top = px.bar(topc, x='receita', y='cliente', orientation='h', color_discrete_sequence=['#387db4'])
        fig_top.update_layout(margin=dict(l=10,r=10,t=10,b=10), xaxis_title='Receita (R$)', yaxis_title='')
    else:
        fig_top = px.bar()
    if ('produto' in dff.columns) and ('receita' in dff.columns) and (not dff.empty):
        pro = dff.groupby('produto', as_index=False)['receita'].sum().sort_values('receita', ascending=False).head(10)
        fig_prod = px.bar(pro, x='produto', y='receita', color_discrete_sequence=['#4a83b6'])
        fig_prod.update_layout(margin=dict(l=10,r=10,t=10,b=10), xaxis_title='', yaxis_title='Receita (R$)')
    else:
        fig_prod = px.bar()
    cols_show = [c for c in ['data','cliente','produto','planta','regiao','quantidade','receita','custo','margem_valor','margem_pct','ticket_medio'] if c in dff.columns]
    if not dff.empty:
        sort_col = 'data' if 'data' in dff.columns else dff.columns[0]
        tbl = dff.sort_values(sort_col, ascending=False)
    else:
        tbl = dff
    tbl = tbl[cols_show].head(1000) if cols_show else dff.head(500)
    columns = [{'name': c, 'id': c} for c in tbl.columns]
    return fig_time, fig_top, fig_prod, tbl.to_dict('records'), columns

@app.callback(
    Output('btn-rebuild', 'children'),
    Input('btn-rebuild', 'n_clicks'),
    prevent_initial_call=True
)
def rebuild_dataset(n):
    build_curated()
    return 'Reprocessado!'

if __name__ == '__main__':
    app.run_server(debug=True, host='0.0.0.0', port=int(os.environ.get('PORT', 8050)))
