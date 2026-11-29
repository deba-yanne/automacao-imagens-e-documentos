/**
 * AutoCollage.jsx — Photoshop ExtendScript
 *
 * Automatiza colagem de imagens em sequência (vertical, horizontal ou em grade),
 * normaliza tamanhos, respeita resolução (DPI) e salva em PNG.
 *
 * Compatível com Photoshop CC+. Salve este arquivo como "AutoCollage.jsx"
 * e execute via Arquivo > Scripts > Procurar.
 */

#target photoshop
app.bringToFront();

/***************************
 * ==== CONFIGURAÇÕES ==== *
 ***************************/
var CFG = {
  // Layout: "vertical" (empilhar), "horizontal" (lado a lado) ou "grid"
  layout: "vertical",

  // Para vertical: todas as imagens serão redimensionadas para esta LARGURA (px).
  // Para horizontal: todas serão redimensionadas para esta ALTURA (px).
  // Para grid: todas serão redimensionadas para esta LARGURA (px) por coluna.
  targetWidthPx: 800,   // usado em vertical e grid
  targetHeightPx: 600,   // usado em horizontal (pode ignorar se layout vertical/grid)

  // Grid: número de colunas (apenas quando layout = "grid").
  gridCols: 3,

  // Espaçamento entre imagens (px)
  gapPx: 0,

  // Margens externas do documento final (px)
  marginPx: 0,

  // Fundo transparente? Se false, usa cor abaixo
  transparentBG: true,
  bgColorRGB: [255, 255, 255],

  // DPI (resolução) do documento final
  outputDPI: 72,

  // Ordenação: true = ordem numérica natural (01, 2, 10...), false = ordem alfabética pura
  naturalSort: true,

  // Extensões aceitas
  exts: ['jpg', 'jpeg', 'png', 'tif', 'tiff', 'psd', 'bmp', 'webp'],

  // Nome do arquivo de saída (sem extensão). Se vazio, usa nome da pasta + "_collage"
  outputName: "",

  // Achatar imagem final antes de salvar (flatten)
  flattenBeforeSave: true
};

/********************************
 * ==== FUNÇÕES AUXILIARES ==== *
 ********************************/
function alertAndStop(msg){
  alert(msg);
  throw new Error(msg);
}

function isImageFile(f){
  if(!(f && f.name)) return false;
  var n = f.name.toLowerCase();
  for(var i=0;i<CFG.exts.length;i++){
    var ext = "." + String(CFG.exts[i]).toLowerCase();
    if(n.length >= ext.length && n.substr(n.length - ext.length) === ext){
      return true;
    }
  }
  return false;
}


function pad2(n){ return (n<10? '0':'') + n; }

function naturalComparator(a,b){
  // Extrai primeiro número; se não houver, usa 0.
  function extractNum(name){
    var m = name.match(/(\d+)/);
    return m ? parseInt(m[1],10) : 0;
  }
  var an = a.name.toLowerCase();
  var bn = b.name.toLowerCase();
  if(CFG.naturalSort){
    var ax = extractNum(an), bx = extractNum(bn);
    if(ax !== bx) return ax - bx;
  }
  if(an < bn) return -1;
  if(an > bn) return 1;
  return 0;
}

function openAndResize(file, mode){
  // mode: 'W' => ajustar LARGURA, 'H' => ajustar ALTURA
  var doc = app.open(file);
  doc.changeMode(ChangeMode.RGB);
  // Trabalhar em pixels
  app.preferences.rulerUnits = Units.PIXELS;

  if(mode === 'W'){
    doc.resizeImage(UnitValue(CFG.targetWidthPx, 'px'), null, null, ResampleMethod.BICUBIC);
  } else if(mode === 'H'){
    doc.resizeImage(null, UnitValue(CFG.targetHeightPx, 'px'), null, ResampleMethod.BICUBIC);
  }
  return doc; // retornar doc redimensionado
}

