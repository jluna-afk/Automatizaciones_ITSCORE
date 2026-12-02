import argparse
import ast
import difflib
import io
import tokenize
from pathlib import Path

CARPETAS_IGNORADAS = {"venv", ".venv", "__pycache__", ".git", ".vscode"}

MAPEO = {
    "validar_mensaje_snackbar_async_crear": {
        "nuevo": "validar_mensaje_snackbar_async",
        "kwargs": 'accion="CREAR"',
    },
    "validar_mensaje_snackbar_async_eliminar": {
        "nuevo": "validar_mensaje_snackbar_async",
        "kwargs": 'accion="ELIMINAR"',
    },
    "validar_mensaje_snackbar_async_eliminar_click_click": {
        "nuevo": "validar_mensaje_snackbar_async",
        "kwargs": 'accion="ELIMINAR"',
    },
    "validar_mensaje_snackbar_async_guardar": {
        "nuevo": "validar_mensaje_snackbar_async",
        "kwargs": 'accion="GUARDAR"',
    },
    "validar_mensaje_snackbar_async_guardar_boton": {
        "nuevo": "validar_mensaje_snackbar_async",
        "kwargs": 'accion="GUARDAR"',
    },
    "copiar_y_pegar_importe_2": {
        "nuevo": "copiar_y_pegar_importe",
        "kwargs": 'id_origen="importe2", limpiar_formato=False',
    },
    "copiar_y_pegar_importe_3": {
        "nuevo": "copiar_y_pegar_importe",
        "kwargs": 'id_origen="importe3"',
    },
    "copiar_y_pegar_importe_6": {
        "nuevo": "copiar_y_pegar_importe",
        "kwargs": 'id_origen="importe6"',
    },
    "find_and_click_with_retries": {
        "nuevo": "find_and_click",
        "kwargs": None,
    },
    "click_con_js": {
        "nuevo": "find_and_click_via_js",
        "kwargs": "wait_time=30",
        "solo_si_falta_wait_time": True,
    },
}


def termina_en_coma(fragmento_llamada: str) -> bool:
    tokens = [
        tok
        for tok in tokenize.generate_tokens(io.StringIO(fragmento_llamada).readline)
        if tok.type not in (
            tokenize.NL,
            tokenize.NEWLINE,
            tokenize.INDENT,
            tokenize.DEDENT,
            tokenize.COMMENT,
            tokenize.ENDMARKER,
        )
    ]
    return len(tokens) >= 2 and tokens[-2].type == tokenize.OP and tokens[-2].string == ","


