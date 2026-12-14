# Mapa de código — E:\PROJETOS\VA -  Vendedor Assistente\PROGRAMA_V1
Gerado em 02/12/2026 21:55 por mapa_codigo.py (só leitura). Leia isto antes de abrir arquivos.

**28 arquivos · 117 funções · 3 classes · 364 ligações internas**

## Portas de entrada (rodam sozinhos)
- `main.py` — VA · Vendedor Assistente (projeto 20) — a loja do doug num programa só (Shopee primeiro).
- `VA.bat` — 
- `testes/teste_api.py` — Teste da API do VA numa pasta de dados temporária (não mexe nos dados reais). Claude, 02/12/2026.
- `testes/teste_clientes.py` — Fluxo real da aba Clientes em PC e celular, com dados temporários.
- `testes/teste_telas.py` — Teste das telas do VA no navegador: abre cada tela, clica em TODOS os botões, confere erros de página e da API,
- `web/index.html` — VA · Vendedor Assistente
- `_mapa_codigo/mapa.html` — Mapa de código · PROGRAMA_V1

## Centros (mais ligados: mexer aqui afeta muito)
- `main.py:ProgramaVA` — 93 ligações
- `testes/teste_api.py:main` — 77 ligações
- `testes/teste_api.py:chamar` — 50 ligações
- `va/catalogo.py:norm` — 37 ligações
- `testes/teste_api.py:confere` — 35 ligações
- `va/banco.py:agora` — 22 ligações
- `va/agentes.py:sentinela_golpe` — 20 ligações
- `testes/teste_telas.py:api` — 15 ligações
- `va/respostas.py:responder` — 15 ligações
- `web/app.js:set` — 14 ligações
- `va/agentes.py:rodar_vigia` — 11 ligações
- `va/shopee.py:ShopeeAPI` — 10 ligações
- `testes/teste_telas.py:main` — 10 ligações
- `web/index.html` — 10 ligações
- `va/shopee.py:importar_pedidos` — 9 ligações

## Bibliotecas externas mais usadas
va (15), os (10), time (9), urllib (9), re (8), json (6), sys (5), subprocess (4), base64 (3), tempfile (3), hashlib (2), hmac (2), threading (2), sqlite3 (2), playwright (2), csv (2), io (2), zipfile (2), secrets (1), traceback (1)

