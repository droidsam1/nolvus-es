"""Traduce con una API (sin modelo local) lo que INSTALAR.bat deja en inglés.

Parte de lo que dejó el instalador en instalacion/datos (español oficial y traducciones de Nexus),
prepara la cola de textos pendientes de TU Nolvus, la envía a la API por lotes (pide confirmación
antes) y vuelve a generar el mod. Se puede cortar y repetir.

Uso:
    python -m nolvus_es.resto                 (lo normal: TRADUCIR_RESTO.bat)
    python -m nolvus_es.resto --solo-preparar (cuenta lo pendiente; no usa la API ni toca el mod)
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from . import glossary, inventory, lotes, phase2, translate
from .instalador import MOD_ES, REPO, _instancia, menus_de_terceros, mo2_abierto, titulo
from .mcm import scan
from .mo2 import Instance
from .pack import pack


class SinNuestroMod(Instance):
    """Al buscar menús, nuestro propio mod no cuenta como «ya está en español»."""

    def enabled_mods(self) -> list[str]:
        return [m for m in super().enabled_mods() if m != MOD_ES]


def preparar(inst: Instance, data: Path) -> dict:
    titulo("1/3 Buscando lo que falta (unos minutos)")
    print(f"  glosario oficial: {glossary.build(data)['terminos']} términos", flush=True)
    # Inventario desde cero: así se recogen los mods añadidos o actualizados
    (data / "plugins.json").unlink(missing_ok=True)
    shutil.rmtree(data / "extract", ignore_errors=True)
    inventory.extract(argparse.Namespace(instance=str(inst.root), profile=inst.profile,
                                         out=str(data), budget=float("inf")))
    menus = scan(SinNuestroMod(inst.root, inst.profile))
    (data / "mcm_inventory.json").write_text(json.dumps(menus, ensure_ascii=False, indent=1), encoding="utf-8")
    phase2.run(data, data / "oficial_completo")
    return translate.prepare(data)


def empaquetar(inst: Instance, data: Path) -> None:
    destino = inst.mods_dir / MOD_ES
    print(json.dumps(pack(data, destino, data / "oficial_completo"), ensure_ascii=False, indent=1))
    # Los menús traducidos por personas siguen mandando sobre los de la IA
    descargas = data.parent / "descargas"
    extraidos = {p.name: p for p in descargas.iterdir() if p.is_dir()} if descargas.exists() else {}
    menus_de_terceros(extraidos, destino, data)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--instancia")
    ap.add_argument("--perfil")
    ap.add_argument("--trabajo", help="la misma carpeta de trabajo que usó el instalador")
    ap.add_argument("--config", default=str(REPO / "API.txt"))
    ap.add_argument("--si", action="store_true", help="no preguntar nada")
    ap.add_argument("--solo-preparar", action="store_true")
    a = ap.parse_args(argv)
    data = (Path(a.trabajo) if a.trabajo else REPO / "instalacion") / "datos"
    if not (data / "official.json.gz").exists():
        sys.exit("Primero ejecuta INSTALAR.bat: falta lo que prepara en instalacion\\datos.")
    cfg = None if a.solo_preparar else lotes.leer_config(Path(a.config))   # sin clave, mejor saberlo ya
    inst = _instancia(a)
    if not a.solo_preparar:
        if not (inst.mods_dir / MOD_ES).exists():
            sys.exit(f"No está el mod «{MOD_ES}». Ejecuta antes INSTALAR.bat.")
        if mo2_abierto():
            sys.exit("Cierra Mod Organizer y vuelve a ejecutar.")
    stats = preparar(inst, data)
    pendiente = stats.get("pending", {})
    print(f"  Pendiente: {pendiente.get('textos', 0):,} textos, {pendiente.get('palabras', 0):,} palabras")
    if a.solo_preparar:
        return
    titulo("2/3 Traduciendo con la API (antes de enviar verás el tamaño y podrás decir que no)")
    lotes.auto(data, cfg, cfg["max_palabras"], a.si, True, 300)
    titulo("3/3 Actualizando el mod")
    empaquetar(inst, data)
    if cfg["max_palabras"]:
        print("\nHa sido un envío de prueba. Si te gusta el resultado, borra el número de max_palabras "
              "en API.txt y vuelve a ejecutar.")


if __name__ == "__main__":
    main()
