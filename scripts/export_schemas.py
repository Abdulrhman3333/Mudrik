from pathlib import Path
import json
from backend.schemas import AppSpec,CatalogRow
root=Path(__file__).resolve().parents[1]/'contracts'
for filename,model in [('app_spec.schema.json',AppSpec),('catalog.schema.json',CatalogRow)]:
    (root/filename).write_text(json.dumps(model.model_json_schema(),indent=2)+'\n')
