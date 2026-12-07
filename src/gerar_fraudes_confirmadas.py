"""Gera pedidos FICTÍCIOS confirmados como fraude, para o script de interceptação."""
import random
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

SEMENTE = 4
SAIDA = Path(__file__).resolve().parent.parent / "data" / "fraudes_confirmadas.csv"


def main() -> None:
    rng = random.Random(SEMENTE)
    linhas = []
    for i in range(1, 61):
        linhas.append({
            "pedido_id": f"ORD{70000 + i}", "pagamento_id": f"PG{90000 + i}",
            "status": rng.choice([10, 20, 25, 30, 30, 30, 90, 95, 42, 98, 70]),
            "transportadora": rng.choice(["Transportadora Alfa", "Transportadora Beta", "Transportadora Gama"]),
            "rastreio": f"BR{rng.randint(10**8, 10**9)}",
            "registrado_em": (datetime(2026, 6, 1) + timedelta(hours=i)).isoformat(sep=" "),
        })
    linhas.append({**linhas[0], "registrado_em": "2026-06-05 10:00:00"})        # duplicado: mesmo pedido e pagamento
    linhas.append({**linhas[1], "pagamento_id": "PG99999"})                      # conflito: outro pagamento
    pd.DataFrame(linhas).to_csv(SAIDA, index=False)
    print(f"{len(linhas)} registros em {SAIDA}")


if __name__ == "__main__":
    main()