def refactorizar_archivo(archivo: Path) -> tuple[str, str, list[str]]:
    texto = archivo.read_text(encoding="utf-8")
    arbol = ast.parse(texto)
    advertencias = []

    lineas = texto.splitlines(keepends=True)
    inicios = []
    pos = 0
    for linea in lineas:
        inicios.append(pos)
        pos += len(linea)

    def a_indice(lineno: int, col_offset: int) -> int:
        linea = lineas[lineno - 1]
        char_col = len(linea.encode("utf-8")[:col_offset].decode("utf-8"))
        return inicios[lineno - 1] + char_col

    ediciones: list[tuple[int, int, str]] = []

    # 1. Registrar nombres que ya se importan desde base_page (no mapeados)
    vistos_en_archivo = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.ImportFrom) and nodo.module and "base_page" in nodo.module:
            for alias in nodo.names:
                if alias.name not in MAPEO:
                    vistos_en_archivo.add(alias.name)

    # 2. Actualizar imports de base_page sin duplicados
    for nodo in ast.walk(arbol):
        if not (isinstance(nodo, ast.ImportFrom) and nodo.module and "base_page" in nodo.module):
            continue
        if not any(alias.name in MAPEO for alias in nodo.names):
            continue

        tiene_alias_custom = any(alias.name in MAPEO and alias.asname for alias in nodo.names)
        if tiene_alias_custom:
            advertencias.append(f"Línea {nodo.lineno}: import con alias 'as', revisar manualmente.")
            continue

        nuevos_items = []
        for alias in nodo.names:
            if alias.name in MAPEO:
                destino = MAPEO[alias.name]["nuevo"]
                if destino not in vistos_en_archivo:
                    nuevos_items.append(destino)
                    vistos_en_archivo.add(destino)
            else:
                item = f"{alias.name} as {alias.asname}" if alias.asname else alias.name
                nuevos_items.append(item)

        prefijo_modulo = "." * nodo.level + (nodo.module or "")
        indent = " " * nodo.col_offset

        if not nuevos_items:
            inicio = inicios[nodo.lineno - 1]
            fin = inicios[nodo.end_lineno - 1] + len(lineas[nodo.end_lineno - 1])
            ediciones.append((inicio, fin, ""))
        elif nodo.lineno == nodo.end_lineno:
            reemplazo = f"from {prefijo_modulo} import {', '.join(nuevos_items)}"
            ediciones.append((
                a_indice(nodo.lineno, nodo.col_offset),
                a_indice(nodo.end_lineno, nodo.end_col_offset),
                reemplazo,
            ))
        else:
            bloque = ",\n".join(f"{indent}    {item}" for item in nuevos_items)
            reemplazo = f"from {prefijo_modulo} import (\n{bloque},\n{indent})"
            ediciones.append((
                a_indice(nodo.lineno, nodo.col_offset),
                a_indice(nodo.end_lineno, nodo.end_col_offset),
                reemplazo,
            ))

    # 3. Actualizar llamadas a las funciones mapeadas
    for nodo in ast.walk(arbol):
        if not isinstance(nodo, ast.Call):
            continue

        if isinstance(nodo.func, ast.Name) and nodo.func.id in MAPEO:
            viejo = nodo.func.id
            fn_start = a_indice(nodo.func.lineno, nodo.func.col_offset)
            fn_end = a_indice(nodo.func.end_lineno, nodo.func.end_col_offset)
        elif isinstance(nodo.func, ast.Attribute) and nodo.func.attr in MAPEO:
            viejo = nodo.func.attr
            fn_end = a_indice(nodo.func.end_lineno, nodo.func.end_col_offset)
            fn_start = fn_end - len(viejo)
        else:
            continue

        regla = MAPEO[viejo]

        # Proteger si find_and_click_with_retries recibía el parámetro retries
        if viejo == "find_and_click_with_retries":
            tiene_retries = len(nodo.args) > 3 or any(kw.arg == "retries" for kw in nodo.keywords)
            if tiene_retries:
                advertencias.append(
                    f"Línea {nodo.lineno}: find_and_click_with_retries usa 'retries', revisar manualmente."
                )
                continue

        kwargs_extra = regla["kwargs"]
        if regla.get("solo_si_falta_wait_time"):
            ya_tiene_wait = len(nodo.args) >= 3 or any(kw.arg == "wait_time" for kw in nodo.keywords)
            if ya_tiene_wait:
                kwargs_extra = None

        ediciones.append((fn_start, fn_end, regla["nuevo"]))

        if kwargs_extra:
            call_start = a_indice(nodo.lineno, nodo.col_offset)
            call_end = a_indice(nodo.end_lineno, nodo.end_col_offset)
            fragmento = texto[call_start:call_end]
            prefijo = " " if termina_en_coma(fragmento) else ", "
            ediciones.append((call_end - 1, call_end - 1, f"{prefijo}{kwargs_extra}"))

    if not ediciones:
        return texto, texto, advertencias

    # Aplicar de atrás hacia adelante verificando que no haya solapamientos
    ediciones.sort(key=lambda e: (e[0], e[1]), reverse=True)
    nuevo_texto = texto
    ultimo_inicio = len(texto) + 1
    for inicio, fin, reemplazo in ediciones:
        if fin > ultimo_inicio:
            advertencias.append("Se detectó solapamiento de ediciones; archivo omitido por seguridad.")
            return texto, texto, advertencias
        nuevo_texto = nuevo_texto[:inicio] + reemplazo + nuevo_texto[fin:]
        ultimo_inicio = inicio

    # Validar sintaxis antes de devolver
    ast.parse(nuevo_texto)
    return texto, nuevo_texto, advertencias


def main():
    parser = argparse.ArgumentParser(description="Refactor seguro del bloque 1 de base_page.py")
    parser.add_argument(
        "--aplicar",
        action="store_true",
        help="Guarda los cambios en disco. Sin este flag solo muestra vista previa.",
    )
    args = parser.parse_args()

    raiz = Path(".")
    archivos_modificados = 0
    total_advertencias = 0

    for archivo in sorted(raiz.rglob("*.py")):
        if any(p in CARPETAS_IGNORADAS for p in archivo.parts):
            continue
        if archivo.name in {"base_page.py", "auditar_base_page.py", Path(__file__).name}:
            continue

        original, modificado, advertencias = refactorizar_archivo(archivo)

        for adv in advertencias:
            total_advertencias += 1
            print(f"⚠️  {archivo} -> {adv}")

        if original == modificado:
            continue

        archivos_modificados += 1
        diff = difflib.unified_diff(
            original.splitlines(),
            modificado.splitlines(),
            fromfile=f"a/{archivo}",
            tofile=f"b/{archivo}",
            lineterm="",
            n=1,
        )
        print("\n" + "=" * 70)
        for linea in diff:
            print(linea)

        if args.aplicar:
            archivo.write_text(modificado, encoding="utf-8")

    print("\n" + "=" * 70)
    modo = "APLICADO" if args.aplicar else "VISTA PREVIA (no se modificó ningún archivo)"
    print(f"Modo: {modo}")
    print(f"Archivos afectados: {archivos_modificados} | Advertencias: {total_advertencias}")
    if not args.aplicar and archivos_modificados:
        print("Si todo se ve bien, corré: python refactor_bloque_seguro.py --aplicar")


if __name__ == "__main__":
    main()