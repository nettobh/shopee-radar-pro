import asyncio, sys, re, subprocess, os
from urllib.parse import urlencode, urljoin, urlsplit
import pandas as pd
import streamlit as st
from playwright.async_api import async_playwright, Error as PlaywrightError

from rules import extract, classify, score
BASE='https://shopee.com.br'

def product_url(url):
    p=urlsplit(urljoin(BASE,url))
    if p.hostname not in ('shopee.com.br','www.shopee.com.br'): return None
    m=re.search(r'(?:-i\.|/product/)(\d+)[./](\d+)',p.path)
    return f'{BASE}/product/{m[1]}/{m[2]}' if m else None

async def collect(keyword, limit, minimum, maximum, sales, rating, progress):
    rows=[]
    async with async_playwright() as p:
        browser=await p.chromium.launch(headless=True)
        try:
            page=await browser.new_page(locale='pt-BR')
            def check_url():
                if re.search(r'/(login|verify|captcha)(?:/|$)', urlsplit(page.url).path, re.I):
                    raise RuntimeError('A Shopee exige login ou verificação. Pesquisa interrompida.')

            async def snapshot(script):
                for attempt in range(4):
                    check_url()
                    try:
                        await page.wait_for_load_state('domcontentloaded', timeout=12000)
                        data=await page.evaluate(script)
                        check_url()
                        return data
                    except PlaywrightError as exc:
                        if not any(x in str(exc).lower() for x in ('execution context was destroyed','cannot find context','navigation','timeout')):
                            raise
                        if attempt == 3:
                            raise RuntimeError('A página continua redirecionando ou não terminou de carregar. Tente novamente mais tarde.') from exc
                        await asyncio.sleep(1.5 * (attempt+1))

            async def visit(url):
                try:
                    response=await page.goto(url,wait_until='domcontentloaded',timeout=30000)
                except PlaywrightError as exc:
                    if 'net::ERR_ABORTED' not in str(exc): raise
                    response=None
                if response and response.status in (401,403,429):
                    raise RuntimeError(f'Acesso público bloqueado (HTTP {response.status}). Pesquisa interrompida.')
                await asyncio.sleep(2.5)
                body=await snapshot("() => document.body?.innerText || ''")
                if re.search(r'captcha|verifique que você é humano|access denied|acesso negado',body,re.I):
                    raise RuntimeError('Acesso bloqueado ou verificação exigida. Pesquisa interrompida.')
                return body
            urls=[]
            for page_index in range(5):
                await visit(BASE+'/search?'+urlencode({'keyword':keyword,'page':page_index}))
                before=len(urls)
                for _ in range(5):
                    for href in await snapshot("() => Array.from(document.querySelectorAll('a[href]'), e => e.href)"):
                        u=product_url(href)
                        if u and u not in urls: urls.append(u)
                    if len(urls)>=limit: break
                    await page.mouse.wheel(0,1500)
                    await page.wait_for_timeout(1200)
                if len(urls)>=limit or len(urls)==before: break
            if not urls: raise RuntimeError('Nenhum link público encontrado. A página pode exigir login ou ter mudado.')
            for i,url in enumerate(urls[:limit]):
                progress(i+1,min(limit,len(urls)))
                try:
                    body=await visit(url)
                    title=await snapshot("() => document.title")
                    commission,sold,stars=extract(body)
                    evidence=[line.strip()[:300] for line in body.splitlines() if re.search(r'comiss[aã]o|visualizaç|visualizac|shopee v[ií]deo|vendidos|avaliação',line,re.I)][:20]
                    rows.append({'Produto':title,'Link':url,'Comissão pública (%)':commission,'Vendas indicativas':sold,'Avaliação':stars,'Views de vídeo afiliado':None,'Status':classify(commission,None,None,stars,minimum,maximum,sales,rating),'Pontuação':None,'Indícios públicos':' | '.join(evidence)})
                except RuntimeError as e:
                    return rows,str(e)
                except Exception as e:
                    rows.append({'Produto':'Não foi possível ler','Link':url,'Comissão pública (%)':None,'Views de vídeo afiliado':None,'Vendas indicativas':None,'Avaliação':None,'Pontuação':None,'Status':'Pendente de verificação','Indícios públicos':str(e)[:250]})
                await page.wait_for_timeout(1500)
            return rows,None
        finally: await browser.close()

