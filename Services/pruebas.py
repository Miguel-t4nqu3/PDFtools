###################################################################################

#####INDRA
###################################################################################
# from extraer_txt_ocr import OCRword
#
# resultado = OCRword(r"C:\Users\mcastiblancor\OneDrive - Indra\Documentos\CURSOS\PROYECTO_PDF\PDF-pruebas\pruebas.pdf",
#                     r"C:\Users\mcastiblancor\OneDrive - Indra\Documentos\CURSOS\PROYECTO_PDF\PDF-pruebas\pruebas.docx")
#
# resultado.procesar()

###################################################################################

####### CASA
###################################################################################

from extraer_txt_ocr import OCRword

resultado = OCRword(r"C:\Users\CUERVO_NEGRO2\Documents\NUEVOS_PROYECTOS\PDFtools\Carpeta_pruebas\pruebas.pdf",
                    r"C:\Users\CUERVO_NEGRO2\Documents\NUEVOS_PROYECTOS\PDFtools\Carpeta_pruebas\pruebas.docx")

resultado.procesar()


###################################################################################
###################################################################################

# posiciones = [58, 118, 526, 690, 863, 58, 115, 524, 702, 876]

# tolerancia = 15 

# columnas = []

# for x in posiciones: 

#     encontrada = False

#     for columna in columnas:

#         if abs(x - columna) <= tolerancia:
#             encontrada = True
#             break

#     if not encontrada:
#         columnas.append(x)

# print("Columnas", columnas)


