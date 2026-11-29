import os
from pathlib import Path
import re
import statistics
import tkinter as tk
from tkinter import filedialog
import zipfile
from PIL import Image

EXTENSOES_VALIDAS = (".png", ".jpg", ".jpeg", ".webp", ".bmp")


def ordenacao_natural(texto: str):
    return [int(c) if c.isdigit() else c.lower() for c in re.split(r"(\d+)", texto)]


def sugerir_nome_capitulo(pasta: Path, extensao: str) -> str:
    numeros = re.findall(r"\d+", pasta.name)
    if numeros:
        return f"Capítulo {numeros[-1]}.{extensao}"
    return f"{pasta.name}.{extensao}"


def gerar_pdf_padronizado(arquivos: list[Path], destino_pdf: Path) -> None:
    larguras = []
    for arq in arquivos:
        with Image.open(arq) as img:
            larguras.append(img.width)

    largura_alvo = statistics.mode(larguras)
    print(f"\n[*] Largura alvo (moda da maioria): {largura_alvo}px")

    imagens_processadas = []
    for arq in arquivos:
        img = Image.open(arq)
        if img.mode != "RGB":
            img = img.convert("RGB")

        if img.width != largura_alvo:
            nova_altura = int((img.height * largura_alvo) / img.width)
            redimensionada = img.resize((largura_alvo, nova_altura), Image.Resampling.LANCZOS)
            img.close()
            img = redimensionada
            print(f" -> Redimensionada: {arq.name} ({largura_alvo}px)")
        else:
            print(f" -> Mantida original: {arq.name}")

        imagens_processadas.append(img)

    if imagens_processadas:
        imagens_processadas[0].save(
            destino_pdf,
            "PDF",
            save_all=True,
            append_images=imagens_processadas[1:],
            quality=100,
            subsampling=0,
        )
        for img in imagens_processadas:
            img.close()
        print(f"\n✅ PDF gerado com sucesso: {destino_pdf}")


def gerar_cbz(arquivos: list[Path], destino_cbz: Path) -> None:
    print(f"\n[*] Empacotando {len(arquivos)} páginas em CBZ...")
    with zipfile.ZipFile(destino_cbz, "w", zipfile.ZIP_DEFLATED) as cbz:
        for arq in arquivos:
            cbz.write(arq, arq.name)
            print(f" -> Adicionado: {arq.name}")
    print(f"\n✅ CBZ gerado com sucesso: {destino_cbz}")


def main():
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)

    pasta_str = filedialog.askdirectory(title="Selecione a pasta do capítulo com as imagens")
    if not pasta_str:
        print("Operação cancelada.")
        return

    pasta = Path(pasta_str)
    arquivos = sorted(
        [p for p in pasta.iterdir() if p.is_file() and p.suffix.lower() in EXTENSOES_VALIDAS],
        key=lambda p: ordenacao_natural(p.name),
    )

    if not arquivos:
        print("⚠️ Nenhuma imagem válida encontrada na pasta.")
        return

    formato = input("Escolha o formato de saída [1 = PDF padronizado | 2 = CBZ]: ").strip()
    ext = "cbz" if formato == "2" else "pdf"
    nome_sugerido = sugerir_nome_capitulo(pasta, ext)

    caminho_saida = filedialog.asksaveasfilename(
        title=f"Salvar {ext.upper()} como...",
        defaultextension=f".{ext}",
        filetypes=[(f"Arquivo {ext.upper()}", f"*.{ext}")],
        initialdir=str(pasta.parent),
        initialfile=nome_sugerido,
    )

    if not caminho_saida:
        print("Operação cancelada.")
        return

    if ext == "cbz":
        gerar_cbz(arquivos, Path(caminho_saida))
    else:
        gerar_pdf_padronizado(arquivos, Path(caminho_saida))


if __name__ == "__main__":
    main()
