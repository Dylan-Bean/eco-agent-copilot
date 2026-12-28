"""Local-first knowledge workflow: index -> read -> evidence -> candidates."""
from __future__ import annotations
import hashlib
import json
import math
import re
import sqlite3
from pathlib import Path

def canonical(value: str) -> str:
    return re.sub(r"[^\w]+", "_", value.casefold()).strip("_")

def normalized(value: str) -> str:
    return " ".join(value.split()).casefold()

class Library:
    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()
        self.papers = self.root / "papers"
        self.papers.mkdir(parents=True, exist_ok=True)
        state = self.root / ".eco-agent"
        state.mkdir(exist_ok=True)
        self.db = sqlite3.connect(state / "library.sqlite3", timeout=30)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS paper(id TEXT PRIMARY KEY, name TEXT NOT NULL, pages INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS page(paper TEXT, page INTEGER, text TEXT NOT NULL,
          PRIMARY KEY(paper,page));
        CREATE TABLE IF NOT EXISTS extraction(paper TEXT,page INTEGER, payload TEXT NOT NULL,
          PRIMARY KEY(paper,page));
        """)
    def close(self):
        self.db.close()
    def index(self):
        from pypdf import PdfReader
        results = []
        for path in sorted(self.papers.iterdir()):
            if not path.is_file() or path.suffix.lower() not in {".pdf", ".txt", ".md"}:
                continue
            if not path.resolve().is_relative_to(self.papers.resolve()):
                continue
            try:
                data = path.read_bytes()
                ident = hashlib.sha256(data).hexdigest()
                if self.db.execute("SELECT 1 FROM paper WHERE id=?", (ident,)).fetchone():
                    results.append({"file":path.name,"id":ident,"status":"unchanged"})
                    continue
                if path.suffix.lower() == ".pdf":
                    texts = [p.extract_text() or "" for p in PdfReader(path).pages]
                else:
                    texts = data.decode("utf-8-sig").split("\f")
                if not texts:
                    raise ValueError("No pages")
                with self.db:
                    self.db.execute("INSERT INTO paper VALUES(?,?,?)",(ident,path.name,len(texts)))
                    self.db.executemany("INSERT INTO page VALUES(?,?,?)",
                        [(ident,i,t) for i,t in enumerate(texts,1)])
                results.append({"file":path.name,"id":ident,"pages":len(texts),"status":"indexed"})
            except Exception as exc:
                results.append({"file":path.name,"status":"error","error":str(exc)})
        return results
    def pending(self, limit=30):
        return [dict(r) for r in self.db.execute("""
        SELECT p.paper AS paper_id,p.page,d.name,LENGTH(TRIM(p.text)) AS characters
        FROM page p JOIN paper d ON p.paper=d.id LEFT JOIN extraction e
        ON e.paper=p.paper AND e.page=p.page
        WHERE e.paper IS NULL ORDER BY d.name,p.page LIMIT ?
        """,(min(max(1,int(limit)),1000),))]
    def page(self, paper_id, page):
        row=self.db.execute("SELECT text FROM page WHERE paper=? AND page=?",(paper_id,page)).fetchone()
        if not row:
            raise ValueError("Unknown paper/page")
        return {"paper_id":paper_id,"page":page,"text":row["text"],"needs_ocr":not bool(row["text"].strip())}
    def record(self, paper_id, page, payload):
        text=self.page(paper_id,page)["text"]
        if not text.strip():
            raise ValueError("No extractable text: OCR or manual review required")
        if not isinstance(payload,dict) or not isinstance(payload.get("narrative"),str):
            raise ValueError("narrative string required")
        if not payload["narrative"].strip():
            raise ValueError("narrative must not be blank")
        cleaned={"narrative":payload["narrative"],"concepts":[],"methods":[]}
        for kind in ("concepts","methods"):
            rows=payload.get(kind)
            if not isinstance(rows,list):
                raise ValueError(kind+" must be a list")
            for entry in rows:
                if not isinstance(entry,dict):
                    raise ValueError("entry must be an object")
                keys=("name","summary","quote") if kind=="concepts" else ("name","summary","quote","inputs","checks","outputs")
                if any(not isinstance(entry.get(k),str) or not entry[k].strip() for k in keys):
                    raise ValueError("Missing fields: "+", ".join(keys))
                quote=normalized(entry["quote"])
                if len(quote)<12 or quote not in normalized(text):
                    raise ValueError("Evidence quote not found on source page")
                cleaned[kind].append({k:entry[k] for k in keys})
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO extraction VALUES(?,?,?)",
                (paper_id,page,json.dumps(cleaned,ensure_ascii=False)))
        return {"paper_id":paper_id,"page":page,"recorded":True,
                "concepts":len(cleaned["concepts"]),"methods":len(cleaned["methods"])}
    def status(self):
        pages=self.db.execute("SELECT COUNT(*) FROM page").fetchone()[0]
        done=self.db.execute("SELECT COUNT(*) FROM extraction").fetchone()[0]
        total=self.db.execute("SELECT COUNT(*) FROM paper").fetchone()[0]
        completed=self.db.execute("""SELECT COUNT(*) FROM paper p WHERE p.pages=
          (SELECT COUNT(*) FROM extraction e WHERE e.paper=p.id)""").fetchone()[0]
        return {"papers":total,"extracted_papers":completed,"pages":pages,
                "structured_pages":done,"pending_pages":pages-done,
                "note":"Page extraction is not independent scientific or visual review."}
    def candidates(self, kind="methods"):
        if kind not in {"methods","concepts"}:
            raise ValueError("Unknown kind")
        merged={}
        for r in self.db.execute("""SELECT e.paper,e.page,e.payload,p.name
          FROM extraction e JOIN paper p ON e.paper=p.id ORDER BY p.name,e.page"""):
            for item in json.loads(r["payload"])[kind]:
                key=canonical(item["name"])
                if not key:
                    continue
                target=merged.setdefault(key,{"id":key,"name":item["name"],
                    "status":"candidate" if kind=="methods" else "extracted","sources":[],"variants":[]})
                variant={k:v for k,v in item.items() if k!="quote"}
                if variant not in target["variants"]:
                    target["variants"].append(variant)
                src={"paper_id":r["paper"],"file":r["name"],"page":r["page"],"quote":item["quote"]}
                if src not in target["sources"]:
                    target["sources"].append(src)
        return list(merged.values())
    def draft_card(self, method_id):
        candidate=next((c for c in self.candidates() if c["id"]==method_id),None)
        if not candidate:
            raise ValueError("Unknown candidate")
        return {"id":method_id,"name":candidate["name"],"status":"candidate",
                "data_contract":{"variants":candidate["variants"]},
                "source_evidence":candidate["sources"],
                "implementation":{"module":None,"upstream":None,"license":None},
                "validation":{"test_status":"not_run","independent_fixture":None,"expected":None},
                "next_steps":["Resolve method variants and prerequisites",
                    "Collect licensed implementation or create a reusable wrapper",
                    "Verify against an independent fixture before registration"]}
    def search(self, query, top_k=5):
        terms=set(re.findall(r"\w+",query.casefold()))
        if not terms: return []
        found=[]
        for kind in ("methods","concepts"):
            for candidate in self.candidates(kind):
                body=json.dumps(candidate,ensure_ascii=False).casefold()
                score=sum(body.count(t) for t in terms)
                if score:
                    found.append({"kind":kind,"score":score,**candidate})
        return sorted(found,key=lambda x:(-x["score"],x["id"]))[:min(max(1,int(top_k)),50)]
