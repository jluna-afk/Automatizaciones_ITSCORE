import ast
from collections import defaultdict
from pathlib import Path

CARPETAS_IGNORADAS = {"venv", ".venv", "__pycache__", ".git", ".vscode"}


def encontrar_base_page(raiz: Path) -> Path:
    for ruta in raiz.rglob("base_page.py"):
        if not any(p in CARPETAS_IGNORADAS for p in ruta.parts):
            return ruta
    raise FileNotFoundError("No se encontró base_page.py en el proyecto.")


def obtener_definiciones(archivo: Path) -> set[str]:
    arbol = ast.parse(archivo.read_text(encoding="utf-8"))
    return {
        nodo.name
        for nodo in arbol.body
        if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
    }


def obtener_referencias(archivo: Path, definiciones: set[str]) -> set[str]:
    arbol = ast.parse(archivo.read_text(encoding="utf-8"))
    usadas = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Name) and nodo.id in definiciones:
            usadas.add(nodo.id)
        elif isinstance(nodo, ast.Attribute) and nodo.attr in definiciones:
            usadas.add(nodo.attr)
    return usadas


def main():
    raiz = Path(".")
    base_page = encontrar_base_page(raiz)
    definiciones = obtener_definiciones(base_page)

    uso_por_archivo = {}
    archivos_por_funcion = defaultdict(list)

    for archivo in sorted(raiz.rglob("*.py")):
        if any(p in CARPETAS_IGNORADAS for p in archivo.parts):
            continue
        if archivo.resolve() == base_page.resolve() or archivo.name == Path(__file__).name:
            continue

        usadas = obtener_referencias(archivo, definiciones)
        if usadas:
            ruta_rel = str(archivo)
            uso_por_archivo[ruta_rel] = sorted(usadas)
            for fn in usadas:
                archivos_por_funcion[fn].append(ruta_rel)

    # Detectar funciones usadas solo internamente dentro de base_page.py
    uso_interno = obtener_referencias(base_page, definiciones)

    print("=" * 70)
    print("1. FUNCIONES USADAS POR ARCHIVO")
    print("=" * 70)
    for archivo, funciones in uso_por_archivo.items():
        print(f"\n📄 {archivo}")
        for fn in funciones:
            print(f"   - {fn}")

    print("\n" + "=" * 70)
    print("2. RESUMEN DE USO DE base_page.py")
    print("=" * 70)
    for fn in sorted(definiciones):
        archivos = archivos_por_funcion[fn]
        if archivos:
            print(f"✅ {fn} ({len(archivos)} archivo/s)")

    sin_uso = sorted(definiciones - set(archivos_por_funcion.keys()))
    print("\n" + "=" * 70)
    print("3. NO USADAS EN NINGÚN TEST (CANDIDATAS A ELIMINAR)")
    print("=" * 70)
    for fn in sin_uso:
        nota = "  ⚠️ (usada internamente en base_page.py)" if fn in uso_interno else ""
        print(f"❌ {fn}{nota}")


if __name__ == "__main__":
    main()