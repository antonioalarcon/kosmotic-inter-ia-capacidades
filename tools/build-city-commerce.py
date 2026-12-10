#!/usr/bin/env python3
"""Genera el directorio E07. Los expedientes y borradores quedan fuera de Git.

Para revisar, usa --preview en una copia no versionada. Para la salida final,
usa solo el extracto de datos públicos autorizado. Sin dependencias ni JS nuevo.
"""
import argparse
import datetime
import html
import json
import re
import sys
import unicodedata
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

FIELDS = {"id", "nombre", "categoria", "descripcion", "municipio", "zona", "url",
          "etiqueta_enlace", "verificado_el", "aprobado", "colaboracion_declarable", "maps_url"}
REQUIRED = {"id", "nombre", "categoria", "descripcion", "municipio", "aprobado",
            "colaboracion_declarable"}
STATUS_OFF = "Conocer Comercio Local · Directorio no disponible"
STATUS_ON = "Descubrir comercios de Rivas"
NOTE_OFF = '<p class="note">El directorio público todavía no está disponible.</p>'

def valid_link(url):
    try:
        p = urlsplit(url)
        return bool(p.scheme == "https" and p.hostname and not p.username and
                    not p.password and not any(ch.isspace() or ch == "\\" for ch in url))
    except ValueError:
        return False

def valid_maps_link(url):
    if not valid_link(url):
        return False
    p = urlsplit(url)
    q = parse_qs(p.query)
    if p.netloc == "www.google.com" and p.path == "/maps" and not p.fragment:
        return (set(q) == {"q", "ftid"} and len(q["q"]) == 1 and len(q["ftid"]) == 1
                and bool(re.fullmatch(r"0x[0-9a-fA-F]+:0x[0-9a-fA-F]+", q["ftid"][0])))
    return (p.netloc == "www.google.com" and p.path == "/maps/dir/" and not p.fragment
            and set(q) == {"api", "destination", "destination_place_id"} and q["api"] == ["1"]
            and len(q["destination"]) == 1 and len(q["destination_place_id"]) == 1
            and bool(re.fullmatch(r"[A-Za-z0-9_-]+", q["destination_place_id"][0])))

def load_entries(data, preview):
    if not isinstance(data, list) or len(data) > 6:
        raise ValueError("El lote debe contener de cero a seis fichas.")
    ids = set()
    for row in data:
        if not isinstance(row, dict) or set(row) - FIELDS or REQUIRED - set(row):
            raise ValueError("Usa solo los campos editoriales públicos previstos.")
        for k, v in row.items():
            if k in {"aprobado", "colaboracion_declarable"}:
                if type(v) is not bool:
                    raise ValueError(f"{k}: se espera true o false.")
            elif not isinstance(v, str) or not v.strip() or len(v) > (1000 if k in {"url", "maps_url"} else 360):
                raise ValueError(f"{k}: se espera un texto breve no vacío.")
        slug = row["id"]
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug) or len(slug)>60 or slug in ids:
            raise ValueError(f"ID no válido o repetido: {slug}")
        ids.add(slug)
        if row["municipio"] != "Rivas-Vaciamadrid":
            raise ValueError("Este piloto solo admite Rivas-Vaciamadrid.")
        url, label = row.get("url"), row.get("etiqueta_enlace")
        if bool(url) != bool(label) or (url and not valid_link(url)):
            raise ValueError(f"{slug}: se requieren enlace HTTPS y texto descriptivo.")
        if row.get("maps_url") and not valid_maps_link(row["maps_url"]):
            raise ValueError(f"{slug}: se requiere un enlace de Google Maps a un establecimiento identificado.")
        if row.get("verificado_el"):
            day = datetime.date.fromisoformat(row["verificado_el"])
            if day.isoformat() != row["verificado_el"] or day > datetime.date.today():
                raise ValueError(f"{slug}: fecha de verificación inválida.")
        if not preview and not (row["aprobado"] and url and row.get("verificado_el")):
            raise ValueError(f"{slug}: falta autorización, enlace o fecha de verificación.")
    return sorted(data, key=lambda x: unicodedata.normalize("NFD", x["nombre"].casefold()))

