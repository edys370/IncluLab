"""Worker de purga periódica de casos con consentimiento revocado (RF-04)."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import UTC, datetime
from typing import Any

from sqlmodel import Session

from app.db.session import engine
from app.services import caso_service


def run_once(
    session: Session | None = None,
    dias_gracia: int = 0,
) -> dict[str, Any]:
    """Ejecuta un ciclo único de purga de casos revocados delegando en caso_service."""
    if session is not None:
        purgados = caso_service.purgar_casos_revocados(
            session, dias_gracia=dias_gracia
        )
    else:
        with Session(engine) as db:
            purgados = caso_service.purgar_casos_revocados(
                db, dias_gracia=dias_gracia
            )
    return {
        "purgados": purgados,
        "dias_gracia": dias_gracia,
        "ejecutado_en": datetime.now(UTC).isoformat(),
    }


def main() -> None:
    """Punto de entrada CLI para ejecución programada desde cron o tarea batch."""
    parser = argparse.ArgumentParser(
        description="Purga periódica de casos con consentimiento revocado (RF-04)."
    )
    parser.add_argument(
        "--dias-gracia",
        type=int,
        default=int(os.getenv("PURGA_DIAS_GRACIA", "0")),
        help="Días de gracia tras la revocación antes de purgar datos.",
    )
    args = parser.parse_args()
    resultado = run_once(dias_gracia=args.dias_gracia)
    sys.stdout.write(json.dumps(resultado, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
