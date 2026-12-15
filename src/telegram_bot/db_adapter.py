# -*- coding: utf-8 -*-
"""
Adaptador de Persistencia Dual (Neon PostgreSQL + SQLite fallback).
- Producción (DATABASE_URL=postgresql://...): usa psycopg v3 ConnectionPool con min_size=0
  (compatible con Scale-to-Zero de Neon Free Tier) + reintento en arranque en frío.
- Desarrollo / Tests sin DATABASE_URL: usa SQLite local (data/radar_usuarios.db) sin dependencias.
- Expone DualRow compatible con row[0], row["columna"] y dict(row), idéntico a sqlite3.Row.
"""
import os
import re
import sqlite3
import time
from pathlib import Path
from typing import Any, Iterable, List, Optional, Sequence

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_SQLITE_PATH = BASE_DIR / "data" / "radar_usuarios.db"
MIGRATIONS_DIR = BASE_DIR / "migrations"

_PG_POOL = None


def _cargar_dotenv_si_existe():
    """Carga variables de .env / .env.local en os.environ sin sobrescribir las ya definidas."""
    for nombre in (".env", ".env.local"):
        p = BASE_DIR / nombre
        if not p.exists():
            continue
        try:
            for linea in p.read_text(encoding="utf-8").splitlines():
                s = linea.strip()
                if not s or s.startswith("#") or "=" not in s:
                    continue
                if s.startswith("export "):
                    s = s[7:].strip()
                k, _, v = s.partition("=")
                k = k.strip()
                v = v.strip()
                if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
                    v = v[1:-1]
                if k and k not in os.environ:
                    os.environ[k] = v
        except Exception:
            pass


_cargar_dotenv_si_existe()


def es_postgres(dsn: Optional[str] = None) -> bool:
    url = (dsn if dsn is not None else os.getenv("DATABASE_URL", "")).strip()
    return url.startswith("postgres://") or url.startswith("postgresql://")


def traducir_placeholders_pg(sql: str, escape_percent: bool = True) -> str:
    """
    Convierte placeholders '?' de SQLite a '%s' de psycopg ignorando literales entre comillas simples.
    Si escape_percent=True (cuando se pasan parámetros a psycopg v3), escapa todos los '%'
    literales (incluidos los de patrones LIKE '%...%') como '%%'.
    """
    out = []
    en_comilla = False
    i = 0
    n = len(sql)
    while i < n:
        ch = sql[i]
        if ch == "'":
            en_comilla = not en_comilla
            out.append(ch)
        elif ch == "?" and not en_comilla:
            out.append("%s")
        elif ch == "%" and escape_percent:
            out.append("%%")
        else:
            out.append(ch)
        i += 1
    return "".join(out)


class DualRow:
    """Fila compatible con sqlite3.Row: soporta row[0], row['col'], dict(row) y 'col' in row."""

    def __init__(self, columns: Sequence[str], values: Sequence[Any]):
        self._cols = tuple(columns)
        self._vals = tuple(values)
        self._map = dict(zip(self._cols, self._vals))

    def __getitem__(self, key):
        if isinstance(key, (int, slice)):
            return self._vals[key]
        return self._map[key]

    def get(self, key: str, default=None):
        return self._map.get(key, default)

    def keys(self):
        return self._cols

    def __iter__(self):
        return iter(self._cols)

    def __len__(self):
        return len(self._vals)

    def __contains__(self, key):
        return key in self._map

    def items(self):
        return self._map.items()

    def __repr__(self):
        return f"DualRow({self._map!r})"


class PgCursorWrapper:
    """Envuelve un cursor psycopg para ofrecer la misma API que sqlite3.Cursor (placeholders '?', DualRow)."""

    def __init__(self, pg_cursor):
        self._cur = pg_cursor
        self.lastrowid: Optional[int] = None

    def execute(self, sql: str, params: Optional[Sequence[Any]] = None):
        if not params:
            pg_sql = traducir_placeholders_pg(sql, escape_percent=False)
            self._cur.execute(pg_sql)
        else:
            pg_sql = traducir_placeholders_pg(sql, escape_percent=True)
            self._cur.execute(pg_sql, tuple(params))
        return self

    def executemany(self, sql: str, seq_of_params: Iterable[Sequence[Any]]):
        pg_sql = traducir_placeholders_pg(sql, escape_percent=True)
        self._cur.executemany(pg_sql, [tuple(p) for p in seq_of_params])
        return self

    def _wrap_row(self, raw):
        if raw is None:
            return None
        cols = [d.name for d in (self._cur.description or [])]
        return DualRow(cols, raw)

    def fetchone(self):
        return self._wrap_row(self._cur.fetchone())

    def fetchall(self) -> List[DualRow]:
        cols = [d.name for d in (self._cur.description or [])]
        return [DualRow(cols, r) for r in self._cur.fetchall()]

    @property
    def rowcount(self) -> int:
        return self._cur.rowcount

    def close(self):
        self._cur.close()


