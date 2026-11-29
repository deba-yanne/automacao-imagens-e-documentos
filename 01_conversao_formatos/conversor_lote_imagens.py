import os
from pathlib import Path
import tkinter as tk
from tkinter import filedialog
from PIL import Image, ImageSequence

EXTENSOES_SUPORTADAS = (".jpg", ".jpeg", ".png", ".webp", ".avif", ".gif", ".bmp", ".tiff")


def is_webp_disfarcado(caminho: Path) -> bool:
    """Detecta se um arquivo possui assinatura binária RIFF/WEBP independente da extensão."""
    try:
        with caminho.open("rb") as f:
            head = f.read(12)
        return head.startswith(b"RIFF") and head[8:12] == b"WEBP"
    except Exception:
        return False


def preparar_rgb_sem_transparencia(img: Image.Image) -> Image.Image:
    """Converte imagens com canal alpha/paleta para RGB sobre fundo branco (ideal para JPEG)."""
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        fundo_branco = Image.new("RGB", img.size, (255, 255, 255))
        fundo_branco.paste(img, mask=img.convert("RGBA").split()[3])
        return fundo_branco
    return img.convert("RGB")


def converter_pasta(pasta_entrada: Path, formato_destino: str = "JPG") -> None:
    formato_destino = formato_destino.upper().strip()
    if formato_destino not in ("JPG", "PNG", "WEBP"):
        raise ValueError("Formato inválido. Escolha entre JPG, PNG ou WEBP.")

    pasta_saida = pasta_entrada / f"convertidas_{formato_destino.lower()}"
    arquivos = sorted(
        [p for p in pasta_entrada.iterdir() if p.is_file() and p.suffix.lower() in EXTENSOES_SUPORTADAS]
    )

    if not arquivos:
        print(f"⚠️ Nenhuma imagem compatível encontrada em: {pasta_entrada}")
        return

    pasta_saida.mkdir(exist_ok=True)
    print(f"[*] Processando {len(arquivos)} imagens -> {pasta_saida}\n")

    for src in arquivos:
        real_src = src

        # Corrige extensão se for WEBP salvo com extensão .jpg/.jpeg
        if src.suffix.lower() in (".jpg", ".jpeg") and is_webp_disfarcado(src):
            real_src = src.with_suffix(".webp")
            if not real_src.exists():
                src.rename(real_src)

        try:
            with Image.open(real_src) as img:
                dpi = img.info.get("dpi", (72, 72))
                nome_base = real_src.stem

                if formato_destino == "JPG":
                    out_file = pasta_saida / f"{nome_base}.jpg"
                    img_rgb = preparar_rgb_sem_transparencia(img)
                    img_rgb.save(out_file, "JPEG", quality=100, subsampling=0, dpi=dpi)

                elif formato_destino == "PNG":
                    out_file = pasta_saida / f"{nome_base}.png"
                    img_out = img.convert("RGBA") if img.mode in ("RGBA", "LA", "P") else img.convert("RGB")
                    img_out.save(out_file, "PNG", dpi=dpi)

                elif formato_destino == "WEBP":
                    out_file = pasta_saida / f"{nome_base}.webp"
                    if getattr(img, "is_animated", False):
                        quadros = [f.convert("RGBA") for f in ImageSequence.Iterator(img)]
                        duracoes = [f.info.get("duration", 100) for f in ImageSequence.Iterator(img)]
                        quadros[0].save(
                            out_file,
                            format="WEBP",
                            save_all=True,
                            append_images=quadros[1:],
                            duration=duracoes,
                            loop=img.info.get("loop", 0),
                            lossless=True,
                            quality=100,
                            method=6,
                        )
                    else:
                        img_out = img.convert("RGBA") if img.mode in ("RGBA", "LA", "P") else img.convert("RGB")
                        img_out.save(out_file, format="WEBP", lossless=True, quality=100, method=6)

                print(f"[OK] {real_src.name} -> {out_file.name}")
        except Exception as e:
            print(f"[ERRO] Falha ao converter {real_src.name}: {e}")

    print(f"\n✅ Conversão concluída! Arquivos salvos em: {pasta_saida}")


def main():
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)

    pasta_selecionada = filedialog.askdirectory(title="Selecione a pasta com as imagens")
    if not pasta_selecionada:
        print("Operação cancelada.")
        return

    escolha = input("Formato de saída desejado [JPG / PNG / WEBP] (padrão: JPG): ").strip() or "JPG"
    converter_pasta(Path(pasta_selecionada), escolha)


if __name__ == "__main__":
    main()