function makeNewDoc(w,h){
  var res = CFG.outputDPI;
  var name = 'AutoCollage_' + pad2(new Date().getHours()) + pad2(new Date().getMinutes());

  var doc;
  if(CFG.transparentBG){
    doc = app.documents.add(w, h, res, name, NewDocumentMode.RGB, DocumentFill.TRANSPARENT);
  } else {
    // Define a cor de fundo
    var oldBG = app.backgroundColor;
    var c = new SolidColor();
    c.rgb.red = CFG.bgColorRGB[0];
    c.rgb.green = CFG.bgColorRGB[1];
    c.rgb.blue = CFG.bgColorRGB[2];
    app.backgroundColor = c;
    doc = app.documents.add(w, h, res, name, NewDocumentMode.RGB, DocumentFill.BACKGROUNDCOLOR);
    app.backgroundColor = oldBG;
  }
  return doc;
}

function placeLayerAt(docFrom, docTo, x, y){
  // Assume camada ativa em docFrom é a imagem inteira (fundo). Duplica no docTo e move.
  app.activeDocument = docFrom;
  docFrom.activeLayer.isBackgroundLayer && docFrom.activeLayer.name; // só força acesso
  var lay = docFrom.activeLayer;
  lay.duplicate(docTo, ElementPlacement.PLACEATEND);
  docFrom.close(SaveOptions.DONOTSAVECHANGES);

  app.activeDocument = docTo;
  var placed = docTo.activeLayer;
  // Mover para (x,y)
  var b = placed.bounds; // [left, top, right, bottom]
  var curX = b[0].as('px');
  var curY = b[1].as('px');
  placed.translate(x - curX, y - curY);
  return placed;
}

function pngSave(doc, outFile){
  var opts = new PNGSaveOptions();
  opts.interlaced = false;
  doc.saveAs(outFile, opts, true, Extension.LOWERCASE);
}

/***************************
 * ==== FLUXO PRINCIPAL ==== *
 ***************************/
