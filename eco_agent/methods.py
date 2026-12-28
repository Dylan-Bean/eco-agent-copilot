"""Explicit, tested method registry. Candidate cards never execute automatically."""
import csv
import math
import statistics
from pathlib import Path

def summary_statistics(path: Path, column: str):
    with path.open(encoding="utf-8-sig",newline="") as handle:
        reader=csv.DictReader(handle)
        if column not in (reader.fieldnames or []):
            raise ValueError("Unknown numeric column")
        values=[]; missing=0
        for row in reader:
            raw=row[column]
            if raw is None or not raw.strip():
                missing+=1
                continue
            value=float(raw)
            if not math.isfinite(value): raise ValueError("Non-finite number")
            values.append(value)
    if not values: raise ValueError("No numeric observations")
    return {"n":len(values),"missing":missing,"mean":statistics.mean(values),
            "median":statistics.median(values),"sample_sd":statistics.stdev(values) if len(values)>1 else None,
            "min":min(values),"max":max(values)}

CARD={"id":"summary_statistics","name":"Summary statistics","status":"validated_example",
      "inputs":{"file":"CSV in workspace/data","column":"numeric column"},
      "checks":["numeric finite observations","missing values counted, not imputed"],
      "limitations":["descriptive only; no causal or inferential claim"],
      "outputs":["n","missing","mean","median","sample_sd","min","max"],
      "source":"Python standard-library statistics; synthetic tests in repository"}
REGISTRY={"summary_statistics":(CARD,summary_statistics)}

def cards():
    return [card for card,_ in REGISTRY.values()]

def execute(root,method_id,relative_file,column):
    if method_id not in REGISTRY: raise ValueError("Method is not registered and validated")
    base=(Path(root).resolve()/"data").resolve()
    path=(base/relative_file).resolve()
    if not path.is_relative_to(base) or path.suffix.lower()!=".csv" or not path.is_file():
        raise ValueError("Use a CSV within workspace/data")
    card,func=REGISTRY[method_id]
    return {"method_id":method_id,"status":"executed","source":path.name,
            "result":func(path,column),"limitations":card["limitations"]}