def section(rows, preview):
    if not rows:
        return NOTE_OFF
    esc = lambda s: html.escape(s, quote=True)
    cards = []
    for row in rows:
        where = ", ".join(esc(row[k]) for k in ("zona", "municipio") if row.get(k))
        url = urlsplit(row.get("url", ""))
        municipal = (url.hostname == "todoenrivas.rivasciudad.es" and url.path.startswith("/es/shops/"))
        logo = "<img src=\"../assets/todo-en-rivas.svg\" width=\"110\" height=\"20\" alt=\"\" style=\"display:block;background:#fff;border-radius:4px;padding:4px;box-sizing:content-box;margin-bottom:4px\">" if municipal else ""
        link = (f'<p><a href="{esc(row["url"])}">{logo}{esc(row["etiqueta_enlace"])}</a></p>'
                if row.get("url") else '<p>Enlace público pendiente de verificar.</p>')
        label = ("<p>Colaboración de marketing con KosmoTIC.</p>"
                 if row["colaboracion_declarable"] else "")
        visit = (f'<p><a class="cta secondary" href="{esc(row["maps_url"])}" '
                 'aria-label="Visita este local en Google Maps">Visita este local</a></p>'
                 if row.get("maps_url") else "")
        pending = "<p>Ficha en revisión.</p>" if preview and not row["aprobado"] else ""
        cards.append(f'<li><article id="e07-{row["id"]}"><h4>{esc(row["nombre"])}</h4>'
                     f'<p>{esc(row["categoria"])} · {where}</p>'
                     f'<p>{esc(row["descripcion"])}</p>{visit}{link}{label}{pending}</article></li>')
    notice = "<p><strong>Vista previa interna: no publicar.</strong></p>" if preview else ""
    relation = ("<p>Cuando se indica, KosmoTIC colabora en marketing con el establecimiento.</p>"
                if any(r["colaboracion_declarable"] for r in rows) else "")
    return (notice+'<p>Primera selección de comercios y servicios locales, sin registro. '
            'No es un directorio completo ni una valoración de los negocios.</p>'+relation
            +'<ul class="grid two" aria-label="Comercios del piloto">\n'+"\n".join(cards)
            +'</ul><p><a href="#areas">Volver a los espacios de City</a></p>')

def replace(text, key, value, js=False):
    a, b = ((f"/* E07:{key} */", f"/* /E07:{key} */") if js
            else (f"<!-- E07:{key} -->", f"<!-- /E07:{key} -->"))
    pattern = re.escape(a) + ".*?" + re.escape(b)
    result, count = re.subn(pattern, lambda _: a+value+b, text, flags=re.S)
    if count != 1:
        raise ValueError(f"Marcador único ausente: {key}")
    return result

def render(root, rows, preview):
    status = STATUS_ON if rows else STATUS_OFF
    city, script, portal = [root / p for p in ("city/index.html", "city/script.js", "city/portal/index.html")]
    i, j, p = [x.read_text(encoding="utf-8") for x in (city, script, portal)]
    i = replace(i, "status", status)
    j = replace(j, "status", json.dumps(status, ensure_ascii=False), True)
    description = ("Selección inicial de comercios y servicios de Rivas-Vaciamadrid."
                   if rows else "Presentación del espacio. El directorio público todavía no está disponible.")
    j = replace(j, "description", json.dumps(description, ensure_ascii=False), True)
    p = replace(p, "available", " y selección de comercios de Rivas" if rows else "")
    p = replace(p, "unavailable", "" if rows else "directorio comercial, ")
    p = replace(p, "label", status if rows else "Directorio todavía no disponible")
    p = replace(p, "directory", "\n        "+section(rows, preview)+"\n        ")
    for path, output in ((city, i), (script, j), (portal, p)):
        path.write_text(output, encoding="utf-8")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="raíz de la copia de City")
    parser.add_argument("--input", type=Path, required=True, help="extracto público JSON")
    parser.add_argument("--preview", action="store_true", help="solo en una copia no versionada")
    args = parser.parse_args()
    root = args.root.resolve()
    try:
        if args.preview and any((p/".git").is_file() or (p/".git"/"HEAD").is_file()
                                for p in (root, *root.parents)):
            raise ValueError("No hagas una vista previa dentro de un repositorio.")
        rows = load_entries(json.loads(args.input.read_text(encoding="utf-8")), args.preview)
        render(root, rows, args.preview)
    except (ValueError, OSError) as exc:
        print(f"E07: {exc}", file=sys.stderr)
        return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
