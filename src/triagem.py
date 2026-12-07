"""
Tratamento e indicadores de alertas de fraude.

Etapas:
  1. Normaliza os desfechos escritos de formas diferentes
  2. Remove alertas duplicados do mesmo pedido (mantém o primeiro)
  3. Calcula o tempo de decisão e o cumprimento de SLA
  4. Gera indicadores gerais e diários

Uso:
    python src/triagem.py --sla-horas 24
"""
import argparse
import unicodedata
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent

# Mapa de normalização: cada grafia conhecida aponta para um desfecho padrão.
# Manter isso num dicionário (e não em vários if/else) facilita incluir novas grafias.
MAPA_DESFECHO = {
    "fraude": "fraude", "fraude confirmada": "fraude", "fraud": "fraude",
    "legitimo": "legitimo", "aprovado": "legitimo", "ok": "legitimo",
    "cancelado pelo cliente": "cancelado_cliente", "cancelado cliente": "cancelado_cliente",
}


def normalizar_texto(valor) -> str | None:
    """Remove espaços, acentos e diferenças de maiúsculas: ' Legítimo ' -> 'legitimo'."""
    if pd.isna(valor):
        return None
    texto = unicodedata.normalize("NFKD", str(valor).strip().lower())
    return "".join(c for c in texto if not unicodedata.combining(c))


def tratar(df: pd.DataFrame, sla_horas: float) -> pd.DataFrame:
    df = df.copy()
    df["criado_em"] = pd.to_datetime(df["criado_em"])
    df["decidido_em"] = pd.to_datetime(df["decidido_em"])

    texto = df["desfecho"].map(normalizar_texto)
    df["desfecho_padrao"] = texto.map(MAPA_DESFECHO)
    # Grafia nova que não está no mapa vira "revisar", em vez de sumir silenciosamente
    df.loc[texto.notna() & df["desfecho_padrao"].isna(), "desfecho_padrao"] = "revisar"
    df["desfecho_padrao"] = df["desfecho_padrao"].fillna("em_aberto")

    # Deduplicação: ordena por data e mantém o primeiro alerta de cada pedido
    antes = len(df)
    df = df.sort_values("criado_em").drop_duplicates("pedido_id", keep="first")
    print(f"Duplicados removidos: {antes - len(df)}")

    df["horas_ate_decisao"] = (df["decidido_em"] - df["criado_em"]).dt.total_seconds() / 3600
    df["dentro_sla"] = df["horas_ate_decisao"] <= sla_horas
    return df


def indicadores(df: pd.DataFrame) -> tuple[pd.Series, pd.DataFrame]:
    decididos = df[df["desfecho_padrao"] != "em_aberto"]
    gerais = pd.Series({
        "alertas_unicos": len(df),
        "em_aberto": int((df["desfecho_padrao"] == "em_aberto").sum()),
        "taxa_fraude_confirmada_%": round((decididos["desfecho_padrao"] == "fraude").mean() * 100, 1),
        "valor_fraude_evitada_R$": round(decididos.loc[decididos["desfecho_padrao"] == "fraude", "valor"].sum(), 2),
        "cumprimento_sla_%": round(decididos["dentro_sla"].mean() * 100, 1),
        "tempo_medio_decisao_h": round(decididos["horas_ate_decisao"].mean(), 1),
    })
    diario = (
        df.assign(dia=df["criado_em"].dt.date)
          .groupby("dia")
          .agg(alertas=("pedido_id", "count"),
               fraudes=("desfecho_padrao", lambda s: (s == "fraude").sum()),
               sla_pct=("dentro_sla", lambda s: round(s.mean() * 100, 1)))
          .reset_index()
    )
    return gerais, diario


def main() -> None:
    parser = argparse.ArgumentParser(description="Trata alertas de fraude e calcula indicadores.")
    parser.add_argument("--entrada", type=Path, default=RAIZ / "data" / "alertas.csv")
    parser.add_argument("--saida", type=Path, default=RAIZ / "output")
    parser.add_argument("--sla-horas", type=float, default=24)
    args = parser.parse_args()

    df = tratar(pd.read_csv(args.entrada), args.sla_horas)
    gerais, diario = indicadores(df)

    args.saida.mkdir(exist_ok=True)
    df.to_csv(args.saida / "alertas_tratados.csv", index=False)
    diario.to_csv(args.saida / "indicadores_diarios.csv", index=False)
    gerais.to_csv(args.saida / "indicadores_gerais.csv", header=["valor"])

    print("\nIndicadores gerais")
    print(gerais.to_string())
    print(f"\nArquivos salvos em: {args.saida}")


if __name__ == "__main__":
    main()
