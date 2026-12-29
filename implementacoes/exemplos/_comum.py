"""Argumentos comuns aos exemplos."""

import argparse
import os


def argumentos(descricao: str) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=descricao)
    p.add_argument("--dataset", default=os.environ.get("THREEW_DATASET", "dataset/"),
                   help="pasta dataset/ de um clone do repositório do 3W (2.0.0); "
                        "se não existir, o 3W Toolkit baixa o conjunto")
    p.add_argument("--rapido", action="store_true",
                   help="poucos eventos e épocas, para conferir que tudo roda (os números não valem)")
    return p.parse_args()
