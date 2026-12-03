import ast
from collections.abc import Iterator
from pathlib import Path

ALLOWED_MODULES = frozenset(
    {"bisect", "collections", "dataclasses", "functools", "heapq", "itertools", "math", "operator", "numpy", "pyxel"}
)
HIDDEN_NAMES = frozenset(
    {"open", "exec", "eval", "compile", "__import__", "getattr", "setattr", "delattr", "globals", "locals", "vars"}
)
FILE_FUNCTIONS = frozenset(
    {"load", "save", "savez", "savez_compressed", "savetxt", "fromfile", "tofile", "memmap", "loadtxt", "genfromtxt"}
)
PYXEL_NAMES = frozenset(
    {
        "Image",
        "Sound",
        "blt",
        "camera",
        "circ",
        "circb",
        "clip",
        "cls",
        "colors",
        "cos",
        "dither",
        "elli",
        "ellib",
        "height",
        "images",
        "line",
        "musics",
        "pal",
        "play",
        "playm",
        "pset",
        "rect",
        "rectb",
        "sin",
        "sounds",
        "stop",
        "tri",
        "trib",
        "width",
    }
)
SLOTS = "__slots__"
FROZEN_SETATTR = ("object", "__setattr__")
HEADLESS_FUNCTIONS = frozenset({"reset", "step", "level", "won"})
DRAWING_LIBRARY = "pyxel"
SHARED_PACKAGE = "shared"
PACKAGE_FILE = "__init__.py"
CACHE_DIR = "__pycache__"


def import_root(collection: Path) -> Path:
    return next(folder for folder in collection.resolve().parents if not (folder / PACKAGE_FILE).is_file())


def collection_package(collection: Path) -> str:
    return ".".join(collection.resolve().relative_to(import_root(collection)).parts)


def module_file(collection: Path, name: str) -> Path:
    origin = import_root(collection).joinpath(*name.split(".")).with_suffix(".py")
    if not origin.is_file():
        raise ModuleNotFoundError(f"The collection {collection} has no cartridge module {name} at {origin}")
    return origin


def package_files(directory: Path) -> list[Path]:
    return [
        path
        for path in sorted(directory.rglob("*"))
        if path.is_file() and CACHE_DIR not in path.relative_to(directory).parts
    ]


def shared_files(collection: Path) -> list[Path]:
    shared = collection.resolve() / SHARED_PACKAGE
    return package_files(shared) if shared.is_dir() else []


def cartridge_files(collection: Path, name: str) -> dict[str, Path]:
    root = import_root(collection)
    origin = module_file(collection, name)
    parts = name.split(".")
    parents = [root.joinpath(*parts[:depth], PACKAGE_FILE) for depth in range(1, len(parts) - 1)]
    files = [origin] if len(parts) == 1 else package_files(origin.parent)
    return {path.relative_to(root).as_posix(): path for path in [*parents, *files, *shared_files(collection)]}


def imported(tree: ast.AST) -> Iterator[str]:
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module is not None:
            yield node.module


def inside(module: str, package: str) -> bool:
    return bool(package) and (module == package or module.startswith(f"{package}."))


def allowed(module: str, package: str, shared: str) -> bool:
    top = module.partition(".")[0]
    own = inside(module, package) or inside(module, shared)
    return own or top in ALLOWED_MODULES


def names_in(tree: ast.AST) -> set[str]:
    return {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}


def dunder(name: str) -> bool:
    return name.startswith("__") and name.endswith("__")


def pyxel_name(node: ast.AST) -> bool:
    return isinstance(node, ast.Name) and node.id == DRAWING_LIBRARY


def refused_attribute(node: ast.Attribute) -> bool:
    if pyxel_name(node.value):
        return node.attr not in PYXEL_NAMES
    if isinstance(node.value, ast.Name) and (node.value.id, node.attr) == FROZEN_SETATTR:
        return False
    return node.attr in HIDDEN_NAMES | FILE_FUNCTIONS or dunder(node.attr)


def refused_import(node: ast.Import | ast.ImportFrom, alias: ast.alias) -> bool:
    if isinstance(node, ast.Import):
        return alias.name == DRAWING_LIBRARY and alias.asname is not None
    if node.module == DRAWING_LIBRARY:
        return alias.name not in PYXEL_NAMES
    return alias.name in HIDDEN_NAMES | FILE_FUNCTIONS or dunder(alias.name)


def reached(tree: ast.AST) -> set[str]:
    nodes = list(ast.walk(tree))
    pyxel_bases = {id(node.value) for node in nodes if isinstance(node, ast.Attribute) and pyxel_name(node.value)}
    found: set[str] = set()
    for node in nodes:
        if isinstance(node, ast.Name) and (node.id in HIDDEN_NAMES or (dunder(node.id) and node.id != SLOTS)):
            found.add(node.id)
        elif pyxel_name(node) and id(node) not in pyxel_bases:
            found.add(DRAWING_LIBRARY)
        elif isinstance(node, ast.Attribute) and refused_attribute(node):
            found.add(node.attr)
        elif isinstance(node, ast.Import | ast.ImportFrom):
            found |= {alias.name for alias in node.names if refused_import(node, alias)}
    return found


def check_source(tree: ast.AST, package: str, shared: str, relative: str) -> None:
    foreign = sorted({module for module in imported(tree) if not allowed(module, package, shared)})
    if foreign:
        raise ValueError(
            f"{relative} imports {foreign}; a cartridge imports only {sorted(ALLOWED_MODULES)}"
            f", its own package and the collection's {SHARED_PACKAGE} package"
        )
    hidden = sorted(reached(tree))
    if hidden:
        raise ValueError(f"{relative} reaches {hidden}; a cartridge reaches no files and runs no code from text")


def check_headless(tree: ast.Module, name: str) -> None:
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in HEADLESS_FUNCTIONS and DRAWING_LIBRARY in names_in(node):
            raise ValueError(f"{name}.{node.name} uses pyxel; reset, step, level and won run headless on the RAM alone")


def check_sources(collection: Path, name: str) -> None:
    package = name.rpartition(".")[0]
    shared = f"{collection_package(collection)}.{SHARED_PACKAGE}"
    for relative, path in cartridge_files(collection, name).items():
        if path.suffix == ".py":
            check_source(ast.parse(path.read_text(encoding="utf-8")), package, shared, relative)
    check_headless(ast.parse(module_file(collection, name).read_text(encoding="utf-8")), name)
