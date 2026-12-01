# Mathematical Finance 2025

This repository contains coursework and supporting code from my **Advanced Mathematical Finance** course at the **University of Birmingham**, led by **Prof David Leppinen** and **Dr Robert Leek**.

## What is included

- **Black-Scholes exercises:** `amf0.py` calculates a call-option value, while `AMF1.py` works with option theta.
- **Stock-price analysis:** `AMF2.py`, `corrected_amf2.py`, and `AMF2_prep.py` contain CSV-reading and log-return/quantile-quantile plot exercises.
- **Asset modelling:** `AMF3.py`, `corrected_amf3.py`, and `AMF3_prep.py` define asset classes and explore simulating price paths with a Variance Gamma model.
- **Course test scripts:** `test_AMF0.py`, `test_AMF2_prep.py`, and `test_AMF3_prep.py` contain test and assessment-support code for the exercises.
- **Example data:** `sample_stock_prices.csv` and `stock_data_prep_1.csv` through `stock_data_prep_3.csv` provide small stock-price datasets with different column layouts.

## Notes

These are individual coursework scripts rather than a packaged application. Some scripts expect particular CSV filenames or column names, so check the source before running them. External dependencies used across the scripts include NumPy, Matplotlib, numpydoc, and pycodestyle; not every script requires all of them. No dependency manifest is included.

## Acknowledgements

Dr Henry Chiu supervised my Mathematical Finance thesis on portfolio allocation strategies.
