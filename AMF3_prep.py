#!/usr/bin/env python3
# -*- coding: utf-8 -*-
class Asset:
    """
    A financial asset with name, current price, and dividend yield.

    Parameters
    ----------
    name : str
        The name of the asset.
    current_price : float
        The current price of the asset. Must be positive.
    dividend_yield : float
        The annualised dividend yield rate of the asset. Must be non-negative. 
        Default is 0.0.

    Attributes
    ----------
    name : str
        The name of the asset.
    current_price : float
        The current price of the asset.
    dividend_yield : float
        The annualised dividend yield rate of the asset.

    Raises
    ------
    ValueError
        If `current_price` is not positive.
    ValueError
        If `dividend_yield` is negative.
    """

    def __init__(self, name, current_price, dividend_yield = 0.0):
        if current_price <= 0:
            raise ValueError("current_price must be a positive number.")
        
        if dividend_yield < 0:
            raise ValueError("dividend_yield cannot be negative.")

        self.name = name
        self.current_price = current_price
        self.dividend_yield = dividend_yield
        
if __name__ == "__main__":
    asset = Asset("IAG", 293.35)