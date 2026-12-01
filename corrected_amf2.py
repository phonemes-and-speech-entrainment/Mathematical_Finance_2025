# -*- coding: utf-8 -*-
"""
Created on Thu Mar 13 09:06:43 2025

@author: mxc1218
"""

import csv
import matplotlib.pyplot as plt
from math import log
from statistics import NormalDist, stdev, mean

def read_stock_prices(csv_filename: str, stock: str, stock_field: str, 
                      price_field: str):
    """
    Reads prices from a CSV file and returns them for a given stock.

    Parameters
    ----------
    csv_filename : str
        The name of the CSV file containing stock data.
    stock : str
        The name of the stock to filter for.
    stock_field : str
        The field name in the CSV file representing stock names.
    price_field : str
        The field name in the CSV file representing stock prices.

    Returns
    -------
    prices : list
        A list of stock prices (as floats) for the given stock, 
        in the order they appear in the CSV file.
    """
    prices = []
    
    with open(csv_filename, mode='r', newline='') as csv_file:
        csv_reader = csv.DictReader(csv_file)
        for row in csv_reader:
            if row.get(stock_field) == stock:
                price = float(row.get(price_field, 0))
                prices.append(price)

    
    return prices


def qq_plot(csv_filename: str, stock: str, plot_filename: str, *, 
             stock_field: str, price_field: str):
    """
    Create quantile-quantile plot of log-returns of stock prices.
    
    Parameters
    ----------
    csv_filename : str
        The name of the CSV file containing stock data.
    stock : str
        The name of the stock to filter for.
    plot_filename : str
        The name of the plot to be saved.
    stock_field : str
        The field name in the CSV file representing stock names.
    price_field : str
        The field name in the CSV file representing stock prices.

    Raises
    ------
    ValueError : 
        If stock prices are non-positive numbers.
    """
    # RL corrected indentation and spacing in docstring above
    prices = read_stock_prices(csv_filename, stock, stock_field,
                               price_field)
    
    n = len(prices)
    
    for i in range(n):
        if prices[i] <= 0: # RL corrected condition
            raise ValueError(f'{prices[i] = } must be positive.')
            
    returns = []
    
    for i in range(1,n):
        returns.append(log(prices[i] / prices[i-1]))
        

    mean_return = mean(returns)
    s = stdev(returns)
    standard_returns = []
    
    #Not all numbers produced by this expression are between 0 and 1!
    for i in range(n-1):
        standard_returns.append((returns[i] - mean_return) / s)
        
             
    standard_returns.sort()
    
    quantiles = []
    inv_normaldist = []
    
    for i in range(1, len(standard_returns)): # RL corrected loop
        distribution = NormalDist(0,1)
        # if 0 < standard_returns[i] < 1: # RL commented out
        # RL overridden appended value in line below
        quantiles.append(standard_returns[i])
        inv_normaldist.append(distribution.inv_cdf(p = i / (n-1)))
    
    fig, ax = plt.subplots()
    # RL override values in line below
    ax.scatter(inv_normaldist, quantiles)
    # RL corrected plot in line below
    ax.plot([quantiles[0], quantiles[-1]],
            [quantiles[0], quantiles[-1]], 
            color = 'red', )
    
    ax.set_title('Quantile-quantile plot for MSFT')
    ax.set_xlabel('Theoretic quantiles')
    ax.set_ylabel('Data quantiles')
    
    fig.savefig(plot_filename)
    
if __name__ == "__main__": # RL added if block
    qq_plot('stock_data_1.csv', 'MSFT', 'QQ plot 1.svg', 
            stock_field='Stock symbol', price_field='Open')        
    
        
        
        
    
    
