# -*- coding: utf-8 -*-
"""
Created on Thu Apr  3 09:25:47 2025

@author: mxc1218
"""
from math import log, exp, sqrt
from random import gammavariate, normalvariate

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
        
        
class VarianceGammaAsset(Asset):
    
    def simulate_path(self, final_time, time_steps, *, interest_rate, nu,
                       sigma, theta):
        """
        Simulates trajectory of asset price variation.

        Parameters
        ----------
        final_time : float
            The final time of the simulation.
        time_steps : int
            The number of times n for the simulation.
        interest_rate : float
            The risk_free interest rate.
        nu, sigma, theta : float
            Parameters of the underlying gamma process used in the simulation.

        Raises
        ------
        ValueError
            If 'x' is greater than 1.
        
        Returns
        -------
        output : list
            A list of asset prices simulated at every time step.
            
        """
        
        self.final_time = final_time
        self.time_steps = time_steps
        self.interest_rate = interest_rate
        self.nu = nu
        self.sigma = sigma 
        self.theta = theta
        
        x = self.theta * self.nu + ((self.sigma**2) * self.nu) / 2
        if x >= 1:
            raise ValueError('x should be smaller than 1.')
            
        omega = log(1 - x) / self.nu
        delta = self.final_time / self.time_steps
        drift = (self.interest_rate - self.dividend_yield + omega) * delta
        output = [self.current_price]
        
        for _ in range(self.time_steps):
            price = output[-1]
            y = gammavariate( (delta / self.nu), self.nu)
            z = normalvariate()
            sim_price = exp(drift + self.theta * y + self.sigma * z * sqrt(y)) * price
            output.append(sim_price)
            
        return output

if __name__ == "__main__":
    asset = Asset("IAG", 293.35)
            
if __name__ == "__main__":
    asset = VarianceGammaAsset("LLOY", 70.61, 0.01)
    asset.simulate_path(1, 2, interest_rate=0.2, nu=0.1, sigma=0.2, theta=0.05)
           
            