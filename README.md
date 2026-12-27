# Zippto Night Owl
Report: report.pdf · Memo: CFO_memo.pdf · SQL: sql/

Reproduce: put the dataset CSVs and cost_sheet.json in data/, then
    pip install -r requirements.txt
    python run.py && python experiment.py && python forecast.py && python build_docs.py
    streamlit run app.py
(build_docs.py expects DejaVu fonts, as on Ubuntu. Answer and memo text is written into it, so update it if the data changes.)
Deploy: push to a public GitHub repo, then create an app at share.streamlit.io with app.py as the main file.
