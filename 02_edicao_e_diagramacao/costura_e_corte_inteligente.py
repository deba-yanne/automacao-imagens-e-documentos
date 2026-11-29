import os
import io
import re
import zipfile
import numpy as np
from PIL import Image, ImageFilter

def encontrar_corte_seguro(img, y_alvo, largura, tolerancia):
    """
    Procura o melhor lugar para cortar a imagem (onde há menos detalhes/bordas, 
    evitando cortar balões de fala) dentro de uma zona de tolerância.
    """
    y_inicio = max(0, y_alvo - tolerancia)
    y_fim = min(img.height, y_alvo)
    
    if y_inicio == y_fim:
        return y_alvo
        
    area_busca = img.crop((0, y_inicio, largura, y_fim))
    bordas = area_busca.convert('L').filter(ImageFilter.FIND_EDGES)
    matriz_bordas = np.array(bordas)
    
    # Soma os pixels horizontais para achar a linha com menos variações (mais "branca/lisa")
    soma_linhas = np.sum(matriz_bordas, axis=1)
    min_borda = np.min(soma_linhas)
    linhas_candidatas = np.where(soma_linhas == min_borda)[0]
    
    # Pega a última linha mais limpa encontrada na área de busca
    linha_corte_relativa = linhas_candidatas[-1]
    return y_inicio + linha_corte_relativa

def processar_capitulo(caminho_pasta, nome_capitulo, pasta_destino, largura_fixa, altura_alvo):
    formatos_suportados = ('.jpg', '.jpeg', '.png', '.webp')
    arquivos_brutos = [f for f in os.listdir(caminho_pasta) if f.lower().endswith(formatos_suportados)]
    
    if not arquivos_brutos:
        print(f"⚠️ Nenhuma imagem encontrada em '{nome_capitulo}'. Pulando...")
        return False

    # ORDENAÇÃO NATURAL: Ordena considerando os números reais nos nomes dos arquivos
    arquivos_ordenados = sorted(
        arquivos_brutos, 
        key=lambda x: [int(c) if c.isdigit() else c.lower() for c in re.split(r'(\d+)', x)]
    )

    print(f"\n📂 Iniciando: {nome_capitulo} ({len(arquivos_ordenados)} imagens)")
    print("   -> Padronizando e redimensionando imagens...")
    
    imagens_prontas = []
    for arquivo in arquivos_ordenados:
        caminho_arq = os.path.join(caminho_pasta, arquivo)
        try:
            img = Image.open(caminho_arq)
            
            # Remove fundo transparente se houver
            if img.mode in ('RGBA', 'P', 'LA'):
                fundo_branco = Image.new('RGB', img.size, (255, 255, 255))
                fundo_branco.paste(img, mask=img.split()[-1] if img.mode != 'P' else None)
                img = fundo_branco
            elif img.mode != 'RGB':
                img = img.convert('RGB')
                
            # Redimensiona mantendo a proporção
            if img.width != largura_fixa:
                nova_altura = int((largura_fixa / img.width) * img.height)
                img = img.resize((largura_fixa, nova_altura), Image.Resampling.LANCZOS)
                
            imagens_prontas.append(img)
        except Exception as e:
            print(f"   ⚠️ Imagem ignorada ({arquivo}): {e}")

    if not imagens_prontas:
        return False

    print("   -> Costurando o pergaminho gigante...")
    altura_total = sum(img.height for img in imagens_prontas)
    imagem_gigante = Image.new('RGB', (largura_fixa, altura_total))

    y_offset = 0
    for img in imagens_prontas:
        imagem_gigante.paste(img, (0, y_offset))
        y_offset += img.height

    print("   -> Realizando cortes inteligentes e gerando o ZIP...")
    tolerancia_busca = min(4000, int(altura_alvo * 0.25)) # Busca nos últimos 25% da fatia ou 4000px
    caminho_zip = os.path.join(pasta_destino, f"{nome_capitulo}.zip")

    with zipfile.ZipFile(caminho_zip, 'w', zipfile.ZIP_STORED) as zipf:
        y_atual = 0
        contador_parte = 1
        
        while y_atual < altura_total:
            y_proposto = y_atual + altura_alvo
            
            if y_proposto >= altura_total:
                corte_y = altura_total 
            else:
                corte_y = encontrar_corte_seguro(imagem_gigante, y_proposto, largura_fixa, tolerancia_busca)
                
            fatia_final = imagem_gigante.crop((0, y_atual, largura_fixa, corte_y))
            
            buffer_imagem = io.BytesIO()
            fatia_final.save(buffer_imagem, format='PNG')
            buffer_imagem.seek(0)
            
            nome_arquivo_zip = f"{contador_parte:03d}.png"
            zipf.writestr(nome_arquivo_zip, buffer_imagem.read())
            
            print(f"      - Fatia {nome_arquivo_zip} finalizada (Altura: {corte_y - y_atual}px)")
            
            y_atual = corte_y
            contador_parte += 1

    print(f"✅ Sucesso: '{nome_capitulo}.zip' criado com sucesso!")
    return True

def main():
    print("="*50)
    print("✂️  COSTUREIRA DE MANHWAS INTELIGENTE  ✂️")
    print("="*50)

    # Solicita o caminho da pasta ao usuário
    entrada_caminho = input("Digite o caminho da pasta onde estão os capítulos: ").strip()
    
    # Remove aspas caso o usuário tenha arrastado a pasta para o terminal
    pasta_base = entrada_caminho.replace('"', '').replace("'", "")

    if not os.path.exists(pasta_base) or not os.path.isdir(pasta_base):
        print("❌ O caminho informado é inválido ou não existe.")
        return

    # Entradas de configuração
    entrada_largura = input("Digite a LARGURA desejada (Aperte ENTER para padrão 800): ").strip()
    entrada_altura = input("Digite a ALTURA MÁXIMA por fatia (Aperte ENTER para padrão 16000): ").strip()

    largura = int(entrada_largura) if entrada_largura.isdigit() else 800
    altura = int(entrada_altura) if entrada_altura.isdigit() else 16000

    print(f"\n⚙️  Configuração final: Largura = {largura}px | Altura Máxima = {altura}px\n")

    # Pega todas as subpastas dentro do caminho especificado
    subpastas = [f for f in os.scandir(pasta_base) if f.is_dir()]
    
    if not subpastas:
        print(f"❌ Nenhuma subpasta de capítulo encontrada em: '{pasta_base}'")
        return

    capitulos_processados = 0

    for pasta in subpastas:
        nome_capitulo = pasta.name
        caminho_capitulo = pasta.path
        
        sucesso = processar_capitulo(caminho_capitulo, nome_capitulo, pasta_base, largura, altura)
        if sucesso:
            capitulos_processados += 1

    print("="*50)
    print(f"🎉 FINALIZADO! {capitulos_processados} capítulos foram processados e zipados na pasta:")
    print(f"📂 {pasta_base}")
    print("="*50)

if __name__ == "__main__":
    main()
