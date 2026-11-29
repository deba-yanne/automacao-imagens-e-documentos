#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ocr_batch.py — Extração de texto (OCR) em lote de imagens com seletor de pasta opcional.

Uso (modo gráfico, escolhendo pasta/arquivo na janelinha):
    python ocr_batch.py --gui

Uso (linha de comando):
    python ocr_batch.py --input "pasta_imagens" --out "saida.txt" --lang "por+eng+kor"

Requisitos:
    pip install pillow pytesseract
    Instalar o Tesseract-OCR no sistema (opcionalmente definir TESSERACT_CMD).
"""

import argparse
import os
import pathlib
import re
import sys
from typing import List, Optional

try:
    from PIL import Image, ImageFilter, ImageOps
except ImportError:
    print("Pillow não encontrado. Instale com: pip install pillow", file=sys.stderr)
    sys.exit(1)

try:
    import pytesseract

    tesseract_env = os.getenv("TESSERACT_CMD")
    if tesseract_env:
        pytesseract.pytesseract.tesseract_cmd = tesseract_env
    elif os.name == "nt":
        padrao_win = pathlib.Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
        if padrao_win.exists():
            pytesseract.pytesseract.tesseract_cmd = str(padrao_win)
    HAS_TESS = True
except Exception:
    HAS_TESS = False

VALID_EXTS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}


def debug(msg: str):
    """Imprime mensagens de debug em stderr (pode comentar se não quiser)."""
    print(f"[DEBUG] {msg}", file=sys.stderr)


def list_images(
    input_dir: pathlib.Path,
    recursive: bool = True,
    pattern: Optional[str] = None,
) -> List[pathlib.Path]:
    """Lista arquivos de imagem em uma pasta (opcionalmente recursivo e com regex)."""
    if not input_dir.is_dir():
        raise FileNotFoundError(f"Pasta não encontrada: {input_dir}")

    candidates = input_dir.rglob("*") if recursive else input_dir.glob("*")
    imgs: List[pathlib.Path] = []
    regex = re.compile(pattern) if pattern else None

    for p in candidates:
        if not p.is_file():
            continue
        if p.suffix.lower() not in VALID_EXTS:
            continue
        if regex and not regex.search(p.name):
            continue
        imgs.append(p)

    return sorted(imgs)


def preprocess_image(im: Image.Image) -> Image.Image:
    """
    Pré-processamento básico:
      - converte para tons de cinza
      - aumenta contraste com autocontrast
      - aplica leve sharpening
    """
    im = im.convert("L")
    im = ImageOps.autocontrast(im)
    im = im.filter(ImageFilter.SHARPEN)
    return im


def ocr_image(path: pathlib.Path, lang: str, psm: str = "3", oem: str = "3") -> str:
    """Executa OCR em uma única imagem."""
    debug(f"OCR em: {path}")
    try:
        im = Image.open(path)
    except Exception as e:
        debug(f"Falha ao abrir {path}: {e}")
        return f"[ERRO] Não foi possível abrir a imagem: {path}\n"

    im = preprocess_image(im)
    config = f"--psm {psm} --oem {oem}"
    try:
        text = pytesseract.image_to_string(im, lang=lang, config=config)
    except Exception as e:
        debug(f"Erro no Tesseract em {path}: {e}")
        return f"[ERRO] Falha no OCR da imagem: {path}\n"
    return text


def run_batch(
    input_dir: pathlib.Path,
    out_file: pathlib.Path,
    lang: str,
    recursive: bool = True,
    pattern: Optional[str] = None,
    encoding: str = "utf-8",
    append: bool = False,
) -> None:
    """Roda o OCR em todas as imagens da pasta e grava tudo em um único arquivo de texto."""
    if not HAS_TESS:
        print("pytesseract/Tesseract não configurado. Verifique a instalação.", file=sys.stderr)
        sys.exit(1)

    images = list_images(input_dir, recursive=recursive, pattern=pattern)
    if not images:
        print("Nenhuma imagem encontrada na pasta informada.", file=sys.stderr)
        return

    mode = "a" if append else "w"
    out_file.parent.mkdir(parents=True, exist_ok=True)

    with out_file.open(mode, encoding=encoding, errors="ignore") as f_out:
        for idx, img_path in enumerate(images, start=1):
            print(f"[{idx}/{len(images)}] {img_path}")
            text = ocr_image(img_path, lang=lang)
            f_out.write("\n" + "=" * 80 + "\n")
            f_out.write(f"ARQUIVO: {img_path}\n")
            f_out.write("=" * 80 + "\n\n")
            f_out.write(text)
            f_out.write("\n")

    print(f"\n✅ OCR concluído. Saída salva em: {out_file}")


def gui_mode(default_lang: str = "por+eng") -> None:
    """Modo gráfico simples usando Tkinter para escolher pasta e arquivo de saída."""
    try:
        import tkinter as tk
        from tkinter import filedialog, messagebox, simpledialog
    except ImportError:
        print("Tkinter não disponível. Use o modo linha de comando.", file=sys.stderr)
        sys.exit(1)

    root = tk.Tk()
    root.withdraw()

    messagebox.showinfo("OCR em lote", "Selecione a pasta com as imagens.")
    input_dir_str = filedialog.askdirectory(title="Pasta com imagens")
    if not input_dir_str:
        messagebox.showwarning("Cancelado", "Nenhuma pasta selecionada.")
        return

    messagebox.showinfo("Arquivo de saída", "Selecione o arquivo de saída (.txt).")
    out_file_str = filedialog.asksaveasfilename(
        title="Arquivo de saída",
        defaultextension=".txt",
        filetypes=[("Arquivo de texto", "*.txt"), ("Todos", "*.*")],
    )
    if not out_file_str:
        messagebox.showwarning("Cancelado", "Nenhum arquivo de saída selecionado.")
        return

    lang = simpledialog.askstring(
        "Idioma(s) do OCR",
        "Informe os idiomas (ex.: por+eng+kor):",
        initialvalue=default_lang,
    )
    if not lang:
        lang = default_lang

    try:
        run_batch(
            input_dir=pathlib.Path(input_dir_str),
            out_file=pathlib.Path(out_file_str),
            lang=lang,
            recursive=True,
            pattern=None,
            encoding="utf-8",
            append=False,
        )
        messagebox.showinfo("Concluído", f"OCR concluído.\nSaída: {out_file_str}")
    except Exception as e:
        messagebox.showerror("Erro", f"Ocorreu um erro durante o OCR:\n{e}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="OCR em lote de imagens usando Tesseract.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--gui",
        action="store_true",
        help="Abre modo gráfico para escolher pasta e arquivo de saída.",
    )
    parser.add_argument("--input", "-i", type=str, help="Pasta com as imagens.")
    parser.add_argument("--out", "-o", type=str, help="Arquivo de saída (.txt).")
    parser.add_argument(
        "--lang",
        "-l",
        type=str,
        default="por+eng",
        help="Idiomas do Tesseract (ex.: 'por+eng+kor').",
    )
    parser.add_argument(
        "--no-recursive",
        action="store_true",
        help="Não varrer subpastas.",
    )
    parser.add_argument(
        "--pattern",
        "-p",
        type=str,
        help="Regex para filtrar nomes de arquivo (opcional).",
    )
    parser.add_argument(
        "--encoding",
        type=str,
        default="utf-8",
        help="Encoding do arquivo de saída.",
    )
    parser.add_argument(
        "--append",
        "-a",
        action="store_true",
        help="Anexar ao arquivo de saída em vez de sobrescrevê-lo.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.gui:
        gui_mode(default_lang=args.lang)
        return

    if not args.input or not args.out:
        print("Use --gui ou informe --input e --out.", file=sys.stderr)
        sys.exit(1)

    input_dir = pathlib.Path(args.input)
    out_file = pathlib.Path(args.out)

    run_batch(
        input_dir=input_dir,
        out_file=out_file,
        lang=args.lang,
        recursive=not args.no_recursive,
        pattern=args.pattern,
        encoding=args.encoding,
        append=args.append,
    )


if __name__ == "__main__":
    main()
