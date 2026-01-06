import yfinance as yf
import pandas as pd
import streamlit as st

@st.cache_data(ttl=300)
def get_live_price(symbol):
    try:
        live_data = yf.download(symbol, period="1d", interval="1m", auto_adjust=True, progress=False)
        if not live_data.empty:
            #return float(live_data['Close'].iloc[-1])
            return float(live_data['Close'].values[-1])
    except:
        pass
    return None

def load_data(symbol, period):
    data = yf.download(
        symbol,
        period=period,
        interval="1d",
        auto_adjust=True,
        progress=False
    )
    data = data[['Open', 'High', 'Low', 'Close', 'Volume']].dropna()
    return data

def load_multi_asset(symbols, period="1y"):
    all_data = pd.DataFrame()
    
    for symbol in symbols:
        try:
            df = yf.download(symbol, period=period, interval="1d", auto_adjust=True, progress=False)
            
            # Gérer le cas où yfinance retourne un DataFrame ou une Series
            if not df.empty:
                if 'Close' in df.columns:
                    all_data[symbol] = df['Close']
                elif isinstance(df, pd.Series):
                    all_data[symbol] = df
                else:
                    # Si c'est un MultiIndex (plusieurs colonnes)
                    all_data[symbol] = df['Close'] if 'Close' in df else df.iloc[:, 3]
        except Exception as e:
            print(f"Erreur lors du chargement de {symbol}: {e}")
            continue
    
    if all_data.empty:
        return pd.DataFrame()
    
    # Supprimer les lignes avec des NaN
    all_data = all_data.dropna()
    return all_data