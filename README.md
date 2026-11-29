# Automação de Processamento de Imagens e Documentos

Conjunto de scripts em **Python** e **ExtendScript (Adobe Photoshop)** voltado para conversão de formatos em lote, costura/corte inteligente de imagens verticais, diagramação automatizada e empacotamento em **PDF** e **CBZ**.

## Estrutura do Repositório

* **`01_conversao_formatos/conversor_lote_imagens.py`**
  * Conversão em lote entre `JPG`, `PNG` e `WEBP` (incluindo suporte a WebP animado sem perda de qualidade).
  * Detecção de assinatura binária para identificar arquivos `.webp` salvos incorretamente com extensão `.jpg`/`.jpeg`.
  * Preservação de DPI e conversão segura de transparência (canal Alpha) para fundo branco ao exportar em JPEG (`quality=100` e `subsampling=0`).

* **`02_edicao_e_diagramacao/costura_e_corte_inteligente.py`**
  * Padroniza a largura das imagens mantendo a proporção, une a sequência em um único canvas vertical e realiza recortes automáticos com base na análise de bordas (`ImageFilter.FIND_EDGES` + `NumPy`) para reduzir o risco de cortar áreas com texto ou detalhes relevantes.
  * Exporta os capítulos fatiados em arquivos `.zip`.

* **`02_edicao_e_diagramacao/photoshop_auto_collage.jsx`**
  * Script para Adobe Photoshop (`ExtendScript`) que automatiza colagens em layout vertical, horizontal ou em grade (`grid`), com ordenação numérica natural, espaçamento, margens e salvamento em `JPG`.

* **`03_empacotamento_pdf_cbz/empacotador_pdf_cbz.py`**
  * Calcula a largura mais frequente (moda estatística) do conjunto de imagens e redimensiona apenas os arquivos fora do padrão com filtro Lanczos antes de gerar o `.pdf`, ou empacota diretamente em `.cbz` com ordenação natural.

## Pré-requisitos

Para os scripts em Python:

```bash
pip install -r requirements.txt
