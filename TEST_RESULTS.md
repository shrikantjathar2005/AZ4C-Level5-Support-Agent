# Local test results

Command: python -m pytest -q

Latest local run for the GUI-enhanced project: **58 passed**.

| Suite | Tests |
|---|---:|
| AZ4C supplied sample tests | 5 |
| Authored conversation scenarios | 44 |
| Additional core safety tests | 5 |
| Optional GUI helper tests | 4 |
| **Total** | **58** |

The optional Streamlit interface was syntax-checked with python -m py_compile app.py support/*.py. Streamlit could not be installed in the isolated build environment because package-index network access was unavailable. Install requirements on the Mac before launching:

    python -m pip install -r requirements.txt
    streamlit run app.py

These are local test results, not a guarantee of passing AZ4C's unseen hidden tests.
