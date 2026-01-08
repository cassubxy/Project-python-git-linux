import pandas as pd 
import numpy as np 

def compute_metrics(portfolio_values):
    series = pd.Series(portfolio_values, dtype="float64").dropna()
    
    returns = series.pct_change().dropna()
    
    cumulative = series / series.iloc[0]
    running_max = cumulative.cummax()
    drawdown = (cumulative - running_max) / running_max
    
    sharpe = (
        (returns.mean() * 252) /
        (returns.std() * np.sqrt(252))
        if returns.std() > 0 else 0
    )
    
    return {
        "Total Return": f"{(series.iloc[-1]/series.iloc[0]-1)*100:.2f}%",  
        "Volatility": f"{returns.std()*np.sqrt(252)*100:.2f}%",            
        "Sharpe Ratio": f"{sharpe:.2f}",                                  
        "Max Drawdown": f"{drawdown.min()*100:.2f}%"                       
    }