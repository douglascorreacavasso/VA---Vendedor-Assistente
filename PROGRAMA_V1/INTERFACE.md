# Interface da Central cooperativa do VA

## Telas

- `pesquisa`: cria missão geral ou ligada a um produto, mostra os 10 grafos e abre os resultados compartilhados.
- `marketing`: cria peça direta, edita/salva rascunhos e inicia campanha integrada com todos os especialistas.

## API local (`POST /api/va`)

- `central_rodar`: recebe `objetivo`, `produto_id` opcional e `origem`; devolve `missao_id` imediatamente.
- `central_estado`: lista missões recentes e o estado dos grafos.
- `central_missao`: recebe `id`; devolve missão, 10 execuções e insumos compartilhados.
- `central_grafos`: devolve estado, caminho e contagens de cada grafo especializado.
- `marketing`, `marketing_gerar`, `marketing_salvar`, `marketing_apagar`: listagem e persistência das peças.

## Integração com o Pesquisador

Por padrão, a Central chama `http://127.0.0.1:47910/api/pq` com a ação `pesquisa_rapida`. Podem ser definidos:

- `VA_PESQUISADOR_URL`: endereço alternativo.
- `VA_PESQUISADOR_TIMEOUT`: espera máxima em segundos (padrão 12).

Indisponibilidade não bloqueia a missão: a saída registra a limitação e fornece links preparados. Resultados online são referências pendentes; campanhas usam dados confirmados do cadastro.

## Persistência e aprendizagem

- SQLite do VA: tabelas `missoes_especialistas`, `execucoes_especialistas` e `insumos_especialistas`.
- GEPs: `va_pesquisa.gep.sqlite`, `va_mercado.gep.sqlite`, `va_marketing.gep.sqlite` e equivalentes para as 10 especialidades.
- Grafo gerente: `va.gep.sqlite`.
- Origem no contrato GEP: `uso_programa`.

Nenhuma rota publica campanha automaticamente. Dados pessoais detalhados não são enviados aos especialistas nem aos grafos.
