# Portal Code · FUGA-02 · Inventario fantasma
# Libro de movimientos (kardex): el stock no se escribe, se calcula.
# Solo usa la biblioteca estándar de Python (sqlite3). Probar con:  py kardex.py
import sqlite3
from datetime import datetime

ESQUEMA = """
CREATE TABLE IF NOT EXISTS movimientos (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    producto TEXT    NOT NULL,
    cantidad INTEGER NOT NULL CHECK (cantidad <> 0),  -- + entra, - sale
    motivo   TEXT    NOT NULL,                        -- compra, venta, ajuste: merma...
    usuario  TEXT    NOT NULL,
    fecha    TEXT    NOT NULL
);
-- Los movimientos no se editan ni se borran: un error se corrige con otro movimiento.
CREATE TRIGGER IF NOT EXISTS no_editar BEFORE UPDATE ON movimientos
BEGIN SELECT RAISE(ABORT, 'Los movimientos no se editan: registra un ajuste'); END;
CREATE TRIGGER IF NOT EXISTS no_borrar BEFORE DELETE ON movimientos
BEGIN SELECT RAISE(ABORT, 'Los movimientos no se borran: registra un ajuste'); END;
"""


def conectar(ruta="inventario.db"):
    db = sqlite3.connect(ruta, timeout=30, isolation_level=None)  # transacciones manuales
    db.executescript(ESQUEMA)
    return db


def stock(db, producto):
    # Paso 2: el stock no se escribe, se calcula
    fila = db.execute(
        "SELECT COALESCE(SUM(cantidad), 0) "
        "FROM movimientos WHERE producto = ?",
        (producto,),
    ).fetchone()
    return fila[0]


def registrar(db, producto, cantidad, motivo, usuario):
    """Paso 1: cada entrada y salida queda anotada, con quién, cuándo y por qué.
    Una salida solo se registra si hay stock: nadie vende lo que no existe."""
    db.execute("BEGIN IMMEDIATE")  # una escritura a la vez: dos ventas no se pisan
    try:
        if cantidad < 0 and stock(db, producto) + cantidad < 0:
            raise ValueError(f"Sin stock suficiente de {producto}")
        db.execute(
            "INSERT INTO movimientos (producto, cantidad, motivo, usuario, fecha) "
            "VALUES (?, ?, ?, ?, ?)",
            (producto, cantidad, motivo, usuario, datetime.now().isoformat(timespec="seconds")),
        )
        db.execute("COMMIT")
    except Exception:
        db.execute("ROLLBACK")
        raise


def ajustar(db, producto, conteo_fisico, motivo, usuario):
    """Paso 3: si el conteo no cuadra, no se corrige el número: se registra la diferencia."""
    diferencia = conteo_fisico - stock(db, producto)
    if diferencia:
        registrar(db, producto, diferencia, f"ajuste: {motivo}", usuario)
    return diferencia


def historial(db, producto):
    return db.execute(
        "SELECT fecha, cantidad, motivo, usuario FROM movimientos "
        "WHERE producto = ? ORDER BY id",
        (producto,),
    ).fetchall()


if __name__ == "__main__":
    import os

    if os.path.exists("kardex_ejemplo.db"):
        os.remove("kardex_ejemplo.db")
    db = conectar("kardex_ejemplo.db")
    p = "Rollo de tela azul"
    registrar(db, p, 20, "compra", "almacen")
    registrar(db, p, -5, "venta", "vendedor_1")
    registrar(db, p, -3, "venta", "vendedor_2")
    ajustar(db, p, 10, "merma, rollos dañados", "supervisor")  # el sistema decía 12

    print(f"{'FECHA':<20} {'CANT':>5}  {'MOTIVO':<30} USUARIO")
    for fecha, cant, motivo, usuario in historial(db, p):
        print(f"{fecha:<20} {cant:>+5}  {motivo:<30} {usuario}")
    print(f"\nStock calculado: {stock(db, p)}")
    try:
        db.execute("UPDATE movimientos SET cantidad = 99 WHERE id = 1")
    except sqlite3.DatabaseError as e:
        print(f"Intento de editar el pasado: {e}")
    db.close()
