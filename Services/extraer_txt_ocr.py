import pymupdf
from pathlib import Path
from docx import Document
from paddleocr import PaddleOCR

class OCRword:

    def __init__(self, pdf, salida):
        self.pdf = pdf
        self.salida = salida
        self.imagenes = []
        self.lineas_detectadas = []
        self.bloques = []
        self.separaciones = []
        self.path = Path("temp")
        self.path.mkdir(exist_ok=True)
        self.ocr = PaddleOCR(
        use_angle_cls=True,
        lang="es")
        

    def pdf_a_imagenes(self):

        with pymupdf.open(self.pdf) as pdf:
            for numero_pagina, pagina in enumerate(pdf):
                pix = pagina.get_pixmap(matrix=pymupdf.Matrix(2,2))
                nombre_imagen = self.path / f"pagina_{numero_pagina + 1}.png"
                pix.save(str(nombre_imagen))
                self.imagenes.append(nombre_imagen)

            print(f"Total de páginas convertidas: {len(self.imagenes)}")

            return self.imagenes     

    def ejecutar_ocr(self):

        for numero_pagina, imagen in enumerate(self.imagenes, start=1):

            print(f"\nProcesando página: {numero_pagina}")
            print(f"Imagen: {imagen}")

            resultado = self.ocr.ocr(
                str(imagen),
                cls=True
            )

            total_pagina = 0

            for linea in resultado[0]:

                caja = linea[0]
                texto = linea[1][0]

                x = caja[0][0]
                y = caja[0][1]

                ancho = caja[1][0] - caja[0][0]
                alto = caja[2][1] - caja[0][1]

                self.lineas_detectadas.append({
                    "pagina": numero_pagina,
                    "texto": texto,
                    "x": x,
                    "y": y,
                    "ancho": ancho,
                    "alto": alto
                })

                total_pagina += 1

            print(f"Líneas detectadas en página {numero_pagina}: {total_pagina}")

            for linea in self.lineas_detectadas[-total_pagina:]:
                print(linea)

        print(f"\nTotal general: {len(self.lineas_detectadas)}")
        

    def analizar_bloques(self):

        self.bloques = []

        lineas_ordenadas = sorted(
            self.lineas_detectadas,
            key=lambda x:(x["pagina"], x["y"]) 
        )

        filas = []

        fila_actual = []

        y_referencia = None
        pagina_referencia = None

        for linea in lineas_ordenadas:

            y = linea["y"]
            pagina = linea["pagina"]

            if y_referencia is None:

                fila_actual.append(linea)
                y_referencia = y
                pagina_referencia = pagina

            elif pagina != pagina_referencia:

                filas.append(fila_actual)

                fila_actual = [linea]
                y_referencia = y
                pagina_referencia = pagina

            else:

                distancia = abs(y - y_referencia)

                if distancia < 15:

                    fila_actual.append(linea)

                else:

                    filas.append(fila_actual)

                    fila_actual = [linea]
                    y_referencia = y

        if fila_actual:
            filas.append(fila_actual)


        for fila in filas:

                fila.sort(key=lambda x: x["x"])

                texto_fila = " | ".join(item["texto"] for item in fila)

                alto_max = max(item["alto"] for item in fila)

                # FILTRO DE BASURA OCR
                if len(texto_fila.split()) > 8:

                    palabras_malas = sum(1
                        for palabra in texto_fila.split()
                        if len(palabra) >10)

                    if palabras_malas > 5:
                        continue

                    # CLASIFICACION DEL BLOQUE

                if (len(fila) == 1
                    and texto_fila
                    and len(texto_fila)< 50
                    and(texto_fila.isupper()
                        or texto_fila.startswith("1.")
                        or texto_fila.startswith("2.")
                        or texto_fila.startswith("3.")
                        or texto_fila.startswith("4."))):
                        tipo = "titulo"

                elif len(fila) >= 3:
                        tipo = "tabla"

                elif len(fila) == 2:
                    tipo = "formulario"

                else:
                    tipo = "parrafo"

                bloque = {
                            "pagina": fila[0]["pagina"],
                            "texto": texto_fila,
                            "columnas": len(fila),
                            "celdas": [
                                {
                                    "texto": item["texto"],
                                    "x": item["x"],
                                    "y": item["y"],
                                    "ancho": item["ancho"],
                                    "alto": item["alto"]
                                }
                                for item in fila
                            ],
                            "alto": alto_max,
                            "tipo": tipo
                        }
                    

                self.bloques.append(bloque)

    ##########################################################################
    # COMPARA COORDENADAS X
    ##########################################################################

    def comparar_filas(self, fila_actual, fila_siguiente):

        x_actual = [celda["x"] for celda in fila_actual["celdas"]]
        x_siguiente = [celda["x"] for celda in fila_siguiente["celdas"]]

        coincidencias = 0  # para contar las coincidencias
        x_utilizadas = []  ### para guardar las que ya fueron utilizadas
        diferencias = []
        proporcion = 0  ### siempre existe

        for x1 in x_actual:  # tomamos una posicion de x_actual
            diferencias.clear()  # limpiame la lista
            for x2 in x_siguiente:  # tomamos una posicion de x_siguiente
                if x2 not in x_utilizadas:  # condicional para saber cuales ya estan utilizadas
                    diferencia = abs(x1 - x2)  # sacamos la diferencia absoluta
                    diferencias.append(diferencia)  # guardamos las diferencia
            if diferencias:
                minimo = min(
                    diferencias
                )  ### identacion importante ya que la condicional nos permite no tener error
                for x2 in x_siguiente:
                    if x2 not in x_utilizadas:
                        diferencia = abs(x1 - x2)
                        if diferencia == minimo:
                            if minimo <= 10:
                                x_utilizadas.append(x2)
                                coincidencias += 1
                                print(f"diferencia minima: {minimo} | cordenada: {x2}")

                                cantidad_actual = len(x_actual)

                                if cantidad_actual > 0:
                                    proporcion = coincidencias / cantidad_actual
                                else:
                                    proporcion = 0
                                break

        return coincidencias, proporcion

    ##########################################################################
    #AGRUPA FILAS CON PATRONES SIMILARES
    ##########################################################################

    def detectar_tablas(self, bloques):

        if not bloques:
            return []

        filas_tabla = [bloques[0]]
        tablas_detectadas = []

        for i in range(len(bloques) - 1):

            fila_actual = bloques[i]
            fila_siguiente = bloques[i + 1]

            coincidencias, proporcion = self.comparar_filas(
                fila_actual, fila_siguiente
            )

            cantidad_actual = len(fila_actual["celdas"])
            cantidad_siguiente = len(fila_siguiente["celdas"])
            misma_cantidad = cantidad_actual == cantidad_siguiente

            if (fila_actual["pagina"] == fila_siguiente["pagina"]) and misma_cantidad and proporcion == 1:
                # si cumple la condicion
                filas_tabla.append(fila_siguiente)  ## ingresamos la fila actual a la lista
                # si no la cumple se rompe

            else:
                if len(filas_tabla) >= 3:
                    tablas_detectadas.append(filas_tabla.copy())
                filas_tabla.clear()  # limpiame la lista
                filas_tabla.append(fila_siguiente)  # identacion hacia la izquierda para hacer clear y continuar de nuevo

        if len(filas_tabla) >= 3:
            print("posible tabla detectada")
            tablas_detectadas.append(filas_tabla.copy())  # guardame una copia

        return tablas_detectadas

    ##########################################################################
    #CALCULA EL ESPACIO VERTICAL ENTRE FILAS
    ##########################################################################

    def analizar_separacion(self, fila_actual, fila_siguiente):

        distancia = fila_siguiente["celdas"][0]["y"] - fila_actual["celdas"][0]["y"]
        espacio_libre = distancia - fila_actual["alto"]

        if espacio_libre <= 20:
            nivel = "pequeño"
        elif espacio_libre <= 100:
            nivel = "mediano"
        else:
            nivel = "grande"

        return espacio_libre, nivel

    ##########################################################################
    # MIDE LA REGULARIDAD VERTICAL DE GRUPOS DE 4 FILAS
    ##########################################################################

    def analizar_regularidad_vertical(self, bloques):

        variaciones = []
        for j in range(len(bloques) - 3):
            fila_1 = bloques[j]
            fila_2 = bloques[j + 1]
            fila_3 = bloques[j + 2]
            fila_4 = bloques[j + 3]

            if fila_1["pagina"] == fila_2["pagina"] and fila_1[
            "pagina"] == fila_3["pagina"] and fila_1["pagina"] == fila_4["pagina"]:

                distancias = []
                distancia_1 = fila_2["celdas"][0]["y"] - fila_1["celdas"][
                    0
                ]["y"]
                distancia_2 = fila_3["celdas"][0]["y"] - fila_2["celdas"][
                    0
                ]["y"]
                distancia_3 = fila_4["celdas"][0]["y"] - fila_3["celdas"][
                    0
                ]["y"]

                distancias.append(distancia_1)
                distancias.append(distancia_2)
                distancias.append(distancia_3)

                mayor = max(distancias)
                menor = min(distancias)

                variacion = mayor - menor

                variaciones.append({"indice": j, "variacion": variacion})

        return variaciones

    ##########################################################################
    # ORGANIZA LAS EJECUCIONES DE ANTERIORES FUNCIONES Y APORTA INFO
    ##########################################################################
    def analizar_geometria_filas(self):

        self.separaciones = []

        for i in range(len(self.bloques)- 1):
            fila_actual = self.bloques[i]
            fila_siguiente = self.bloques[i + 1]

            if fila_actual["pagina"] == fila_siguiente["pagina"]:

                # comparamos filas
                coincidencias, proporcion = self.comparar_filas(fila_actual, fila_siguiente)
                #analizamos separacion
                espacio_libre, nivel = self.analizar_separacion(fila_actual, fila_siguiente)
                # calculamos  misma cantidad | diferencia de celdas
                cantidad_actual = len(fila_actual["celdas"])
                cantidad_siguiente = len(fila_siguiente["celdas"])

                misma_cantidad = cantidad_actual == cantidad_siguiente
                diferencia_celdas = abs(cantidad_actual - cantidad_siguiente)

                separacion = {
                    "pagina": fila_actual["pagina"],
                    "texto_anterior": fila_actual["texto"],
                    "texto_siguiente": fila_siguiente["texto"],
                    "espacio_libre": espacio_libre,
                    "proporcion": proporcion,
                    "misma_cantidad": misma_cantidad,
                    "coincidencias": coincidencias,
                    "diferencia_celdas": diferencia_celdas,
                    "nivel_separacion": nivel
                }

                self.separaciones.append(separacion)
                print(separacion)

        variaciones = self.analizar_regularidad_vertical(self.bloques)

        for indice, grupo in enumerate(variaciones):

            inicio = grupo["indice"]

            filas = self.bloques[inicio:inicio + 4]

            print(f"\nGrupo {indice}")

            for fila in filas:
                print(fila["texto"])

    ##########################################################################
    # CUENTA LAS SEPARACIONES ENTRE CELDAS APORTA MAS INFO
    ##########################################################################

    def analizar_estabilidad_celdas(self):
        diferencias = {}
        iguales = 0
        diferentes = 0

        for separacion in self.separaciones:
            valor = separacion["diferencia_celdas"]
            if separacion["misma_cantidad"]:
                iguales += 1
            if separacion["diferencia_celdas"] > 0:
                diferentes += 1
            if valor in diferencias:
                diferencias[valor] += 1
            else:
                diferencias[valor] = 1
            if valor > 0:
                print(f"Página: {separacion['pagina']} | "
                    f"Diferencia: {valor} | "
                    f"Anterior: {separacion['texto_anterior']} | "
                    f"Siguiente: {separacion['texto_siguiente']}")

        print("Iguales:", iguales)
        print("Diferentes:", diferentes)
        print("distribucion de diferencias ", diferencias)

    def calcular_ancho(self):
        for bloque in self.bloques:
            if bloque["pagina"] == 2 and bloque["texto"].startswith("01"):
                for celda in bloque["celdas"]:
                    print(
                        f"Texto: {celda['texto']} | "
                        f"X: {celda['x']} | "
                        f"Ancho: {celda['ancho']}"
                    )



    # def visualizar_columnas(self, columnas_por_pagina):
    #
    #     with pymupdf.open(self.pdf) as pdf:
    #
    #         for numero_pagina, pagina in enumerate(pdf, start=1):
    #             columnas = columnas_por_pagina[numero_pagina]
    #             ruta_imagen = self.imagenes[numero_pagina - 1]
    #             imagen = pymupdf.Pixmap(ruta_imagen)
    #
    #             ancho_pdf = pagina.rect.width
    #             ancho_imagen = imagen.width
    #
    #             escala = ancho_imagen / ancho_pdf
    #             # escala: calcula la relación entre las dimensiones de la imagen y el PDF.
    #
    #
    #             for x in columnas:
    #                 x_pdf = x / escala
    #
    #                 punto_inicial = pymupdf.Point(x_pdf, 0)
    #                 punto_final = pymupdf.Point(x_pdf, pagina.rect.height)
    #
    #                 pagina.draw_line(punto_inicial,
    #                         punto_final,
    #                         color=(1, 0, 0),
    #                         width=0.7
    #                     )
    #
    #         nombre_pdf = self.path / "pdf_anotado.pdf"
    #         pdf.save(str(nombre_pdf))
    #

    def crear_word(self):

        documento = Document()

        tabla_actual = None
        columnas_actual = 0
        pagina_actual = None

        for bloque in self.bloques:

            if pagina_actual is None:
                pagina_actual = bloque["pagina"]

            elif bloque["pagina"] != pagina_actual:
                documento.add_page_break()
                pagina_actual = bloque["pagina"]

            if bloque["tipo"] == "titulo":
                tabla_actual = None

                documento.add_heading(bloque["texto"], level = 2)

            elif bloque["tipo"] == "formulario":
                tabla_actual = None
                tabla = documento.add_table(rows=1,
                    cols=len(bloque["celdas"]))

                tabla.style = "Table Grid"

                fila = tabla.rows[0].cells

                for i, celda in enumerate(
                    bloque["celdas"]
                ):
                    fila[i].text = celda["texto"].strip()

            elif bloque["tipo"] == "tabla":

                print(
                        "\nTABLA DETECTADA")

                print(
                    "Columnas:",
                    len(bloque["celdas"])
                )

                print(
                    bloque["celdas"]
                )


                if(tabla_actual is None 
                   or columnas_actual != len(bloque["celdas"])):

                    tabla_actual = documento.add_table(
                        rows=0,
                        cols=len(bloque["celdas"])
                    )

                    tabla_actual.style = "Table Grid"

                    columnas_actual = len(bloque["celdas"])

                fila = tabla_actual.add_row().cells

                for i, celda in enumerate(
                    bloque["celdas"]
                ):

                    fila[i].text = celda["texto"].strip()

            else:
                tabla_actual = None

                documento.add_paragraph(bloque["texto"])

        documento.save(self.salida)

        

        print(f"✅ El archivo Word se ha creado correctamente en: {self.salida}")

        return True

    # def limpiar_temporales(self):
    #
    #     for imagen in self.imagenes:
    #         if imagen.exists():
    #             imagen.unlink()


    def procesar(self):
        self.pdf_a_imagenes()
        self.ejecutar_ocr()
        self.analizar_bloques()
        self.analizar_geometria_filas()
        self.analizar_estabilidad_celdas()
        self.calcular_ancho()
        # columnas = self.detectar_columnas()
        # self.visualizar_columnas(columnas)
        # self.crear_word()
        # self.limpiar_temporales()

    



