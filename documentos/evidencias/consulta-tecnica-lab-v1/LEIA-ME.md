# VA: roteamento técnico entre catálogo e estoque fictício

Candidato local opt-in, ação `consulta_tecnica_lab` de `/api/va`.
Exige `estoque_ficticio:true` e catálogo fornecido pelo próprio ensaio,
com linhas `{"sku":"LAB-A1","titulo":"Cabo de dados","estoque":2}`.
A entrada `consulta` é avaliada com `revisoes` explicitamente aprovadas,
por exemplo `{"frase":"saldo unidades disponíveis","intencao":"estoque","revisado":true}`.
O método lexical aprende frequências de intenção e reutiliza a classificação
de categorias nativa em consultas de catálogo. Nenhum grafo de cliente ou
vendas é usado; o FioGEP de papéis já existente não é alterado nem usado
para importar informações. Nenhum estoque real é consultado ou alterado.

Uma consulta de quantidade só retorna se resolver exatamente um SKU
fictício válido e único. Conflitos, ausência de rótulos suficientes,
múltiplos SKUs e SKU ausente não disparam ações; o método se abstém.
Não vende, não persuade, não escreve mensagens, não consulta clientes e não
faz decisões de risco. A guarda já existente nas ações de clientes permanece.

## Evidência

8 frases revisadas sintéticas, quatro catálogos completos mantidos fora
do treino, 8 consultas: candidato 8/8 e regra lexical controle 8/8.
Não há vantagem comprovada: continua em laboratório.
Testado pelo despacho real `ProgramaVA.api`. O núcleo compartilhado
externo `_NUCLEO_ROBOS` não veio no checkout; o teste isolado substitui
somente a casca ausente, sem iniciar banco ou runtime. Isso não homologa o
servidor HTTP do VA, o instalador, o comportamento gráfico ou uma venda.

```
PYTHONPATH=PROGRAMA_V1 python -B PROGRAMA_V1/testes/teste_consulta_tecnica_lab.py
```
