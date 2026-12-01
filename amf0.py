# -*- coding: utf-8 -*-
"""
Spyder Editor

This is a temporary script file.
"""

from math import sqrt, log, exp
from statistics import NormalDist

def black_scholes_call_value(exercise_price, maturity_time, 
                             current_price, interest_rate,
                             volatility):
    d1 = 1/(volatility * sqrt(maturity_time)) * (log(current_price/exercise_price) +
                                             (interest_rate+volatility**2) * maturity_time)
    d2 = d1 - volatility*sqrt(maturity_time)
    dist = NormalDist(0,1)
    C = dist.cdf(x=d1) * current_price - dist.cdf(x=d2) * exercise_price * exp(-interest_rate * maturity_time)
    print(C)

black_scholes_call_value(93, 0.54, current_price=84, interest_rate=0.039, volatility=0.24)
    