import re, math

def number(s):
    s=s.lower().strip(); m=re.fullmatch(r'([\d.,]+)\s*(mil|mi|k)?\s*(\+)?',s)
    if not m:return None
    n,unit,plus=m.groups()
    if unit: n=float(n.replace('.','').replace(',','.')) if ',' in n else float(n); n*=1000000 if unit=='mi' else 1000
    else: n=float(n.replace('.','').replace(',','.'))
    return int(n)

def extract(body):
    def unique(pattern,convert):
        vals={convert(x) for x in re.findall(pattern,body,re.I|re.M)}; vals.discard(None)
        return next(iter(vals)) if len(vals)==1 else None
    c=unique(r'^\s*comiss[aã]o\s+(?:de\s+)?afiliados?\s*[:–-]?\s*(\d+(?:[,.]\d+)?)\s*%\s*$',lambda x:float(x.replace(',','.')))
    s=unique(r'^\s*([\d.,]+\s*(?:mil|mi|k)?\s*\+?)\s*(?:vendidos?|vendas)\s*$',number)
    r=unique(r'^\s*(?:avaliação do produto|nota do produto)\s*[:–-]?\s*([0-5](?:[,.]\d+)?)\s*(?:/\s*5)?\s*$',lambda x:float(x.replace(',','.')))
    return c,s,r if r is None or 0<=r<=5 else None

def classify(c,v,s,r,minimum,maximum,sales,rating):
    # Sales labels may be rounded: collector treats them as indicative only.
    if c is not None and c<=minimum or v is not None and v>=maximum or s is not None and s<sales or r is not None and r<rating:return 'Descartado'
    if None in (c,v,s,r):return 'Pendente de verificação'
    return 'Confirmado'

def score(c,v,s,r):
    if None in (c,v,s,r):return None
    return round(35*min(c/30,1)+30*min(math.log10(max(s,1))/5,1)+25*max(0,1-v/5000)+10*r/5,1)
