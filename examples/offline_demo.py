"""Offline end-to-end demonstration using an explicitly synthetic interpretation."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import shutil
from eco_agent.core import Library
from eco_agent.methods import execute

with TemporaryDirectory() as folder:
    root=Path(folder)
    lib=Library(root)
    shutil.copy(Path(__file__).with_name("synthetic-paper.txt"),lib.papers)
    lib.index()
    page=lib.pending()[0]
    lib.record(page["paper_id"],page["page"],{
        "narrative":"Research question -> descriptive calculation -> limits of inference.",
        "concepts":[{"name":"Descriptive analysis","summary":"Summarize observations without causal inference.",
          "quote":"The results describe only the supplied observations, not causation."}],
        "methods":[{"name":"Summary statistics","summary":"Summarize finite numeric values.",
          "quote":"We calculate descriptive summary statistics using finite numeric observations, excluding missing values.",
          "inputs":"Numeric measurement column","checks":"Finite values, missing count",
          "outputs":"n, mean, median, sample standard deviation"}]
    })
    (root/"data").mkdir()
    shutil.copy(Path(__file__).with_name("example_data.csv"), root/"data")
    print(json.dumps({"progress":lib.status(),"candidate_library":lib.candidates(),
         "execution":execute(root,"summary_statistics","example_data.csv","value")},indent=2))
    lib.close()
