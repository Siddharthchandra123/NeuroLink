"""Bounded deterministic skills. The knowledge collection is shipped with the package."""
import ast
import math
import operator
import re
from decimal import Decimal
from pathlib import Path

WORDS = re.compile(r"[a-z0-9]+")
STOP = set("a an the is are of to what which on in according from our does do and for how many much document manual knowledge guide local say says".split())

def terms(text):
    return set(WORDS.findall(text.lower())) - STOP

def search(query):
    records = []
    query_terms=terms(query)
    for path in sorted((Path(__file__).parent / "knowledge").glob("*.txt")):
        for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(),1):
            words = terms(line)
            match = query_terms & words
            if match:
                records.append((len(match)/math.sqrt(len(words)), path.stem, line_no, line))
    return [{"source":f"{name}#{line_no}", "passage":line, "score":round(score,3)}
            for score,name,line_no,line in sorted(records,reverse=True)[:2]]

OPS = {ast.Add:operator.add, ast.Sub:operator.sub, ast.Mult:operator.mul, ast.Div:operator.truediv}
UNITS = {u:(kind,factor) for kind,units in [
    ("length",{"mm":.001,"cm":.01,"m":1,"km":1000,"mi":1609.344}),
    ("mass",{"mg":.001,"g":1,"kg":1000}),("time",{"s":1,"min":60,"h":3600})] for u,factor in units.items()}
NUM = r"\d+(?:\.\d+)?"
def calculate(prompt):
    text = re.sub(r"(?<=\d),(?=\d{3}\b)", "",prompt.lower())
    if "compound interest" in text:
        m=re.search(r"(?:on|principal(?: of)?)\s*[₹$£]?\s*("+NUM+r")\s+at\s+("+NUM+r")\s*%\s+(?:compounded\s+)?annually\s+for\s+(\w+)\s+years?\b",text)
        if not m: raise ValueError("Specify principal, annual rate and whole years.")
        years=dict(one=1,two=2,three=3,four=4,five=5,ten=10).get(m[3],m[3])
        if not str(years).isdigit() or not 0<=int(years)<=100 or len(m[1])+len(m[2])>20: raise ValueError("Values outside calculator limits.")
        p,r=map(Decimal,m.group(1,2))
        value=p*((1+r/100)**int(years)-1)
        return {"operation":"annual compound interest earned","value":float(round(value,2)),"unit":"currency units"}
    m=re.search(r"\b("+NUM+r")\s*(mm|cm|km|mi|m|mg|kg|g|min|s|h)\s+(?:to|in|into)\s+(mm|cm|km|mi|m|mg|kg|g|min|s|h)\b",text)
    if m:
        first,second=UNITS[m[2]],UNITS[m[3]]
        if first[0]!=second[0]: raise ValueError("Incompatible unit dimensions.")
        return {"operation":"unit conversion","value":round(float(m[1])*first[1]/second[1],8),"unit":m[3]}
    expr=re.sub(r"^(?:please\s+)?(?:calculate|compute|evaluate|what is|what's)\s+", "",text.strip()).rstrip("?. ").strip()
    if len(expr)>100 or not re.fullmatch(r"[0-9.+*/ ()-]+",expr): raise ValueError("Expected a bounded arithmetic expression.")
    tree=ast.parse(expr,mode="eval")
    if len(list(ast.walk(tree)))>50: raise ValueError("Expression too large.")
    def value(n):
        if isinstance(n,ast.Constant) and type(n.value) in (int,float): v=n.value
        elif isinstance(n,ast.UnaryOp) and type(n.op) in (ast.UAdd,ast.USub): v=value(n.operand)*(-1 if isinstance(n.op,ast.USub) else 1)
        elif isinstance(n,ast.BinOp) and type(n.op) in OPS: v=OPS[type(n.op)](value(n.left),value(n.right))
        else: raise ValueError("Unsupported arithmetic operation.")
        if abs(v)>1e15: raise ValueError("Magnitude exceeds limit.")
        return v
    return {"operation":"arithmetic","value":round(value(tree.body),8),"unit":None}