st.set_page_config(page_title='Shopee Radar PRO',page_icon='🔎',layout='wide')
st.title('🔎 Shopee Radar PRO 2.1')
st.caption('Garimpo experimental de anúncios públicos • sem login')
st.warning('A comissão pode não estar pública. A identificação e contagem de views de vídeos de afiliados ainda não estão implementadas: nenhum resultado será confirmado apenas por indícios.')
with st.form('search'):
    keyword=st.text_input('Palavra-chave','sandália feminina')
    a,b,c=st.columns(3)
    minimum=a.number_input('Comissão superior a (%)',0.,100.,15.)
    maximum=b.number_input('Views inferiores a',1,10000000,5000)
    limit=c.number_input('Limite de anúncios encontrados',1,100,100)
    d,e=st.columns(2)
    sales=d.number_input('Quantidade mínima de vendas',0,100000000,1000)
    rating=e.number_input('Avaliação mínima',0.0,5.0,4.6,step=0.1)
    run=st.form_submit_button('Garimpar oportunidades',type='primary')
if run and keyword.strip():
    st.session_state.pop('rows',None)
    bar=st.progress(0,text='Preparando navegador')
    try:
        with st.spinner('Preparando Chromium...'):
            subprocess.run([sys.executable,'-m','playwright','install','chromium'],check=True,capture_output=True,timeout=180)
        rows,error=asyncio.run(collect(keyword.strip(),limit,minimum,maximum,sales,rating,lambda i,n:bar.progress(i/n,text=f'Analisando anúncio {i}/{n}')))
        st.session_state['rows']=rows
        st.session_state['criteria']=(minimum,maximum,sales,rating)
        if error: st.warning(error)
    except Exception as e: st.error(f'Não foi possível executar a pesquisa: {e}')
    finally: bar.empty()
if 'rows' in st.session_state:
    df=pd.DataFrame(st.session_state['rows'])
    if df.empty: st.info('Nenhum anúncio analisado.')
    else:
        minimum,maximum,sales,rating=st.session_state['criteria']
        # Exact sales values cannot be distinguished reliably from rounded storefront labels.
        # Display indicative sales separately; do not certify threshold from these labels.
        df['Triagem de vendas']=df['Vendas indicativas'].apply(lambda x:'Indisponível' if pd.isna(x) else ('Abaixo do mínimo (indicativo)' if x<sales else 'Atinge mínimo (indicativo)'))
        df=df.sort_values(['Comissão pública (%)','Vendas indicativas','Avaliação'],ascending=False,na_position='last')
        hide=st.checkbox('Ocultar candidatos abaixo do mínimo indicativo de vendas',value=True)
        if hide: df=df[df['Vendas indicativas'].isna() | (df['Vendas indicativas']>=sales)]
        statuses=st.multiselect('Exibir status',['Confirmado','Pendente de verificação','Descartado'],default=['Confirmado','Pendente de verificação'])
        df=df[df.Status.isin(statuses)]
        a,b,c=st.columns(3)
        a.metric('Exibidos',len(df)); b.metric('Confirmados',int((df.Status=='Confirmado').sum())); c.metric('Pendentes',int((df.Status=='Pendente de verificação').sum()))
        st.dataframe(df,column_config={'Link':st.column_config.LinkColumn('Abrir anúncio')},hide_index=True)
        st.download_button('Exportar CSV para Excel',df.to_csv(index=False,sep=';',decimal=',').encode('utf-8-sig'),'shopee_radar.csv','text/csv')
