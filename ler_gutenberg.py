# Converte o texto do Projeto Gutenberg nº 62383 (Almeida 1911) em texto/almeida.json.
# Uso: python ler_gutenberg.py pg62383.txt texto/almeida.json
import re, json, sys
CH=[50,40,27,36,34,24,21,4,31,24,22,25,29,36,10,13,10,42,150,31,12,8,66,52,5,48,12,14,3,9,1,4,7,3,3,3,2,14,4,28,16,24,21,28,16,16,13,6,6,4,4,5,3,6,4,3,1,13,5,5,3,5,1,1,1,22]
txt=open(sys.argv[1],encoding='utf-8').read().replace('\r','')
a=txt.index('O PRIMEIRO LIVRO DE MOYSÉS CHAMADO GENESIS.'); b=txt.index('*** END OF THE PROJECT GUTENBERG')
body=txt[a:b]
# split into paragraphs, remembering blank lines before
parts=re.split(r'(\n\s*\n(?:\s*\n)*)',body)
paras=[];gap=0
for p in parts:
    if re.fullmatch(r'\n\s*\n(?:\s*\n)*',p): gap=p.count('\n')-1; continue
    if p.strip(): paras.append((gap,p.strip())); gap=0
book=0; chap=0; verse=0; out=[[] for _ in range(1189)]
off=[0]
for c in CH: off.append(off[-1]+c)
sig=False  # chapter-start signal seen since last verse
log=[]
def clean(s):
    s=re.sub(r'\[\w+\]\s*','',s); s=s.replace('_',''); s=re.sub(r'\s+',' ',s).strip(); return s
for gap,p in paras:
    m=re.match(r'^(?:[A-ZÇ]+\. )?(?:\[\w+\] )?(\d+) (.*)$',p,re.S)
    if not m:
        if re.match(r'^\[[0-9A-Z]+\]',p): sig=True; continue   # footnote
        continue  # heading, book title, [Antes de Christo], etc.
    n=int(m.group(1)); t=clean(m.group(2))
    newchap=False
    if chap==0: newchap=True; nb,nc=0,1
    elif n==verse+1 and not (sig and n==chap+1 and chap<CH[book]):
        pass
    elif chap<CH[book] and n==chap+1: newchap=True; nb,nc=book,chap+1
    elif chap==CH[book] and n==1 and book+1<66: newchap=True; nb,nc=book+1,1
    elif n==verse+2 and re.search(r' %d '%(verse+1), out[off[book]+chap-1][-1]):
        # versículo seguinte embutido no parágrafo anterior: separa
        last=out[off[book]+chap-1].pop(); k=last.index(' %d '%(verse+1))
        out[off[book]+chap-1]+= [last[:k].strip(), clean(last[k+len(' %d '%(verse+1)):])]
        verse=n; out[off[book]+chap-1].append(t); sig=False; continue
    elif not sig and n<verse and n!=chap+1:
        # número errado na fonte (ex.: Marcos 4.34 impresso como 31)
        log.append(('typo',book,chap,verse,n)); verse+=1; out[off[book]+chap-1].append(t); continue
    else:
        log.append((book,chap,verse,n,t[:60]))
        # treat as continuation text of previous verse
        out[off[book]+chap-1][-1]+=' '+m.group(0).replace('\n',' '); continue
    if newchap:
        book,chap=nb,nc; verse=1
        if nc==1 and n!=1: log.append(('first',book,n))
    else:
        verse=n
    out[off[book]+chap-1].append(t); sig=False
print('ended at book',book,'chap',chap,'verse',verse,file=sys.stderr)
print('anomalies',len(log),file=sys.stderr)
for l in log[:40]: print(l,file=sys.stderr)
empty=[i for i,c in enumerate(out) if not c]; print('empty chapters',len(empty),empty[:10],file=sys.stderr)
print('total verses',sum(len(c) for c in out),file=sys.stderr)
json.dump(out,open(sys.argv[2],'w',encoding='utf-8'),ensure_ascii=False)
