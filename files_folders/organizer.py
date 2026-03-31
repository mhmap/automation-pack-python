"""
═══════════════════════════════════════════════════════════
  ORGANIZADOR DE FICHEIROS AUTOMÁTICO
  Organiza pastas bagunçadas por tipo, data ou tamanho
═══════════════════════════════════════════════════════════

  INSTALAÇÃO:
    Não requer bibliotecas externas (só stdlib Python)

  UTILIZAÇÃO:
    python organizer.py
"""

import os
import shutil
import hashlib
from pathlib import Path
from datetime import datetime


# ─── CONFIGURAÇÃO ────────────────────────────────────────
CONFIG = {
    "source_folder":   r"C:\Users\TuNome\Downloads",  # pasta a organizar
    "dest_folder":     r"C:\Users\TuNome\Organizado",  # pasta destino
    "mode":            "type",       # "type", "date", ou "size"
    "duplicate_action":"skip",       # "skip", "rename" ou "delete"
    "dry_run":         True,         # True = simula sem mover nada
    "log_file":        "organizer.log",
}

CATEGORIES = {
    "Imagens":    [".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".bmp", ".tiff", ".heic"],
    "Vídeos":     [".mp4", ".mov", ".avi", ".mkv", ".wmv", ".flv", ".m4v", ".webm"],
    "Áudio":      [".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a", ".wma"],
    "Documentos": [".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt", ".pages"],
    "Folhas":     [".xls", ".xlsx", ".csv", ".ods", ".numbers"],
    "Código":     [".py", ".js", ".ts", ".html", ".css", ".json", ".xml", ".sql", ".sh", ".bat"],
    "Arquivos":   [".zip", ".rar", ".7z", ".tar", ".gz", ".bz2"],
    "Design":     [".psd", ".ai", ".sketch", ".fig", ".xd", ".indd"],
    "Apresentações": [".ppt", ".pptx", ".key", ".odp"],
    "Executáveis": [".exe", ".msi", ".dmg", ".pkg", ".deb", ".appimage"],
}
# ─────────────────────────────────────────────────────────


log_entries = []


def log(msg: str, level: str = "INFO"):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"[{timestamp}] [{level}] {msg}"
    print(f"  {'✓' if level == 'INFO' else '⚠'} {msg}")
    log_entries.append(entry)


def file_hash(path: Path) -> str:
    """Calcula o hash MD5 de um ficheiro para detetar duplicados."""
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def get_category(ext: str) -> str:
    ext = ext.lower()
    for category, extensions in CATEGORIES.items():
        if ext in extensions:
            return category
    return "Outros"


def get_dest_by_type(file: Path) -> Path:
    category = get_category(file.suffix)
    return Path(CONFIG["dest_folder"]) / category


def get_dest_by_date(file: Path) -> Path:
    mtime = datetime.fromtimestamp(file.stat().st_mtime)
    folder = f"{mtime.year}/{mtime.strftime('%m - %B')}"
    return Path(CONFIG["dest_folder"]) / folder


def get_dest_by_size(file: Path) -> Path:
    size_mb = file.stat().st_size / (1024 * 1024)
    if size_mb < 1:
        label = "Pequenos (< 1MB)"
    elif size_mb < 50:
        label = "Médios (1-50MB)"
    elif size_mb < 500:
        label = "Grandes (50-500MB)"
    else:
        label = "Muito Grandes (> 500MB)"
    return Path(CONFIG["dest_folder"]) / label


def resolve_conflict(dest: Path) -> Path:
    """Resolve conflitos de nomes de ficheiros."""
    if not dest.exists():
        return dest
    action = CONFIG["duplicate_action"]
    if action == "skip":
        return None
    if action == "delete":
        return dest
    # rename: adiciona sufixo numérico
    stem, suffix = dest.stem, dest.suffix
    i = 1
    while dest.exists():
        dest = dest.parent / f"{stem}_{i}{suffix}"
        i += 1
    return dest


def move_file(src: Path, dest_folder: Path):
    """Move um ficheiro para a pasta destino."""
    if not CONFIG["dry_run"]:
        dest_folder.mkdir(parents=True, exist_ok=True)

    dest = dest_folder / src.name
    final_dest = resolve_conflict(dest)

    if final_dest is None:
        log(f"IGNORADO (duplicado): {src.name}", "WARN")
        return

    if CONFIG["dry_run"]:
        log(f"[SIMULAÇÃO] {src.name} → {dest_folder.name}/")
    else:
        shutil.move(str(src), str(final_dest))
        log(f"Movido: {src.name} → {final_dest.relative_to(CONFIG['dest_folder'])}")


def save_log():
    with open(CONFIG["log_file"], "a", encoding="utf-8") as f:
        f.write("\n".join(log_entries) + "\n")


def main():
    print("\n═══════════════════════════════════════")
    print("  ORGANIZADOR DE FICHEIROS")
    if CONFIG["dry_run"]:
        print("  MODO SIMULAÇÃO — nenhum ficheiro será movido")
    print("═══════════════════════════════════════\n")

    source = Path(CONFIG["source_folder"])
    if not source.exists():
        print(f"  ✗ Pasta não encontrada: {source}")
        return

    files = [f for f in source.iterdir() if f.is_file()]
    print(f"  {len(files)} ficheiros encontrados em {source}\n")

    mode = CONFIG["mode"]
    moved = 0

    for file in files:
        if file.name.startswith("."):
            continue  # ignora ficheiros ocultos
        if mode == "type":
            dest = get_dest_by_type(file)
        elif mode == "date":
            dest = get_dest_by_date(file)
        elif mode == "size":
            dest = get_dest_by_size(file)
        else:
            dest = get_dest_by_type(file)

        move_file(file, dest)
        moved += 1

    print(f"\n  {moved} ficheiros processados.")
    if CONFIG["dry_run"]:
        print("  Para executar de verdade, muda dry_run para False.\n")

    save_log()
    print(f"  Log guardado em: {CONFIG['log_file']}\n")


if __name__ == "__main__":
    main()
