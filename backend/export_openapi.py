"""Выводит схему OpenAPI в stdout без запуска HTTP-сервера."""

import json

from src.main import app


if __name__ == "__main__":
    print(json.dumps(app.openapi(), indent=2))
