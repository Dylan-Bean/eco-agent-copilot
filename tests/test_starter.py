import json
import shutil
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from eco_agent.core import Library
from eco_agent.methods import execute
from pypdf import PdfWriter

ROOT=Path(__file__).resolve().parent.parent
def sample():
    return {"narrative":"Descriptive calculation, not causation.",
        "concepts":[],
        "methods":[{"name":"Summary statistics","summary":"Descriptive analysis",
        "quote":"We calculate descriptive summary statistics using finite numeric observations, excluding missing values.",
        "inputs":"numeric column","checks":"finite numbers","outputs":"mean and median"}]}
class TestStarter(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.lib=Library(self.root)
        shutil.copy(ROOT/"examples"/"synthetic-paper.txt",self.lib.papers)
    def tearDown(self):
        self.lib.close()
        self.tmp.cleanup()
    def test_index_checkpoint_and_candidate(self):
        self.assertEqual(self.lib.index()[0]["status"],"indexed")
        self.assertEqual(self.lib.index()[0]["status"],"unchanged")
        page=self.lib.pending()[0]
        self.lib.record(page["paper_id"],page["page"],sample())
        self.assertEqual(self.lib.status()["extracted_papers"],1)
        self.assertEqual(self.lib.pending(),[])
        self.assertEqual(self.lib.candidates()[0]["status"],"candidate")
        self.assertEqual(self.lib.draft_card("summary_statistics")["validation"]["test_status"],"not_run")
        self.assertEqual(self.lib.search("summary")[0]["id"],"summary_statistics")
        reopened=Library(self.root)
        self.assertEqual(reopened.status()["structured_pages"],1)
        reopened.close()
    def test_dedup_file(self):
        shutil.copy(self.lib.papers/"synthetic-paper.txt",self.lib.papers/"copy.txt")
        self.lib.index()
        self.assertEqual(self.lib.status()["papers"],1)
    def test_mismatched_evidence(self):
        self.lib.index(); page=self.lib.pending()[0]
        data=sample(); data["methods"][0]["quote"]="invented evidence does not exist"
        with self.assertRaises(ValueError): self.lib.record(page["paper_id"],1,data)
        self.assertEqual(self.lib.status()["structured_pages"],0)
    def test_pdf_text_evidence(self):
        from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject
        writer=PdfWriter()
        page=writer.add_blank_page(width=300,height=100)
        font=DictionaryObject({NameObject("/Type"):NameObject("/Font"),
            NameObject("/Subtype"):NameObject("/Type1"),NameObject("/BaseFont"):NameObject("/Helvetica")})
        page[NameObject("/Resources")]=DictionaryObject({NameObject("/Font"):DictionaryObject({NameObject("/F1"):font})})
        stream=DecodedStreamObject()
        stream.set_data(b"BT /F1 10 Tf 20 70 Td (Synthetic PDF describes sample statistics.) Tj ET")
        page[NameObject("/Contents")]=writer._add_object(stream)
        writer.write(self.lib.papers/"text.pdf")
        self.lib.index()
        entry=next(x for x in self.lib.pending() if x["name"]=="text.pdf")
        self.assertIn("Synthetic PDF",self.lib.page(entry["paper_id"],1)["text"])
        self.lib.record(entry["paper_id"],1,{"narrative":"Synthetic PDF source","methods":[],"concepts":[{
            "name":"Sample statistics","summary":"Description","quote":"Synthetic PDF describes sample statistics."}]})
        self.assertEqual(self.lib.status()["extracted_papers"],1)
    def test_blank_pdf_stays_pending(self):
        writer=PdfWriter(); writer.add_blank_page(width=100,height=100)
        writer.write(self.lib.papers/"blank.pdf")
        self.lib.index()
        entry=next(x for x in self.lib.pending() if x["name"]=="blank.pdf")
        self.assertTrue(self.lib.page(entry["paper_id"],1)["needs_ocr"])
        with self.assertRaises(ValueError): self.lib.record(entry["paper_id"],1,sample())
    def test_method_execution(self):
        (self.root/"data").mkdir()
        shutil.copy(ROOT/"examples"/"example_data.csv",self.root/"data")
        result=execute(self.root,"summary_statistics","example_data.csv","value")["result"]
        self.assertEqual((result["n"],result["missing"],result["mean"],result["sample_sd"]),(3,1,4,2))
        with self.assertRaises(ValueError): execute(self.root,"unregistered","example_data.csv","value")
        with self.assertRaises(ValueError): execute(self.root,"summary_statistics","../outside.csv","value")
    def test_multisource_merge(self):
        text=(ROOT/"examples"/"synthetic-paper.txt").read_text()
        (self.lib.papers/"second.txt").write_text(text+"\nSecond synthetic source.",encoding="utf-8")
        self.lib.index()
        for page in self.lib.pending(): self.lib.record(page["paper_id"],1,sample())
        self.assertEqual(len(self.lib.candidates()),1)
        self.assertEqual(len(self.lib.candidates()[0]["sources"]),2)
if __name__=="__main__": unittest.main()
