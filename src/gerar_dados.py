"""
Gera alertas de fraude FICTÍCIOS, com os problemas típicos de uma base real:
- alertas duplicados (o mesmo pedido enviado mais de uma vez pela ferramenta)
- status escritos de formas diferentes ("Fraude", "FRAUDE CONFIRMADA", "fraud"...)
- alertas ainda sem decisão
"""
import random
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

SEMENTE = 11
QTD_ALERTAS = 800
PASTA_DADOS = Path(__file__).resolve().parent.parent / "data"

# Várias grafias para o mesmo desfecho, como acontece quando várias pessoas preenchem a base
GRAFIAS = {
    "fraude": ["Fraude", "FRAUDE CONFIRMADA", "fraud", " fraude "],
    "legitimo": ["Legítimo", "legitimo", "APROVADO", "ok"],
    "cancelado_cliente": ["Cancelado pelo cliente", "cancelado cliente"],
}


def main() -> None:
    rng = random.Random(SEMENTE)
    inicio = datetime(2026, 5, 1)
    linhas = []
    for i in range(1, QTD_ALERTAS + 1):
        criado = inicio + timedelta(minutes=rng.randint(0, 60 * 24 * 30))
        decidido = rng.random() > 0.06   # ~6% ainda em aberto
        desfecho = rng.choices(list(GRAFIAS), weights=[18, 75, 7])[0]
        linhas.append({
            "alerta_id": f"AL{i:05d}",
            "pedido_id": f"ORD{rng.randint(10000, 99999)}",
            "valor": round(rng.uniform(50, 3000), 2),
            "score_risco": rng.randint(1, 100),
            "criado_em": criado,
            "decidido_em": criado + timedelta(hours=rng.expovariate(1 / 14)) if decidido else None,
            "desfecho": rng.choice(GRAFIAS[desfecho]) if decidido else None,
        })
    df = pd.DataFrame(linhas)

    # Duplica ~5% dos alertas (mesmo pedido, novo alerta_id, alguns minutos depois)
    dup = df.sample(frac=0.05, random_state=SEMENTE).copy()
    dup["alerta_id"] = [f"AL9{i:04d}" for i in range(len(dup))]
    dup["criado_em"] = dup["criado_em"] + timedelta(minutes=5)
    df = pd.concat([df, dup], ignore_index=True)

    PASTA_DADOS.mkdir(exist_ok=True)
    df.to_csv(PASTA_DADOS / "alertas.csv", index=False)
    print(f"Gerados {len(df)} alertas (com duplicidades) em {PASTA_DADOS / 'alertas.csv'}")


if __name__ == "__main__":
    main()
