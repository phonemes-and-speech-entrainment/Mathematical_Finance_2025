#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Mar  5 16:48:47 2025

@author: mariaoanacucu
"""

import csv
import numpy as np

def read_stock_prices(csv_filename: str, stock: str, *, stock_field: str, 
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
    prices : numpy.ndarray
        A numpy array of stock prices (as floats) for the given stock, 
        in the order they appear in the CSV file.
    """
    prices = []
    
    with open(csv_filename, mode='r', newline='') as csv_file:
        csv_reader = csv.DictReader(csv_file)
        for row in csv_reader:
            if row.get(stock_field) == stock:
                try:
                    price = float(row.get(price_field, 0))
                    prices.append(price)
                except (ValueError, TypeError):
                    continue
    
    return np.array(prices)

read_stock_prices("stock_data_prep_1.csv", "AAPL", price_field="High", 
                  stock_field="Symbol")
