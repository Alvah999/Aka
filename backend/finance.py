"""Read-only statement parsing. No database, model or network calls."""
import csv,io,zipfile,re
from decimal import Decimal,InvalidOperation,ROUND_HALF_UP
from collections import defaultdict

def rows(raw):
    if len(raw)>4000000:raise ValueError("4 MB limit")
    if raw.startswith(b"PK"):
        import openpyxl
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            if sum(x.file_size for x in z.infolist())>24000000:raise ValueError("Workbook too large")
        book=openpyxl.load_workbook(io.BytesIO(raw),read_only=True,data_only=True,keep_links=False)
        try:yield from book.active.iter_rows(values_only=True,max_col=40)
        finally:book.close()
    else:
        text=raw.decode("utf-8-sig")
        sep=max((",",";","\t"),key=lambda d:text[:3000].count(d) if d!="," else text[:3000].count(d)/3)
        yield from csv.reader(io.StringIO(text),delimiter=sep)

def money(v):
    s=str(v or "").replace("₮","").replace(" ","").replace("\xa0","").strip()
    if not s or s=="-":return Decimal(0)
    if not re.fullmatch(r"[+-]?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?",s):
        raise ValueError("Check transaction amounts")
    # Text such as "1.234" may mean 1234 in some exports. Skip it instead of guessing.
    if isinstance(v,str) and re.fullmatch(r"[+-]?\d{1,3}\.\d{3}",s):
        raise ValueError("Ambiguous amount")
    value=Decimal(s.replace(",",""))
    return value.quantize(Decimal("0.01"),ROUND_HALF_UP) if value.as_tuple().exponent<-2 else value

def summary(data,date,credit,debit,amount,description):
    if not date or not ((credit and debit and not amount) or (amount and not credit and not debit)):
        raise ValueError("Select date and either signed amount or credit + debit")
    indices=[k for k in (date,credit,debit,amount,description) if k]
    if len(set(indices))!=len(indices):raise ValueError("Use distinct column numbers")
    total_in=total_out=Decimal(0)
    cats=defaultdict(Decimal)
    count=skipped=0
    for i,r in enumerate(data):
        if i>=20000:raise ValueError("Too many rows")
        if not any(r):continue
        if max(indices)>len(r) or not re.search(r"\d",str(r[date-1] or "")):
            skipped+=1;continue
        try:
            if amount:
                delta=money(r[amount-1])
            else:
                plus,minus=abs(money(r[credit-1])),abs(money(r[debit-1]))
                if plus and minus:raise ValueError()
                delta=plus-minus
        except (ValueError,InvalidOperation):
            skipped+=1;continue
        count+=1
        if delta>=0:total_in+=delta;continue
        total_out-=delta
        memo=str(r[description-1]).lower() if description else ""
        category=next((label for label,pattern in [
            ("Тээвэр","ubcab|такси|шатахуун|petrovis"),("Хүнс","хоол|хүнс|cafe|кофе|restaurant"),
            ("Шилжүүлэг","transfer|шилжүүлэг"),("Үйлчилгээ","internet|интернэт|цахилгаан|сөх")
        ] if re.search(pattern,memo)),"Бусад")
        cats[category]-=delta
    if not count:raise ValueError("No valid transactions")
    return dict(incoming=str(total_in),outgoing=str(total_out),net=str(total_in-total_out),
                count=count,skipped=skipped,categories={k:str(v) for k,v in cats.items()})
