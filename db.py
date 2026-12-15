"""Capa de acceso a datos para la Biblioteca Personal usando KeyDB / Redis."""

from __future__ import annotations

import json
import os
from typing import Any

import redis
from dotenv import load_dotenv

load_dotenv()

COUNTER_KEY = "biblioteca:next_id"
BOOK_PREFIX = "biblioteca:libro:"

ESTADOS_VALIDOS = ("Pendiente", "En lectura", "Leído")


class DatabaseConnectionError(RuntimeError):
    """Error lanzado cuando no es posible conectarse a KeyDB/Redis."""


def get_redis_client() -> redis.Redis:
    """Crea y verifica un cliente Redis/KeyDB a partir de variables de entorno."""
    redis_url = os.getenv("REDIS_URL", "").strip()
    try:
        if redis_url:
            client = redis.from_url(
                redis_url,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5,
            )
        else:
            host = os.getenv("KEYDB_HOST", "127.0.0.1")
            port = int(os.getenv("KEYDB_PORT", "6379"))
            db = int(os.getenv("KEYDB_DB", "0"))
            password = os.getenv("KEYDB_PASSWORD", "").strip() or None
            client = redis.Redis(
                host=host,
                port=port,
                db=db,
                password=password,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5,
            )
        client.ping()
        return client
    except (redis.RedisError, ValueError) as exc:
        raise DatabaseConnectionError(
            f"No se pudo conectar con KeyDB/Redis: {exc}"
        ) from exc


def _book_key(book_id: str | int) -> str:
    return f"{BOOK_PREFIX}{book_id}"


def listar_libros() -> list[dict[str, Any]]:
    """Devuelve todos los libros almacenados ordenados por ID numérico."""
    client = get_redis_client()
    libros: list[dict[str, Any]] = []
    for key in client.scan_iter(match=f"{BOOK_PREFIX}*"):
        raw = client.get(key)
        if not raw:
            continue
        try:
            libro = json.loads(raw)
            libros.append(libro)
        except json.JSONDecodeError:
            continue

    libros.sort(key=lambda item: int(item.get("id", 0)) if str(item.get("id", "")).isdigit() else 0)
    return libros


def obtener_libro(book_id: str | int) -> dict[str, Any] | None:
    """Obtiene un libro por su ID o devuelve None si no existe."""
    client = get_redis_client()
    raw = client.get(_book_key(book_id))
    if not raw:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


def crear_libro(
    titulo: str,
    autor: str,
    genero: str,
    estado: str,
    anio: str = "",
    isbn: str = "",
) -> dict[str, Any]:
    """Crea un nuevo libro con ID autoincremental y lo guarda en formato JSON."""
    client = get_redis_client()
    new_id = str(client.incr(COUNTER_KEY))
    libro = {
        "id": new_id,
        "titulo": titulo.strip(),
        "autor": autor.strip(),
        "genero": genero.strip(),
        "estado": estado.strip(),
        "anio": anio.strip(),
        "isbn": isbn.strip(),
    }
    client.set(_book_key(new_id), json.dumps(libro, ensure_ascii=False))
    return libro


def actualizar_libro(
    book_id: str | int,
    titulo: str,
    autor: str,
    genero: str,
    estado: str,
    anio: str = "",
    isbn: str = "",
) -> dict[str, Any] | None:
    """Actualiza un libro existente. Devuelve None si no existe."""
    client = get_redis_client()
    key = _book_key(book_id)
    if not client.exists(key):
        return None

    libro = {
        "id": str(book_id),
        "titulo": titulo.strip(),
        "autor": autor.strip(),
        "genero": genero.strip(),
        "estado": estado.strip(),
        "anio": anio.strip(),
        "isbn": isbn.strip(),
    }
    client.set(key, json.dumps(libro, ensure_ascii=False))
    return libro


def eliminar_libro(book_id: str | int) -> bool:
    """Elimina un libro por su ID. Devuelve True si se eliminó."""
    client = get_redis_client()
    deleted = client.delete(_book_key(book_id))
    return bool(deleted)


def buscar_libros(
    termino: str = "",
    campo: str = "todos",
    estado: str = "",
) -> list[dict[str, Any]]:
    """Filtra libros dinámicamente por término, campo y estado de lectura."""
    libros = listar_libros()
    termino_limpio = termino.strip().lower()
    estado_limpio = estado.strip()

    resultados: list[dict[str, Any]] = []
    for libro in libros:
        if estado_limpio and libro.get("estado") != estado_limpio:
            continue

        if termino_limpio:
            if campo == "titulo":
                coincide = termino_limpio in libro.get("titulo", "").lower()
            elif campo == "autor":
                coincide = termino_limpio in libro.get("autor", "").lower()
            elif campo == "genero":
                coincide = termino_limpio in libro.get("genero", "").lower()
            elif campo == "isbn":
                coincide = termino_limpio in libro.get("isbn", "").lower()
            else:
                texto = " ".join(
                    [
                        str(libro.get("titulo", "")),
                        str(libro.get("autor", "")),
                        str(libro.get("genero", "")),
                        str(libro.get("anio", "")),
                        str(libro.get("isbn", "")),
                    ]
                ).lower()
                coincide = termino_limpio in texto

            if not coincide:
                continue

        resultados.append(libro)

    return resultados


def obtener_estadisticas(libros: list[dict[str, Any]]) -> dict[str, int]:
    """Calcula métricas resumidas para las tarjetas del listado principal."""
    return {
        "total": len(libros),
        "leidos": sum(1 for b in libros if b.get("estado") == "Leído"),
        "en_lectura": sum(1 for b in libros if b.get("estado") == "En lectura"),
        "pendientes": sum(1 for b in libros if b.get("estado") == "Pendiente"),
    }