## Arquivos e o que tem dentro
### VA.bat  (4 linhas)
### _mapa_codigo/mapa.html  (12 linhas)
> Mapa de código · PROGRAMA_V1
- funcao `tam()` linha 4
- funcao `laco()` linha 7
### main.py  (929 linhas)
> VA · Vendedor Assistente (projeto 20) — a loja do doug num programa só (Shopee primeiro).
- classe `ProgramaVA()` linha 50
- funcao `main()` linha 917
### testes/teste_api.py  (165 linhas)
> Teste da API do VA numa pasta de dados temporária (não mexe nos dados reais). Claude, 02/12/2026.
- funcao `chamar(acao)` linha 20
- funcao `confere(nome, cond, extra)` linha 33
- funcao `main()` linha 39
### testes/teste_clientes.py  (116 linhas)
> Fluxo real da aba Clientes em PC e celular, com dados temporários.
- funcao `main()` linha 22
### testes/teste_telas.py  (134 linhas)
> Teste das telas do VA no navegador: abre cada tela, clica em TODOS os botões, confere erros de página e da API,
- funcao `api(acao)` linha 27
- funcao `main()` linha 36
### va/__init__.py  (2 linhas)
### va/agentes.py  (477 linhas)
> Os agentes do VA: cada um é uma função que lê o banco e devolve um resultado de verdade (nada de exemplo fixo).
- funcao `_d(s)` linha 19
- funcao `sites_cfg(banco)` linha 29
- funcao `ficha_cliente(banco, c, pedidos, brindes)` linha 38
- funcao `lista_clientes(banco, busca, filtro)` linha 67
- funcao `_so_digitos(s)` linha 99
- funcao `sentinela_golpe(banco, cliente_id, dados)` linha 103 — cruza um cliente (ou dados de um pedido novo) com as fichas de clientes problemáticos.
- funcao `dossie(banco, cliente_id, pasta_saida)` linha 130
- funcao `vendas_por_produto(banco, dias)` linha 159
- funcao `estoque_resumo(banco)` linha 171
- funcao `reposicao(banco)` linha 195
- funcao `precificador(banco, produto_id, margem)` linha 214
- funcao `mercado(banco)` linha 230
- funcao `rodar_vigia(banco, vid)` linha 256
- funcao `vigias_vencidos(banco)` linha 285
- funcao `ler_aviso_ban(banco, texto, produto_id, site)` linha 304
- funcao `contestacao(prod, motivo, porque)` linha 336
- funcao `sincronizar_financeiro(banco)` linha 351 — cada pedido vira uma entrada (a liberar até concluir). Não duplica: usa o pedido_id.
- funcao `financeiro(banco, mes)` linha 373
- funcao `calendario(dias)` linha 398
- funcao `decisoes(banco)` linha 421
- funcao `objetivos_do_dia(banco)` linha 452
- funcao `painel(banco)` linha 464
### va/anatel.py  (149 linhas)
> Cruzamento com a base pública de produtos homologados da Anatel (dados abertos).
- funcao `baixar_base(pasta, url, progresso)` linha 30
- funcao `_colunas(cab)` linha 49
- funcao `importar(banco, caminho)` linha 63 — aceita o ZIP oficial ou um CSV solto. Troca a base inteira (é uma cópia da Anatel, não dado do doug).
- funcao `buscar(banco, termo, modelo, numero, limite)` linha 107
- funcao `precisa(nome, tipo)` linha 125
- funcao `cruzar(banco, nome, modelo, numero, tipo)` linha 130
### va/aula.py  (99 linhas)
> Modo aula (estilo jogo) do VA: um banco SEPARADO com dados fictícios (DADOS\aula\va_aula.sqlite).
- funcao `semear(b)` linha 37 — loja fictícia: 4 produtos, 3 clientes (um que voltou, um golpista), pedidos, 2 perguntas e 1 dado pesquisado pendente.
- funcao `abrir(pasta_dados, recomecar)` linha 64
- funcao `estado(b_aula, b_real)` linha 80
- funcao `conferir(b_aula, b_real, lid)` linha 88
### va/banco.py  (266 linhas)
> Banco de dados local do VA (SQLite, um arquivo só: DADOS\va.sqlite).
- funcao `agora()` linha 130
- funcao `hoje()` linha 134
- funcao `_num(v, inteiro)` linha 138
- classe `Banco()` linha 154
### va/catalogo.py  (175 linhas)
> Tipos de produto, campos que aparecem para cada tipo, categorias, limites de cada site e taxas.
- funcao `norm(s)` linha 116
- funcao `sugerir(titulo, aprendidas)` linha 121 — devolve (tipo, [categorias por ordem de chance], precisa_anatel, motivos)
- funcao `procurar_categoria(texto, extras)` linha 141 — quando o doug escreve a categoria que quer e ela não existe igual: acha as mais parecidas (palavras em comum).
- funcao `lucro(preco, custo, site, sites)` linha 155
- funcao `preco_para_margem(custo, margem_pct, site, sites)` linha 165 — preço que dá a margem pedida depois das taxas do site.
### va/marketing.py  (101 linhas)
> Marketing do VA: gera roteiro, legenda, hashtags, chamada e sugestão de imagem para cada rede e tática,
- funcao `_dados(prod, link)` linha 40
- funcao `_hashtags(prod)` linha 54
- funcao `gerar(banco, prod, rede, tatica, link)` linha 59
- funcao `aprender_edicao(banco, peca, prod)` linha 85 — guarda a legenda editada como modelo: troca nome/preço/link do produto por marcadores para reutilizar.
### va/midia.py  (92 linhas)
> Fotos e vídeos dos produtos: guarda as fotos (já recortadas na tela), e faz o MINI VÍDEO (mp4) e o GIF
- funcao `achar_ffmpeg()` linha 16
- funcao `salvar_arquivo(pasta_fotos, produto_ref, data_url, nome)` linha 26
- funcao `mini_video(pasta_fotos, fotos_rel, saida_rel_ref, segundos_por_foto, legenda)` linha 46 — slideshow com zoom suave (1080×1080) em mp4 + gif leve (480 px).
- funcao `converter_video(pasta_fotos, rel)` linha 81 — vídeo do celular (.mov/.webm) vira .mp4 (formato que a Shopee aceita).
### va/rede.py  (173 linhas)
> Leitura de páginas da internet para o VA (pesquisa online, vigia de promoção, Compras Paraguai).
- funcao `_pelo_pesquisador(url)` linha 21 — pedido do doug (02/12): as pesquisas passam pelo programa de Pesquisa online. Usa a camada de rede dele
- funcao `baixar(url, timeout)` linha 48
- funcao `texto_da_pagina(h)` linha 67
- funcao `titulo_da_pagina(h)` linha 76
- funcao `_para_num(s)` linha 84
- funcao `precos_da_pagina(h)` linha 98 — procura o preço pelos jeitos mais confiáveis primeiro: dados estruturados > meta > texto com R$/US$.
- funcao `melhor_preco(h)` linha 132
- funcao `ler_produto(url)` linha 142
- funcao `links_de_busca(termo)` linha 147
- funcao `compras_paraguai(termo)` linha 160 — lê a busca pública do Compras Paraguai e devolve os preços em US$ que aparecerem (melhor esforço).
### va/respostas.py  (225 linhas)
> Atendente do VA: responde perguntas de clientes usando SÓ os dados publicados do produto
- funcao `palavras(t)` linha 35
- funcao `achar_intencao(pergunta)` linha 39
- funcao `achar_produto(banco, pergunta)` linha 49 — quando a pergunta chega sem o produto: escolhe o anúncio ativo com mais palavras em comum.
- funcao `_valor_campo(prod, campo, banco)` linha 60
- funcao `_frases(texto)` linha 98
- funcao `responder(banco, pergunta, produto_id)` linha 102 — devolve {'sabe': bool, 'texto', 'fonte', 'confianca', 'intencao', 'produto_id'}
- funcao `processar(banco, pergunta_id)` linha 155
- funcao `pesquisar_online(banco, pergunta_id, url_extra)` linha 166 — lê o link de compra do produto (e um link extra, se o doug der) e separa trechos que parecem responder.
- funcao `aprovar_conhecimento(banco, cid, valor, campo)` linha 204 — o doug confirmou que o dado é do MESMO produto: vira dado do anúncio (atributo) e a pergunta ganha resposta.
### va/shopee.py  (279 linhas)
> Ligação com a Shopee.
- classe `ShopeeAPI()` linha 30
- funcao `ler_xlsx(bruto)` linha 124 — lê a primeira aba de um .xlsx só com a biblioteca padrão (sem instalar nada).
- funcao `ler_planilha(nome, bruto)` linha 156
- funcao `_mapear(cab)` linha 191
- funcao `_data(s)` linha 205
- funcao `importar_pedidos(banco, nome, bruto, site)` linha 218
### web/app.js  (214 linhas)
> VA · Vendedor Assistente — núcleo da interface (Claude, 02/12/2026).
- funcao `fechar()` linha 40
- funcao `esc()` linha 41
- funcao `ir()` linha 58
- funcao `set()` linha 126
### web/index.html  (40 linhas)
> VA · Vendedor Assistente
### web/t_cadastro.js  (501 linhas)
> VA · Cadastro no padrão Shopee: fotos primeiro (capa, recorte, régua com medida, mini vídeo/GIF), depois um guia que pulsa
- funcao `marcar()` linha 108
- funcao `desenhar()` linha 306
- funcao `desenhaRegua()` linha 343
- funcao `desenhar()` linha 361
- funcao `pos()` linha 368
- funcao `$()` linha 403
### web/t_clientes.js  (226 linhas)
> VA · Clientes: banco de clientes com compras, frequência, recompra, brindes com anotação e ficha de problema (Claude, 02/12/2026).
- funcao `entrar()` linha 19
- funcao `campo()` linha 121
- funcao `recarregar()` linha 166
- funcao `calc()` linha 211
### web/t_estoque.js  (96 linhas)
> VA · Estoque igual ao da Shopee: clicar no produto → editar, pausar (sai da venda sem apagar) ou apagar (lixeira).
- funcao `n()` linha 11
### web/t_gerente.js  (87 linhas)
> VA · tela do Gerente: objetivo do dia (lista do doug), decisões clicáveis, dinheiro e estoque (Claude, 02/12/2026).
- funcao `add()` linha 58
### web/t_loja.js  (201 linhas)
> VA · Banimentos, Dinheiro, Marketing (programa separado), Agentes e Ajustes/Shopee (Claude, 02/12/2026).
- funcao `linha()` linha 112
- funcao `$()` linha 176
- funcao `shopee()` linha 177
- funcao `res()` linha 178
### web/t_mercado.js  (179 linhas)
> VA · Pesquisa de mercado (Paraguai × AliExpress, margem, Anatel), Vigia de promoções e Fiscal Anatel (Claude, 02/12/2026).
- funcao `termo()` linha 40
- funcao `q()` linha 84
- funcao `q()` linha 171
### web/t_perguntas.js  (157 linhas)
> VA · Perguntas dos clientes: resposta com base no anúncio, pesquisa online com aprovação, respostas aprendidas (Claude, 02/12/2026).
- funcao `opcoesProd()` linha 10
- funcao `card()` linha 14
- funcao `txt()` linha 104
### web/tour.js  (175 linhas)
> TOUR GUIADO · padrão dos programas do doug (Claude, 01/12/2026).
- funcao `injetarCss()` linha 38
- funcao `espera()` linha 39
- funcao `achar()` linha 40
- funcao `visivel()` linha 41
- funcao `esperarAlvo()` linha 42
- funcao `posicionar()` linha 48
- funcao `mostrar()` linha 72
- funcao `reposicionar()` linha 165
- funcao `teclas()` linha 166
### web/tour_va.js  (133 linhas)
> VA · passo a passo com balões (padrão comum E:\PROJETOS\_COMUM\TOUR_GUIADO), abertura, tela inicial e modo aula (Claude, 02/12/2026).
- funcao `ir()` linha 4