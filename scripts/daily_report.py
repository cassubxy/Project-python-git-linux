#!/usr/bin/env python3
"""
Script de génération de rapport journalier
Exécuté automatiquement par cron à 20h00 chaque jour
"""

import sys
from pathlib import Path
import pandas as pd
import yfinance as yf
from datetime import datetime
import os

# Ajouter le chemin du projet
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

from utils.logger import setup_logger

logger = setup_logger('daily_report')

def generate_daily_report(symbols, output_dir='reports'):
    """
    Génère un rapport journalier avec volatilité, return et max drawdown
    
    Args:
        symbols: Liste des symboles d'actifs
        output_dir: Dossier de sauvegarde des rapports
    """
    # Créer le dossier s'il n'existe pas
    os.makedirs(output_dir, exist_ok=True)
    
    date_str = datetime.now().strftime('%Y-%m-%d')
    report_lines = [
        "=" * 60,
        f"RAPPORT JOURNALIER - {date_str}",
        "=" * 60,
        ""
    ]
    
    logger.info(f"Génération du rapport pour {len(symbols)} actifs")
    
    for symbol in symbols:
        try:
            logger.info(f"Traitement de {symbol}")
            
            # Télécharger les données de la journée
            data = yf.download(symbol, period='1d', interval='5m', progress=False)
            
            if data.empty:
                logger.warning(f"Aucune donnée pour {symbol}")
                report_lines.append(f"{symbol}: Données non disponibles\n")
                continue
            
            # Calculs
            open_price = float(data['Open'].iloc[0])
            close_price = float(data['Close'].iloc[-1])
            high_price = float(data['High'].max())
            low_price = float(data['Low'].min())
            
            # Return journalier
            daily_return = ((close_price - open_price) / open_price) * 100
            
            # Volatilité intraday
            returns = data['Close'].pct_change().dropna()
            volatility = float(returns.std() * 100) if len(returns) > 0 else 0
            
            # Max drawdown
            cummax = data['Close'].cummax()
            drawdown = (data['Close'] - cummax) / cummax
            max_drawdown = float(drawdown.min() * 100)
            
            # Ajouter au rapport
            report_lines.extend([
                f"{symbol}:",
                f"  Prix d'ouverture: ${open_price:.2f}",
                f"  Prix de clôture: ${close_price:.2f}",
                f"  Plus haut: ${high_price:.2f}",
                f"  Plus bas: ${low_price:.2f}",
                f"  Return journalier: {daily_return:.2f}%",
                f"  Volatilité intraday: {volatility:.2f}%",
                f"  Max Drawdown: {max_drawdown:.2f}%",
                ""
            ])
            
            logger.info(f"{symbol} traité avec succès")
            
        except Exception as e:
            logger.error(f"Erreur pour {symbol}: {str(e)}")
            report_lines.append(f"{symbol}: Erreur - {str(e)}\n")
    
    # Sauvegarder le rapport
    report_text = "\n".join(report_lines)
    filepath = os.path.join(output_dir, f"report_{date_str}.txt")
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(report_text)
    
    logger.info(f"Rapport sauvegardé: {filepath}")
    print(report_text)

if __name__ == "__main__":
    # Liste des actifs à surveiller
    SYMBOLS = ["BTC-USD", "ETH-USD", "AAPL", "MSFT", "ENGI.PA"]
    
    try:
        generate_daily_report(SYMBOLS)
    except Exception as e:
        logger.error(f"Erreur lors de la génération du rapport: {str(e)}")
        sys.exit(1)