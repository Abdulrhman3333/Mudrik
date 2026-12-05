# Change-request messages (2.3)

- `raw/<name>.csv`: each member's hand-written messages, columns `text,label,language`. Rules: `docs/change_label_guide.md`.
- `synthetic.csv` (optional): checked LLM paraphrases of train messages, columns `parent_id,text,checked`.
- Built output: `data/change_requests.csv` and `data/agreement_200.csv`, made by `ml/notebooks/change_data.ipynb`.
