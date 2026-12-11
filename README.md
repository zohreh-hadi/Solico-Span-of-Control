# Solico Organization Development Dashboard

A Streamlit dashboard for reviewing organizational structure, workforce records, vacancies, data quality, and span of control.

## Run

```bash
pip install -r requirements.txt
streamlit run app.py
```

Upload the organizational structure, organizational unit report, and position/personnel detail files in the sidebar. CSV and Excel files are supported. Vacancy records are identified only when `Personnel No.` equals zero. The span of control table counts direct reports by manager and assigns each manager to a configurable band.

## Example span of control CSV

```csv
Manager ID,Employee ID,Org.Unit
M001,E101,50003237
M001,E102,50003237
M002,E103,50003238
```

For span calculations, use one row per direct report and include a manager identifier column named `Direct Head Preson` (as in the supplied SAP extract) or `Direct Head Person`. The app is presented in Persian with right-to-left layout and embeds B Nazanin.
