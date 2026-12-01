# -*- coding: utf-8 -*-
"""
Created on Thu Feb 20 10:17:15 2025

@author: mxc1218
"""

from math import sqrt, exp, log
from statistics import NormalDist

def black_scholes_theta(exercise_price, maturity_time, *, interest_rate,
                        current_price, volatility,
                        option_type, dividend_yield = 0.0):
    """This function calculates the variation of the price of an option, 
    for either a call or a put option
    
    Parameters:
   
    exercise_price = the exercise price of the option,
    maturity_time =  the time till maturity of the option (in years)
    current_pric = the current price of the underlying asset,
    dividend_yield = the annualised dividend yield of the underlying asset, \
        with default value 0.0
    interest_rate = the annualised risk-free interest rate
    option_type =  the option type (either 'call' or 'put')
    volatility = the annualised volatility of the underlying asset price

    Returns:
    
    theta = the value of the variation of the derivative."""

    d1 = 1/(volatility * sqrt(maturity_time)) * \
        (log(current_price / exercise_price) + \
         (interest_rate + (volatility ** 2)/2) * maturity_time)
    d2 = d1 - volatility * sqrt(maturity_time)
    distribution = NormalDist(0,1)
    little_phi_d1 = distribution.pdf(x = d1)
 
    if option_type == "call":
       big_phi_d1 = distribution.cdf(x = d1)
       big_phi_d2 = distribution.cdf(x = d2)
       theta = exp(-dividend_yield * maturity_time) * current_price * \
             (-(little_phi_d1 * volatility) /(2 * sqrt(maturity_time) + \
             dividend_yield * big_phi_d1)) - \
             exp(-interest_rate * maturity_time)* \
             interest_rate * exercise_price  * big_phi_d2
                
    if option_type == "call":
        
       big_phi_minus_d1 = distribution.cdf(x = -d1)
       big_phi_minus_d2 = distribution.cdf(x = -d2)
       theta = exp(-dividend_yield * maturity_time) * current_price * \
             (-(little_phi_d1 * volatility) /2 * sqrt(maturity_time) + \
             dividend_yield * big_phi_minus_d1) - \
             exp(-interest_rate * maturity_time)* \
             interest_rate * exercise_price  * big_phi_minus_d2
        
    return theta
    
black_scholes_theta(223, 1.9, interest_rate=0.08, current_price=140,
                    volatility=0.2, option_type="call", dividend_yield=0.043)