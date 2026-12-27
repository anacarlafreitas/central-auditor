import json,re,hashlib,datetime,urllib.request
from html.parser import HTMLParser
from urllib.parse import urljoin
FONTES={'FGV':'https://conhecimento.fgv.br/concursos/rfb26','Receita Federal':'https://www.gov.br/receitafederal/concurso'}
KEY=re.compile(r'edital|retifica|comunicado|resultado|gabarito|convoca|local|cronograma|\.pdf',re.I)
ALTA=re.compile(r'retifica|convoca|resultado|gabarito|local|cronograma',re.I)
class L(HTMLParser):
    def __init__(s): super().__init__(); s.links=[]; s.h=None; s.t=''
    def handle_starttag(s,t,a):
        if t=='a': s.h=dict(a).get('href'); s.t=''
    def handle_data(s,d):
        if s.h: s.t+=d
    def handle_endtag(s,t):
        if t=='a' and s.h: s.links.append((s.h,' '.join(s.t.split()))); s.h=None
def run(fontes=FONTES,path='data.json'):
    try: db=json.load(open(path,encoding='utf-8'))
    except FileNotFoundError: db={'fontes':{},'vistos':{},'itens':[]}
    now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).isoformat(timespec='minutes')
    for nome,url in fontes.items():
        f=db['fontes'].setdefault(nome,{}); f['ultima_tentativa']=now
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 CentralAuditor'})
            p=L(); p.feed(urllib.request.urlopen(req,timeout=40).read().decode('utf-8','replace'))
            achados={urljoin(url,h):t for h,t in p.links if KEY.search(h+' '+t)}
            if not achados: raise ValueError('nenhum link reconhecido (bloqueio ou página mudou)')
            primeira=nome not in db['vistos']; vistos=db['vistos'].setdefault(nome,[])
            for u,t in achados.items():
                if u in vistos: continue
                vistos.append(u)
                if primeira and not re.search('retifica',u+t,re.I): continue
                db['itens'].append({'id':hashlib.sha1(u.encode()).hexdigest()[:12],'data':now[:10],'titulo':t or 'Novo documento',
                  'resumo':f'Link novo em {nome}. Abra a fonte; se mudar uma data, atualize em Concurso.','imp':'Alta' if ALTA.search(u+t) else 'Média','url':u})
            f.update(ok=True,ultimo_sucesso=now,erro='')
        except Exception as e: f.update(ok=False,erro=str(e)[:200])
    json.dump(db,open(path,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
    return any(f['ok'] for f in db['fontes'].values())
if __name__=='__main__': run()
