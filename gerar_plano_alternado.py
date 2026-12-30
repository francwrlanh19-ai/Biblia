# Gera plano-alternado.json: cada dia tem Antigo e Novo Testamento, e cada livro do AT
# vem junto de livros do NT ligados a ele (Gênesis com João, Êxodo/Levítico com Hebreus...).
# Os dias são divididos pelo tamanho do texto, para cada dia ter mais ou menos o mesmo tanto.
import json,sys
sys.path.insert(0,'.')
from build_audio import LIVROS
T=json.load(open('texto/almeida.json'))
start={};i=0
for n,c in LIVROS: start[n]=(i,c);i+=c
G=[ (["Gênesis"],["João"]),
    (["Êxodo","Levítico"],["Hebreus"]),
    (["Números","Deuteronômio"],["Romanos","Gálatas"]),
    (["Josué","Juízes","Rute","1 Samuel","2 Samuel"],["Mateus"]),
    (["1 Reis","2 Reis","1 Crônicas","2 Crônicas"],["Lucas"]),
    (["Esdras","Neemias","Ester"],["Atos"]),
    (["Jó"],["Tiago","1 Pedro"]),
    (["Salmos"],["1 Coríntios","2 Coríntios","Efésios","Filipenses","Colossenses"]),
    (["Provérbios","Eclesiastes","Cantares"],["1 Tessalonicenses","2 Tessalonicenses","1 Timóteo","2 Timóteo","Tito","Filemom"]),
    (["Isaías"],["Marcos"]),
    (["Jeremias","Lamentações"],["2 Pedro","1 João","2 João","3 João","Judas"]),
    (["Ezequiel","Daniel","Oseias","Joel","Amós","Obadias","Jonas","Miqueias","Naum","Habacuque","Sofonias","Ageu","Zacarias","Malaquias"],["Apocalipse"]),
]
allb=[b for o,n in G for b in o+n];assert sorted(allb)==sorted(n for n,_ in LIVROS) and len(allb)==66
L=lambda c:sum(len(v) for v in T[c])
seq=lambda bs:[start[b][0]+k for b in bs for k in range(start[b][1])]
def split(cs,days):
    out=[[] for _ in range(days)]
    if len(cs)<days:  # menos capítulos que dias: espalha um por dia, em intervalos iguais
        for k,c in enumerate(cs):out[int(k*days/len(cs)+days/len(cs)/2)].append(c)
        return out
    tot=sum(L(c) for c in cs);acc=0;j=0
    for d in range(days):
        alvo=tot*(d+1)/days
        while j<len(cs) and (not out[d] or acc+L(cs[j])/2<=alvo or d==days-1) and len(cs)-j>days-d-1+(0 if not out[d] else 0):
            if out[d] and len(cs)-j<=days-d-1:break
            out[d].append(cs[j]);acc+=L(cs[j]);j+=1
    assert j==len(cs) and all(out),(j,len(cs))
    return out
tot=sum(L(c) for c in range(1189));lens=[sum(L(c) for c in seq(o+n)) for o,n in G]
# days per group by length, largest remainder
raw=[365*x/tot for x in lens];days=[int(r) for r in raw]
for k in sorted(range(len(G)),key=lambda k:-(raw[k]-days[k]))[:365-sum(days)]:days[k]+=1
# each group needs at least as many days as needed so OT has >=1 chapter/day: fine
plan=[]
for (o,n),dd in zip(G,days):
    O=split(seq(o),dd);N=split(seq(n),dd)
    for a,b in zip(O,N):plan.append((a,b))
assert len(plan)==365
flat=[c for a,b in plan for c in a+b];assert sorted(flat)==list(range(1189))
def ranges(cs):
    r=[]
    for c in cs:
        if r and r[-1][1]==c-1:r[-1][1]=c
        else:r.append([c,c])
    return r
out=[ranges(a)+ranges(b) for a,b in plan]
print('days per group',days)
print('empty OT',sum(1 for a,b in plan if not a),'empty NT',sum(1 for a,b in plan if not b))
dl=[sum(L(c) for c in a+b) for a,b in plan];print('len min/max/avg',min(dl),max(dl),sum(dl)//365)
print('max ch/day',max(len(a)+len(b) for a,b in plan))
json.dump(out,open('plano-alternado.json','w'))
CH=[(n,k+1) for n,c in LIVROS for k in range(c)]
for d in [0,1,40,100,200,250,300,364]:
    a,b=plan[d];print(d+1,[CH[c] for c in a],[CH[c] for c in b])
