# Mathematical Finance 2025

This repository contains my programming exam code for the **Advanced Mathematical Finance** course at the **University of Birmingham**, led by **Prof David Leppinen** and **Dr Robert Leek**. This is my exam work, not course teaching material.

The `*_prep.py` files are my personal preparatory material for the three exams. I created my baseline files without using ChatGPT or any other external help.

## What is included

- **Core exam code:** `amf0.py`, `AMF1.py`, `AMF2.py`, and `AMF3.py` cover Black-Scholes call valuation, option theta, stock-price analysis, and asset price-path simulation using a Variance Gamma model.
- **Corrected versions:** `corrected_amf2.py` and `corrected_amf3.py`.
- **Personal exam preparation:** `AMF2_prep.py` and `AMF3_prep.py`.
- **Test and assessment-support scripts:** `test_AMF0.py`, `test_AMF2_prep.py`, and `test_AMF3_prep.py`.
- **Example data:** `sample_stock_prices.csv` and `stock_data_prep_1.csv` through `stock_data_prep_3.csv` provide small stock-price datasets with different column layouts. The teaching material (not available here) and datasets were provided by Dr Leek.

## Exam result

I received a mark of **70** for this course (overall average mark for programming exams - 60% of the mark - and written exam - 40%).

## Notes

These are individual coursework scripts rather than a packaged application. Some scripts expect particular CSV filenames or column names, so check the source before running them. External dependencies used across the scripts include NumPy, Matplotlib, numpydoc, and pycodestyle; not every script requires all of them. No dependency manifest is included.

`test_AMF0.py` currently has a syntax error (an unterminated string literal at line 1205). I believe it was for a mock exam; it was not graded and should be reviewed later.

## Acknowledgements

Dr Henry Chiu supervised my Mathematical Finance thesis on portfolio allocation strategies. Prof David Leppinen was co-assessor on the same thesis.
