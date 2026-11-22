import pickle, json, sys
import ehita_gt as E
PIK = 0.25
k=pickle.load(open('joondus.pkl','rb')); v=E.vahed(k)
u=pickle.load(open('joondus2.pkl','rb'))
def lipud(m,s,c,l):
    l=list(l)
    if s and abs(len(s)-len(m.strip()))/max(len(m.strip()),1)>PIK and not any(x.startswith(('CER','tühi')) for x in l):
        l.append(f'pikkus {len(s)}/{len(m.strip())} (lõige nihkes?)')
    return l
def vali(koodid):
    out=[]
    for x in sorted(koodid):
        rr=[(m,s,c,lipud(m,s,c,l)) for m,s,c,l in u[x]['read']]
        if len(rr)<6 or sum(1 for *_,l in rr if l)>3: continue
        lip=[{'rida':i,'pohjus':', '.join(l),'ocr':m,'rieger':s,'kirjutatud':'ocr' if (not s or c>E.TAU) else 'rieger'}
             for i,(m,s,c,l) in enumerate(rr,1) if l]
        out.append({'leht':x,'kiri':u[x]['kiri'],'mudel':'\n'.join(m for m,*_ in rr),
                    'uus':'\n'.join(m if (not s or c>E.TAU) else s for m,s,c,_ in rr),'lipud':lip})
    return out
if __name__=='__main__':
    siht=[x for x,d in k.items() if x[:6] in ('t9zd42','671arc','ffqg7z') and len(d['read'])>=6 and (v.get(x,0)>E.VAHE or any(c in s for _,s,_ in d['read'] for c in '[]'))]
    out=vali(siht)
    print('valitud', len(out), 'lipuga ridu', sum(len(o['lipud']) for o in out), 'ridu', sum(len(o['mudel'].split('\n')) for o in out))
    for o in out: print(o['leht'], [(l['rida'], l['pohjus']) for l in o['lipud']])
    json.dump(out,open('rieger_vutti2.json','w'),ensure_ascii=False,indent=1)