class PgConnectionWrapper:
    """Envuelve una conexión psycopg obtenida del ConnectionPool devolviéndola al pool en close()."""

    def __init__(self, pool, conn):
        self._pool = pool
        self._conn = conn
        self._closed = False
        self.is_postgres = True

    def cursor(self) -> PgCursorWrapper:
        return PgCursorWrapper(self._conn.cursor())

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        if not self._closed:
            self._closed = True
            try:
                # Cerrar limpiamente transacciones de solo lectura antes de devolver al pool (evita warning INTRANS)
                if getattr(self._conn.info, "transaction_status", 0) != 0:
                    self._conn.rollback()
            except Exception:
                pass
            if self._pool is not None:
                self._pool.putconn(self._conn)
            else:
                self._conn.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type:
            self.rollback()
        else:
            self.commit()
        self.close()


def _get_pg_pool():
    global _PG_POOL
    if _PG_POOL is None:
        from psycopg_pool import ConnectionPool

        dsn = os.getenv("DATABASE_URL", "").strip()
        _PG_POOL = ConnectionPool(
            conninfo=dsn,
            min_size=0,        # Permite Scale-to-Zero real en Neon Free Tier
            max_size=4,        # Seguro para Render Free + Neon pooled (-pooler)
            max_idle=60,       # Cierra conexiones inactivas tras 60s
            timeout=15,
            kwargs={"connect_timeout": 10},
        )
    return _PG_POOL


def obtener_conexion_dual(sqlite_path: Optional[Path] = None):
    """Devuelve conexión PostgreSQL (Neon pooled con 1 retry cold-start) o SQLite local."""
    if es_postgres():
        last_err = None
        for intento in range(2):
            try:
                pool = _get_pg_pool()
                conn = pool.getconn(timeout=12)
                return PgConnectionWrapper(pool, conn)
            except Exception as e:
                last_err = e
                if intento == 0:
                    time.sleep(1.2)
        raise RuntimeError(f"Error conectando a Neon PostgreSQL tras reintento: {last_err}")

    path = Path(sqlite_path or DEFAULT_SQLITE_PATH)
    if str(path) != ":memory:":
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    return conn


def ejecutar_migraciones_postgres(dsn_direct: Optional[str] = None) -> int:
    """
    Ejecuta todos los archivos migrations/*.sql contra DATABASE_URL_DIRECT / DATABASE_URL_UNPOOLED
    (sin -pooler) siguiendo las buenas prácticas de Neon para migraciones DDL.
    """
    dsn = (
        dsn_direct
        or os.getenv("DATABASE_URL_DIRECT")
        or os.getenv("DATABASE_URL_UNPOOLED")
        or os.getenv("DATABASE_URL")
        or ""
    ).strip()
    if not es_postgres(dsn):
        raise ValueError("Se requiere DATABASE_URL_DIRECT, DATABASE_URL_UNPOOLED o DATABASE_URL apuntando a PostgreSQL.")

    if "-pooler" in dsn:
        print("⚠️ Aviso Neon: se recomienda usar DATABASE_URL_DIRECT (sin '-pooler') para migraciones DDL.")

    import psycopg

    sql_files = sorted(MIGRATIONS_DIR.glob("*.sql"))
    aplicados = 0
    with psycopg.connect(dsn, connect_timeout=15) as conn:
        with conn.cursor() as cur:
            for sf in sql_files:
                sql_txt = sf.read_text(encoding="utf-8")
                cur.execute(sql_txt)
                aplicados += 1
                print(f"✅ Migración PostgreSQL aplicada: {sf.name}")
        conn.commit()
    return aplicados


if __name__ == "__main__":
    import sys

    if "--migrate" in sys.argv:
        if es_postgres(os.getenv("DATABASE_URL_DIRECT") or os.getenv("DATABASE_URL_UNPOOLED") or os.getenv("DATABASE_URL")):
            n = ejecutar_migraciones_postgres()
            print(f"🚀 {n} migración(es) aplicadas en Neon PostgreSQL.")
        else:
            from src.telegram_bot.database import inicializar_bd

            inicializar_bd()
            print("ℹ️ Sin DATABASE_URL PostgreSQL: inicializado SQLite local correctamente.")
    else:
        print(f"Motor activo: {'Neon PostgreSQL' if es_postgres() else 'SQLite local (' + str(DEFAULT_SQLITE_PATH) + ')'}")
