# Portal Code · FUGA-02 · Demo de terminal: 100 ventas al mismo tiempo
# A) stock guardado como un número que se lee y se sobrescribe
# B) libro de movimientos (kardex.py): el stock se calcula
# Uso:  py demo.py      (no necesita instalar nada)
import os
import random
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor

from kardex import conectar, registrar, stock

INICIAL, VENTAS, PRODUCTO = 200, 100, "Rollo de tela azul"
for f in ("numero.db", "inventario.db"):
    if os.path.exists(f):
        os.remove(f)

# ---------- A) El número editable ----------
db = sqlite3.connect("numero.db")
db.execute("CREATE TABLE productos (nombre TEXT PRIMARY KEY, stock INTEGER)")
db.execute("INSERT INTO productos VALUES (?, ?)", (PRODUCTO, INICIAL))
db.commit()


def vender_numero(_):
    c = sqlite3.connect("numero.db", timeout=30)
    actual = c.execute("SELECT stock FROM productos WHERE nombre = ?", (PRODUCTO,)).fetchone()[0]
    time.sleep(random.uniform(0, 0.01))  # lo que tarda la caja, la red o el Excel
    c.execute("UPDATE productos SET stock = ? WHERE nombre = ?", (actual - 1, PRODUCTO))
    c.commit()
    c.close()


# ---------- B) El libro de movimientos ----------
k = conectar("inventario.db")
registrar(k, PRODUCTO, INICIAL, "inventario inicial", "almacen")


def vender_kardex(i):
    c = conectar("inventario.db")
    registrar(c, PRODUCTO, -1, "venta", f"caja_{i % 5 + 1}")
    c.close()


print(f"Inventario inicial: {INICIAL} rollos")
print(f"{VENTAS} ventas al mismo tiempo...\n")
real = INICIAL - VENTAS

for titulo, vender, leer in (
    ("[A] Stock como numero editable", vender_numero,
     lambda: db.execute("SELECT stock FROM productos").fetchone()[0]),
    ("[B] Libro de movimientos", vender_kardex, lambda: stock(k, PRODUCTO)),
):
    with ThreadPoolExecutor(max_workers=20) as pool:
        list(pool.map(vender, range(VENTAS)))
    sistema = leer()
    print(titulo)
    print(f"    El sistema dice:   {sistema}")
    print(f"    En el almacen hay: {real}")
    print(f"    Unidades fantasma: {sistema - real}\n")
