#!/usr/bin/env python3
"""Injeta um aviso/chamada no edifício (escreve em alerts.json).

Uso:
    python alerts/push_alert.py 00-AA-00
    python alerts/push_alert.py 00-AA-00 --target "Estacionamento Zona B (Piso -1)"
    python alerts/push_alert.py --msg "Derrame no Piso 2, evite a zona central." --tipo Aviso
"""
from __future__ import annotations

import argparse
import json
import uuid
from pathlib import Path

ALERTS_FILE = Path(__file__).resolve().parent / "alerts.json"


def load() -> list[dict]:
    if ALERTS_FILE.exists():
        try:
            return json.loads(ALERTS_FILE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return []
    return []


def main() -> None:
    p = argparse.ArgumentParser(description="Adiciona um alerta ao edifício.")
    p.add_argument("carplate", nargs="?", help="Matrícula a chamar (ex.: 00-AA-00).")
    p.add_argument("--target", default="Balcão de Informações (Piso 0)",
                   help="Para onde encaminhar quem responder.")
    p.add_argument("--msg", help="Mensagem livre (se não for uma chamada por matrícula).")
    p.add_argument("--tipo", default="Chamada", help="Tipo do aviso (Chamada/Aviso/Emergência).")
    p.add_argument("--clear", action="store_true", help="Limpa todos os alertas.")
    args = p.parse_args()

    if args.clear:
        ALERTS_FILE.write_text("[]", encoding="utf-8")
        print("Alertas limpos.")
        return

    alerts = load()
    if args.carplate:
        alert = {
            "id": uuid.uuid4().hex[:6],
            "tipo": args.tipo,
            "mensagem": f"Solicita-se ao proprietário do veículo com a matrícula "
                        f"{args.carplate} que se dirija a {args.target}.",
            "carplate": args.carplate,
            "target": args.target,
            "active": True,
        }
    elif args.msg:
        alert = {"id": uuid.uuid4().hex[:6], "tipo": args.tipo,
                 "mensagem": args.msg, "active": True}
    else:
        p.error("Indique uma matrícula ou --msg.")
        return

    alerts.append(alert)
    ALERTS_FILE.write_text(json.dumps(alerts, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Alerta adicionado: {alert['mensagem']}")


if __name__ == "__main__":
    main()
