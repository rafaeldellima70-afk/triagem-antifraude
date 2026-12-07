"""
Interceptação de pedidos confirmados como fraude.

Depois que um pedido é confirmado como fraude, é preciso impedir que a
mercadoria chegue ao fraudador. A ação depende de onde o pedido está:

  - ainda não enviado  -> solicitar cancelamento no sistema interno
  - em transporte      -> pedir à transportadora que retenha a entrega (e-mail)
  - já entregue        -> registrar perda (nada a interceptar)

Também acompanha o DESFECHO das interceptações anteriores.

Uso:
    python src/interceptar.py
"""
import html
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent

# Códigos de status FICTÍCIOS
NAO_ENVIADO = {10, 15, 20, 25}
EM_TRANSPORTE = {30}
ENTREGUE = {90}

# Desfecho de cada status final. Dicionário em um só lugar e SEM chaves repetidas:
# em Python, uma chave repetida sobrescreve a anterior silenciosamente.
DESFECHO = {
    95: "Cancelado com sucesso",
    42: "Entrega retida",
    90: "Entregue (interceptação falhou)",
    80: "Em devolução",
    96: "Em devolução",
    98: "Devolvido",
    70: "Extraviado",
}

# Contatos FICTÍCIOS (domínio reservado para exemplos)
TRANSPORTADORAS = {
    "Transportadora Alfa": "ocorrencias@alfa.example.com",
    "Transportadora Beta": "sac@beta.example.com",
}


def deduplicar(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Mesmo pedido + mesmo pagamento: mantém o registro mais antigo.
    Mesmo pedido + pagamentos DIFERENTES: não dá para decidir sozinho -> revisão manual.
    """
    df = df.sort_values("registrado_em").drop_duplicates(["pedido_id", "pagamento_id"], keep="first")
    conflito = df.duplicated("pedido_id", keep=False)
    return df[~conflito], df[conflito]


def classificar_acao(status: int) -> str:
    if status in NAO_ENVIADO:
        return "cancelar_no_sistema"
    if status in EM_TRANSPORTE:
        return "reter_na_transportadora"
    if status in ENTREGUE:
        return "registrar_perda"
    return "acompanhar"


def email_transportadora(nome: str, pedidos: pd.DataFrame) -> str:
    # html.escape: dados que vêm de planilha nunca entram crus num HTML
    linhas = "".join(f"<tr><td>{html.escape(r.pedido_id)}</td><td>{html.escape(r.rastreio)}</td></tr>"
                     for r in pedidos.itertuples())
    return (f"<p>Prezados, {html.escape(nome)},</p><p>Solicitamos a <b>retenção</b> das entregas abaixo, "
            f"identificadas como fraude. Por favor, não realizem a entrega e confirmem o recebimento deste e-mail.</p>"
            f"<table border='1'><tr><th>Pedido</th><th>Rastreio</th></tr>{linhas}</table>")


def main() -> None:
    entrada = pd.read_csv(RAIZ / "data" / "fraudes_confirmadas.csv", dtype={"pedido_id": str, "pagamento_id": str, "rastreio": str})
    validos, revisar = deduplicar(entrada)
    validos = validos.assign(acao=validos["status"].map(classificar_acao),
                             desfecho=validos["status"].map(DESFECHO).fillna("Pendente"))

    saida = RAIZ / "output" / "intercepcao"
    (saida / "emails").mkdir(parents=True, exist_ok=True)
    validos.to_csv(saida / "acoes.csv", index=False)
    revisar.to_csv(saida / "revisao_manual.csv", index=False)

    # Um e-mail por transportadora (gerado como arquivo para revisão; o envio é um passo separado e consciente)
    em_transito = validos[validos["acao"] == "reter_na_transportadora"]
    for nome, grupo in em_transito.groupby("transportadora"):
        if nome not in TRANSPORTADORAS:
            print(f"ERRO: transportadora sem contato cadastrado: {nome} ({len(grupo)} pedidos)")
            continue
        destino = saida / "emails" / f"{nome.replace(' ', '_')}.html"
        destino.write_text(f"<!-- para: {TRANSPORTADORAS[nome]} -->\n" + email_transportadora(nome, grupo), encoding="utf-8")

    print("Ações:", validos["acao"].value_counts().to_dict())
    print("Desfechos:", validos["desfecho"].value_counts().to_dict())
    print(f"Revisão manual (mesmo pedido, pagamentos diferentes): {len(revisar)} linhas")
    print(f"Arquivos em {saida}")


if __name__ == "__main__":
    main()