(function(){
  var inFolder = Folder.selectDialog('Selecione a pasta com as imagens (01, 02, 03...)');
  if(!inFolder) alertAndStop('Operação cancelada.');

  var files = inFolder.getFiles(function(f){ return f instanceof File && isImageFile(f); });
  if(!files || files.length === 0) alertAndStop('Nenhuma imagem válida encontrada.');

  files.sort(naturalComparator);

  // Determina modo de resize
  var mode = 'W';
  if(CFG.layout === 'horizontal') mode = 'H';
  else mode = 'W'; // vertical e grid usam largura-alvo

  // Pré-abre cada imagem para obter dimensões após resize
  var resizedInfos = []; // {file, w, h}
  for(var i=0;i<files.length;i++){
    var f = files[i];
    var d = openAndResize(f, mode);
    var w = d.width.as('px');
    var h = d.height.as('px');
    resizedInfos.push({file:f, w:w, h:h});
    d.close(SaveOptions.DONOTSAVECHANGES); // fechamos; abriremos novamente para duplicar camada
  }

  // Calcula tamanho do documento final
  var gap = CFG.gapPx, mar = CFG.marginPx;
  var totW, totH;

  if(CFG.layout === 'vertical'){
    totW = CFG.targetWidthPx + mar*2;
    var sumH = 0;
    for(var v=0; v<resizedInfos.length; v++) sumH += resizedInfos[v].h;
    totH = sumH + gap*(resizedInfos.length-1) + mar*2;
  } else if(CFG.layout === 'horizontal'){
    var maxW = 0, sumW = 0, maxH = 0;
    for(var h=0; h<resizedInfos.length; h++){
      sumW += resizedInfos[h].w;
      if(resizedInfos[h].h > maxH) maxH = resizedInfos[h].h;
    }
    totW = sumW + gap*(resizedInfos.length-1) + mar*2;
    totH = maxH + mar*2;
  } else { // grid
    var cols = Math.max(1, CFG.gridCols|0);
    var rows = Math.ceil(resizedInfos.length / cols);
    // largura por coluna = targetWidthPx
    var cellW = CFG.targetWidthPx;
    // altura de cada linha = altura máxima dentre as imagens daquela linha
    var rowHeights = [];
    for(var r=0; r<rows; r++){
      var maxRowH = 0;
      for(var c=0; c<cols; c++){
        var idx = r*cols + c;
        if(idx >= resizedInfos.length) break;
        var inf = resizedInfos[idx];
        if(inf.h > maxRowH) maxRowH = inf.h;
      }
      rowHeights.push(maxRowH);
    }
    var gridW = cols*cellW + gap*(cols-1);
    var gridH = 0; for(var rr=0; rr<rowHeights.length; rr++) gridH += rowHeights[rr];
    gridH += gap*(rows-1);
    totW = gridW + mar*2;
    totH = gridH + mar*2;
  }

  // Cria documento final
  var outDoc = makeNewDoc(totW, totH);
  app.activeDocument = outDoc;
  outDoc.resizeImage(null, null, CFG.outputDPI, ResampleMethod.NONE); // só define DPI

  // Posiciona imagens
  var cursorX = mar, cursorY = mar;

  if(CFG.layout === 'vertical'){
    for(var i1=0;i1<files.length;i1++){
      var d1 = openAndResize(files[i1], 'W');
      var lay = placeLayerAt(d1, outDoc, cursorX, cursorY);
      cursorY += lay.bounds[3].as('px') - lay.bounds[1].as('px') + gap;
    }
  } else if(CFG.layout === 'horizontal'){
    // centro vertical
    var maxH2 = 0; for(var t=0;t<resizedInfos.length;t++){ if(resizedInfos[t].h > maxH2) maxH2 = resizedInfos[t].h; }
    for(var j=0;j<files.length;j++){
      var d2 = openAndResize(files[j], 'H');
      var tempW = d2.width.as('px');
      var tempH = d2.height.as('px');
      var yAligned = mar + (maxH2 - tempH)/2;
      var lay2 = placeLayerAt(d2, outDoc, cursorX, yAligned);
      cursorX += tempW + gap;
    }
  } else { // grid
    var cols2 = Math.max(1, CFG.gridCols|0);
    var rows2 = Math.ceil(files.length / cols2);
    var rowHeights2 = [];
    // recompute row heights (again, since reopened)
    var idx2=0;
    for(var r2=0;r2<rows2;r2++){
      var maxRow=0;
      for(var c2=0;c2<cols2;c2++){
        if(idx2 >= resizedInfos.length) break;
        var h2 = resizedInfos[idx2].h; if(h2>maxRow) maxRow = h2;
        idx2++;
      }
      rowHeights2.push(maxRow);
    }
    var yRow = mar;
    var k=0;
    for(var r3=0;r3<rows2;r3++){
      var xCol = mar;
      for(var c3=0;c3<cols2;c3++){
        if(k >= files.length) break;
        var d3 = openAndResize(files[k], 'W');
        var w3 = d3.width.as('px');
        var h3 = d3.height.as('px');
        // centraliza verticalmente dentro da célula da linha
        var yAlign = yRow + (rowHeights2[r3] - h3)/2;
        placeLayerAt(d3, outDoc, xCol, yAlign);
        xCol += CFG.targetWidthPx + gap;
        k++;
      }
      yRow += rowHeights2[r3] + gap;
    }
  }

  // Ajustes finais
  if(CFG.flattenBeforeSave){
    outDoc.flatten();
  }

  // Monta nome e salva PNG
  var outFolder = Folder.selectDialog('Selecione a pasta de saída (PNG)');
  if(!outFolder) alertAndStop('Sem pasta de saída. Operação cancelada.');

  var baseName = CFG.outputName && CFG.outputName.trim().length>0 ? CFG.outputName.trim() : (inFolder.name + '_collage');
  var outFile = new File(outFolder.fsName + '/' + baseName + '.png');
  pngSave(outDoc, outFile);

  // Finaliza
  outDoc.close(SaveOptions.DONOTSAVECHANGES);
  alert('Concluído!\nArquivo salvo em:\n' + outFile.fsName);
})();
