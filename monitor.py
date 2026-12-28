import io,sys,subprocess,json,re,hashlib,datetime,urllib.request
from html.parser import HTMLParser
from urllib.parse import urljoin
FONTES={'FGV':'https://conhecimento.fgv.br/concursos/rfb26','Receita Federal':'https://www.gov.br/receitafederal/concurso'}
KEY=re.compile(r'edital|retifica|comunicado|resultado|gabarito|convoca|local|cronograma|\.pdf',re.I)
ALTA=re.compile(r'retifica|convoca|resultado|gabarito|local|cronograma',re.I)
DT=r'[^0-9]{0,80}?(\d\d/\d\d/\d{4})(?:\s*a\s*(\d\d/\d\d/\d{4}))?'
EV=[('Abertura','Período de inscrições',0),('Fim das inscrições','Período de inscrições',1),('Fim do pedido','Solicitação de isenção',1),
('Resultado preliminar da isenção','Resultado preliminar dos pedidos de isenção',1),('Fim dos recursos da isenção','Recursos contra o resultado preliminar dos pedidos de isenção',1),
('Resultado definitivo da isenção','Resultado definitivo dos pedidos de isenção',1),('Último dia','Prazo final para pagamento',1),
('Resultado preliminar das inscrições','Resultado preliminar das inscrições',1),('Fim dos recursos das inscrições','Recursos contra o resultado preliminar das inscrições',1),
('Resultado definitivo das inscrições','Resultado definitivo das inscrições',1),('Divulgação dos locais','Divulgação dos locais de prova',1),('PROVAS','Aplicação das Provas',1),
('Gabarito preliminar','Gabarito preliminar da Prova',1),('Fim dos recursos do gabarito','Recursos contra o gabarito preliminar',1),('Gabarito definitivo','Gabarito definitivo',1),
('Fim dos recursos da objetiva','Recursos contra o resultado preliminar da Prova Objetiva',1),('Resultado definitivo da objetiva','Resultado definitivo da Prova Objetiva',1),
('Resultado preliminar da discursiva','Resultado preliminar da Prova Discursiva',1),('Fim dos recursos da discursiva','Recursos contra o resultado preliminar da Prova Discursiva',1),
('Resultado definitivo da discursiva','Resultado definitivo da Prova Discursiva',1)]
def extrair(texto):
    t=' '.join(texto.split())
    if re.search('leia-se',t,re.I): t=' | '.join(re.split('onde se l',p,flags=re.I)[0] for p in re.split('leia-se',t,flags=re.I)[1:])
    out={}
    for ev,rx,fim in EV:
        ds={(m[1] or m[0]) if fim else m[0] for m in re.findall(rx+DT,t)}
        if len(ds)==1:
            d,m,a=ds.pop().split('/'); out[ev]=f'{a}-{m}-{d}'
    return out
def ler_pdf(url):
    try: import pypdf
    except ImportError:
        subprocess.run([sys.executable,'-m','pip','install','-q','pypdf==5.1.0'],check=True); import pypdf
    req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 CentralAuditor'})
    pdf=pypdf.PdfReader(io.BytesIO(urllib.request.urlopen(req,timeout=60).read()))
    return ' '.join(p.extract_text() or '' for p in pdf.pages)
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
                  'resumo':f'Link novo em {nome}. Abra a fonte; se houver mudança de data, confira no Calendário.','imp':'Alta' if ALTA.search(u+t) else 'Média','url':u})
                host=urllib.parse.urlparse(u).hostname or ''
                if re.search('retifica|cronograma',u+t,re.I) and re.search(r'\.pdf',u,re.I) and re.search(r'(^|\.)(fgv\.br|gov\.br)$',host):
                    try:
                        for ev,d in extrair(ler_pdf(u)).items(): db.setdefault('datas',[]).append({'id':f'{u}|{ev}|{d}','ev':ev,'data':d,'url':u})
                    except Exception as e: db['itens'][-1]['resumo']+=' Não consegui ler o PDF: confira as datas.'
            f.update(ok=True,ultimo_sucesso=now,erro='')
        except Exception as e: f.update(ok=False,erro=str(e)[:200])
    json.dump(db,open(path,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
    return any(f['ok'] for f in db['fontes'].values())
if __name__=='__main__': run()
