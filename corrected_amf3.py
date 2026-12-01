#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Apr  3 16:10:03 2025

@author: mariaoanacucu
"""

from math import log, exp, sqrt
from random import gammavariate, normalvariate

class Asset:
    def __init__(self, name, current_price, dividend_yield=0.0):
        if current_price <= 0:
            raise ValueError("current_price must be a positive number.")
        if dividend_yield < 0:
            raise ValueError("dividend_yield cannot be negative.")
        
        self.name = name
        self.current_price = current_price
        self.dividend_yield = dividend_yield
        
class VarianceGammaAsset(Asset):
    def simulate_path(self, final_time, time_steps, *, interest_rate, nu, sigma, theta):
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
        delta = final_time / time_steps
        drift = (self.interest_rate - self.dividend_yield + omega) * delta
        output = [self.current_price]
        
        for _ in range(time_steps):
            price = output[-1]
            y = gammavariate(delta / self.nu, self.nu)
            z = normalvariate(0, 1)  # Standard normal variable
            sim_price = exp(drift + self.theta * y + self.sigma * z * sqrt(y)) * price
            output.append(sim_price)
            
        return output
