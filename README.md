# Shopee Radar PRO 2.0
Aplicativo experimental, sem login ou API. Não contorna CAPTCHA ou bloqueios.

## Publicação
Crie um repositório GitHub e envie os arquivos deste ZIP diretamente à raiz. Em https://share.streamlit.io/ crie um app a partir do repositório, branch main, arquivo app.py. O Chromium é instalado na primeira pesquisa. Se as dependências do sistema ou a hospedagem impedirem a execução, consulte os logs. Não há garantia de funcionamento no plano gratuito.

## Critérios padrão
Sandália feminina; comissão >15%; vídeo <5000 views; vendas >=1000; avaliação >=4,6; até 100 anúncios. Todos editáveis. Comece com 5 anúncios para testar. O limite é máximo, não garantia de cobertura.

## Limitações
Coleta de texto público por padrões conservadores. Comissão e avaliação podem ficar vazias. Vendas exibidas são indicativas, possivelmente arredondadas; a triagem opcional oculta valores abaixo do mínimo, sem confirmar vendas exatas. Não há identificação confiável de vídeos de afiliados nem suas views: o campo fica vazio e nenhum candidato é confirmado. Pontuação reservada para dados completos; a ordenação atual usa comissão, vendas indicativas e avaliação. Não há dados simulados. A pesquisa para se houver bloqueio ou login. CSV exporta a seleção exibida. Respeite os termos da plataforma.

## Testes
python -m unittest test_rules.py
