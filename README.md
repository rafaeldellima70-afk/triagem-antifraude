# Triagem de Alertas de Fraude: Tratamento e Indicadores

Pipeline em Python que limpa uma base de alertas de fraude (duplicidades, status inconsistentes) e calcula os indicadores da operação: taxa de fraude, valor evitado e cumprimento de SLA.

> **Dados 100% fictícios.** Versão de portfólio inspirada na rotina de prevenção à fraude em e-commerce. Nenhum dado, ferramenta ou código de empresa real foi utilizado.

## O problema

Uma operação de prevenção à fraude recebe alertas de pedidos suspeitos, e um analista decide se cada pedido é fraude ou legítimo. Na prática, a base acumula problemas que **distorcem os indicadores**:

- o mesmo pedido gera **mais de um alerta**, e a fraude é contada em dobro;
- o desfecho é registrado com **grafias diferentes** ("Fraude", "FRAUDE CONFIRMADA", "fraud"), e os filtros deixam casos de fora;
- não fica claro quantos alertas foram decididos **dentro do prazo (SLA)**.

## O que o pipeline faz

1. **Normaliza os desfechos** com um mapa de grafias. Remove acentos, espaços e diferenças de maiúsculas. Uma grafia nova vira `revisar`, nunca é descartada em silêncio.
2. **Remove duplicidades** por pedido, mantendo o primeiro alerta.
3. **Calcula o tempo até a decisão** e se ela ficou dentro do SLA (configurável).
4. **Gera os indicadores:**
   - alertas únicos e em aberto
   - taxa de fraude confirmada
   - valor de fraude evitada
   - cumprimento de SLA e tempo médio de decisão
   - visão diária para acompanhar tendências

## Como rodar

```bash
pip install -r requirements.txt
python src/gerar_dados.py
python src/triagem.py --sla-horas 24
```

## Decisões técnicas

- **Mapa de normalização em dicionário:** incluir uma nova grafia exige mudar uma linha, não a lógica.
- **Falhar de forma visível:** valores desconhecidos viram `revisar` em vez de sumirem dos indicadores.
- **Deduplicar antes de calcular:** qualquer indicador calculado sobre dados duplicados está errado, por mais bonita que seja a visualização.

## Parte 2: Interceptação de pedidos fraudulentos

`src/interceptar.py` age sobre os pedidos **confirmados como fraude**, para impedir que a mercadoria chegue ao fraudador. A ação depende de onde o pedido está:

| Situação do pedido | Ação |
|---|---|
| Ainda não enviado | Solicitar cancelamento no sistema |
| Em transporte | Gerar **um e-mail por transportadora** pedindo a retenção da entrega |
| Já entregue | Registrar perda |

Além disso, o script:

- **Deduplica:** mesmo pedido e mesmo pagamento mantém o registro mais antigo; mesmo pedido com pagamentos diferentes vai para **revisão manual**, porque não dá para decidir sozinho;
- **Acompanha o desfecho** de interceptações anteriores (cancelado, retido, devolvido, extraviado ou entregue);
- **Avisa** quando uma transportadora não tem contato cadastrado, em vez de pular os pedidos em silêncio;
- **Escapa os dados** (`html.escape`) antes de montar o HTML do e-mail;
- **Gera os e-mails como arquivos para revisão.** O envio é um passo separado e consciente.

```bash
python src/gerar_fraudes_confirmadas.py
python src/interceptar.py
```

## Tecnologias

Python · pandas
