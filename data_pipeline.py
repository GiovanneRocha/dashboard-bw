import os
import glob
import pandas as pd
from datetime import datetime

DATA_DIR = 'data'
EXCEL_DIR = os.path.join(DATA_DIR, 'excel')
SAP_DIR = os.path.join(DATA_DIR, 'sap_bw')
CURATED_DIR = os.path.join(DATA_DIR, 'curated')
os.makedirs(CURATED_DIR, exist_ok=True)

def _read_all_excels(path_pattern: str) -> pd.DataFrame:
    files = glob.glob(path_pattern, recursive=True)
    frames = []
    for f in files:
        try:
            df = pd.read_excel(f)
            df['__source_file'] = os.path.basename(f)
            frames.append(df)
        except Exception as e:
            print(f'[WARN] Falha lendo {f}: {e}')
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()

def _read_all_csvs(path_pattern: str) -> pd.DataFrame:
    files = glob.glob(path_pattern, recursive=True)
    frames = []
    for f in files:
        try:
            if f.lower().endswith('.csv'):
                df = pd.read_csv(f, sep=None, engine='python')
            else:
                df = pd.read_excel(f)
            df['__source_file'] = os.path.basename(f)
            frames.append(df)
        except Exception as e:
            print(f'[WARN] Falha lendo {f}: {e}')
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()

def load_excel_data() -> pd.DataFrame:
    return _read_all_excels(os.path.join(EXCEL_DIR, '**', '*.xlsx'))

def load_sap_exports() -> pd.DataFrame:
    return _read_all_csvs(os.path.join(SAP_DIR, '**', '*.*'))

def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    df = df.rename(columns={c: c.strip().lower().replace(' ', '_') for c in df.columns})
    aliases = {
        'data_emissao': 'data',
        'data_pedido': 'data',
        'cliente_nome': 'cliente',
        'produto_desc': 'produto',
        'valor': 'receita',
        'valor_receita': 'receita',
        'qtd': 'quantidade',
        'qtde': 'quantidade',
        'planta_nome': 'planta',
        'regional': 'regiao',
        'linha_produto': 'linha',
        'custo_total': 'custo',
    }
    for k, v in aliases.items():
        if k in df.columns and v not in df.columns:
            df = df.rename(columns={k: v})
    if 'data' in df.columns:
        df['data'] = pd.to_datetime(df['data'], errors='coerce')
        df['ano'] = df['data'].dt.year
        df['mes'] = df['data'].dt.to_period('M').dt.to_timestamp()
    return df

def compute_measures(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    for col in ['receita', 'custo', 'quantidade']:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0.0)
    if 'receita' in df.columns and 'custo' in df.columns:
        df['margem_valor'] = df['receita'] - df['custo']
        df['margem_pct'] = (df['margem_valor'] / df['receita']).replace([float('inf'), -float('inf')], 0).fillna(0.0)
    if 'receita' in df.columns and 'quantidade' in df.columns:
        df['ticket_medio'] = (df['receita'] / df['quantidade']).replace([float('inf'), -float('inf')], 0).fillna(0.0)
    return df

def build_curated() -> pd.DataFrame:
    excel = load_excel_data()
    sap = load_sap_exports()
    df = pd.concat([excel, sap], ignore_index=True)
    df = normalize_columns(df)
    df = compute_measures(df)
    curated_path = os.path.join(CURATED_DIR, 'dataset.parquet')
    if not df.empty:
        try:
            df.to_parquet(curated_path, index=False)
        except Exception as e:
            print(f'[WARN] Não foi possível salvar parquet: {e}')
    return df

def load_curated_cached() -> pd.DataFrame:
    curated_path = os.path.join(CURATED_DIR, 'dataset.parquet')
    if os.path.exists(curated_path):
        try:
            return pd.read_parquet(curated_path)
        except Exception:
            pass
    return build_curated()

def generate_fake(n=1000) -> pd.DataFrame:
    import numpy as np
    rng = np.random.default_rng(42)
    dates = pd.date_range('2023-01-01', '2025-09-01', freq='D')
    df = pd.DataFrame({
        'data': rng.choice(dates, size=n),
        'cliente': rng.choice(['AçoFlex', 'MetalSul', 'AçoBrasil', 'TuboMax', 'InoxLine'], size=n),
        'produto': rng.choice(['Barra', 'Chapa', 'Tubo', 'Fio'], size=n),
        'planta': rng.choice(['SBO', 'SUM', 'CWB'], size=n),
        'regiao': rng.choice(['Sudeste', 'Sul', 'Nordeste', 'Centro-Oeste'], size=n),
        'linha': rng.choice(['Premium', 'Standard'], size=n),
        'quantidade': rng.integers(1, 100, size=n).astype(float),
        'custo': rng.uniform(50, 500, size=n),
    })
    df['receita'] = df['quantidade'] * rng.uniform(80, 700, size=n)
    return compute_measures(normalize_columns(df))
