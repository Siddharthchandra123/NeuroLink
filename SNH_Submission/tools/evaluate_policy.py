"""Evaluate the rule-based classifier on a held-out labeled smoke set."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"source"))
from neuroroute.pathway_policy import AdaptiveRequest, analyze

CASES=[
 ("Who painted The Starry Night?","general","low"),
 ("Give the chemical symbol for helium.","general","low"),
 ("Describe how fog forms.","general","low"),
 ("Condense the passage about river erosion.","summary","low"),
 ("Recap this meeting transcript in two sentences.","summary","low"),
 ("Write a short abstract for this biology report.","summary","low"),
 ("Implement an iterator in JavaScript.","coding","medium"),
 ("Debug a Python function that yields duplicate IDs.","coding","medium"),
 ("Write a SQL query grouping orders by city.","coding","medium"),
 ("Design distributed job recovery with retries and idempotent operations.","reasoning","high"),
 ("Prove the sum of the first n odd numbers is n squared.","reasoning","high"),
 ("Compare isolation policies across concurrent database transactions.","reasoning","high"),
 ("Evaluate (54 - 7) / 2.","math","low"),
 ("Convert 48 h to min.","math","low"),
 ("Compute the area of a rectangle with sides twelve and seven.","math","low"),
 ("According to the handbook, where is the admin console?","retrieval","low"),
 ("Check the technical document for its shipment limit.","retrieval","low"),
 ("Find the retention interval in the runtime guide.","retrieval","low"),
]
def main():
    rows=[]
    for prompt,category,complexity in CASES:
        a=analyze(AdaptiveRequest(prompt=prompt))
        rows.append({"prompt":prompt,"expected_category":category,"expected_complexity":complexity,
            "actual_category":a["category"],"actual_complexity":a["complexity"],"score":a["complexity_score"]})
    category=sum(r["expected_category"]==r["actual_category"] for r in rows)
    complexity=sum(r["expected_complexity"]==r["actual_complexity"] for r in rows)
    out={"count":len(rows),"category_correct":category,"complexity_correct":complexity,
         "limitations":"Small manually labeled smoke set; complexity labels are judgments, not calibrated external ground truth.","rows":rows}
    (ROOT/"evidence/final/classifier-evaluation.json").write_text(json.dumps(out,indent=2),encoding="utf-8")
    print(f"Category {category}/{len(rows)}; complexity {complexity}/{len(rows)}")
if __name__=="__main__":main()
