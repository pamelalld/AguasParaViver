import pymupdf

def comprimirPDF(caminhoOriginal, caminhoDestino):

    documento = pymupdf.open(caminhoOriginal)

    documento.save(
        caminhoDestino,
        garbage=4,
        deflate=True,
        deflate_images=True,
        deflate_fonts=True,
        use_objstms=True
    )

    documento.close()