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

                # print(
                #     bloque["tipo"],
                #     bloque["texto"])

    #     print("\n===== POSICIONES X POR BLOQUE =====")
    #
    #     for bloque in self.bloques:
    #
    #         posiciones = [
    #             celda["x"]
    #             for celda in bloque["celdas"]
    #         ]
    #
    #         print(
    #             f"Página: {bloque['pagina']} | "
    #             f"Tipo: {bloque['tipo']} | "
    #             f"X: {posiciones}"
    # )
                
        # print("\n===== COORDENADAS DE LOS BLOQUES =====")
        #
        # for bloque in self.bloques:
        #
        #     print(f"\nTipo: {bloque['tipo']}")
        #     print(f"Página: {bloque['pagina']}")
        #
        #     for celda in bloque["celdas"]:
        #
        #         print(
        #             f"Texto: {celda['texto']} | "
        #             f"X: {celda['x']} | "
        #             f"Y: {celda['y']} | "
        #             f"Ancho: {celda['ancho']} | "
        #             f"Alto: {celda['alto']}"
        #         )

                

        # print("\nBLOQUES DETECTADOS\n")
        #
        # for bloque in self.bloques:
        #         print(bloque)
        #
        # print("\nPÁGINAS DETECTADAS EN LOS BLOQUES:")
        #
        # for pagina in sorted(set(bloque["pagina"] for bloque in self.bloques)):
        #     print(f"Página: {pagina}")
        #
        # print("\n===== BLOQUES POR PÁGINA =====")
        #
        # for bloque in self.bloques:
        #     print(
        #         f"Página: {bloque['pagina']} | "
        #         f"Tipo: {bloque['tipo']} | "
        #         f"Texto: {bloque['texto'][:70]}"
        #     )

    def detectar_columnas(self):
        
        tolerancia = 15 

        columnas_por_pagina = {}

        for bloque in self.bloques:
            pagina = bloque["pagina"]

            if pagina not in columnas_por_pagina:
                columnas_por_pagina[pagina] = []

            for celda in bloque["celdas"]:
                x = celda["x"]

                encontrada = False

                for columna in columnas_por_pagina[pagina]:
                
                    if abs(x - columna) <= tolerancia:
                        encontrada = True
                        break

                if not encontrada:
                    columnas_por_pagina[pagina].append(x)

        print("\n===== COLUMNAS DETECTADAS POR PÁGINA =====")
        print(columnas_por_pagina)


        return columnas_por_pagina

    def analizar_geometria_filas(self):

        for i in range(len(self.bloques)- 1):
            fila_actual = self.bloques[i]
            fila_siguiente = self.bloques[i + 1]

            if fila_actual["pagina"] == fila_siguiente["pagina"]:
                distancia =  fila_siguiente["celdas"][0]["y"] - fila_actual["celdas"][0]["y"]
                espacio_libre = distancia - fila_actual["alto"]

                x_actual = [celda["x"]for celda in fila_actual["celdas"]]
                x_siguiente = [celda["x"]for celda in fila_siguiente["celdas"]]

                diferencias_x = []
                coincidencias = 0

                for x1, x2 in zip(x_actual, x_siguiente):
                    diferencia= abs(x1 - x2)
                    diferencias_x.append(diferencia)
                    print(F"X actual: {x1} | X siguiente: {x2} | Diferencia {diferencia}")

                cantidad_actual = len(fila_actual["celdas"])
                cantidad_siguiente = len(fila_siguiente["celdas"])
                misma_cantidad = cantidad_actual == cantidad_siguiente
                diferencia_celdas = abs(cantidad_actual - cantidad_siguiente)

                for diferencia in diferencias_x:
                    if diferencia <= 10:
                        coincidencias += 1

                if diferencias_x:
                    proporcion = coincidencias / len(diferencias_x) if diferencias_x else 0

                if espacio_libre <= 20:
                    nivel = "pequeño"

                elif espacio_libre <= 100:
                    nivel = "mediano"

                else:
                    nivel = "grande"

                if espacio_libre >= 40:
                    separacion = {
                        "pagina": fila_actual["pagina"],
                        "texto_anterior": fila_actual["texto"],
                        "texto_siguiente": fila_siguiente["texto"],
                        "espacio_libre": espacio_libre,
                        "nivel_separacion": nivel,
                        "proporcion": proporcion,
                        "misma_cantidad": misma_cantidad,
                        "coincidencias": coincidencias,
                        "diferencia_celdas": diferencia_celdas
                    }

                    self.separaciones.append(separacion)

                    print(separacion)

            else:
                print(f"Comienza una nueva página: {fila_siguiente['pagina']}")

        for j in range(len(self.bloques) - 3):
            fila_1 = self.bloques[j]
            fila_2 = self.bloques[j + 1]
            fila_3 = self.bloques[j + 2]
            fila_4 = self.bloques[j + 3]

            if fila_1["pagina"] == fila_2["pagina"] and fila_1["pagina"] == fila_3["pagina"] and fila_1["pagina"] == fila_4["pagina"]:

                distancias = []
                distancia_1 = fila_2["celdas"][0]["y"] - fila_1["celdas"][0]["y"]
                distancia_2 = fila_3["celdas"][0]["y"] - fila_2["celdas"][0]["y"]
                distancia_3 = fila_4["celdas"][0]["y"] - fila_3["celdas"][0]["y"]

                distancias.append(distancia_1)
                distancias.append(distancia_2)
                distancias.append(distancia_3)

                mayor = max(distancias)
                menor = min(distancias)

                variacion = mayor - menor

                print(variacion)


    def visualizar_columnas(self, columnas_por_pagina):

        with pymupdf.open(self.pdf) as pdf:

            for numero_pagina, pagina in enumerate(pdf, start=1):
                columnas = columnas_por_pagina[numero_pagina]
                ruta_imagen = self.imagenes[numero_pagina - 1]
                imagen = pymupdf.Pixmap(ruta_imagen)

                ancho_pdf = pagina.rect.width
                ancho_imagen = imagen.width

                escala = ancho_imagen / ancho_pdf 
                # escala: calcula la relación entre las dimensiones de la imagen y el PDF.
                

                for x in columnas:
                    x_pdf = x / escala

                    punto_inicial = pymupdf.Point(x_pdf, 0)
                    punto_final = pymupdf.Point(x_pdf, pagina.rect.height)

                    pagina.draw_line(punto_inicial,
                            punto_final,
                            color=(1, 0, 0),
                            width=0.7
                        )

            nombre_pdf = self.path / "pdf_anotado.pdf"
            pdf.save(str(nombre_pdf))
                    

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

    def limpiar_temporales(self):

        for imagen in self.imagenes:
            if imagen.exists():
                imagen.unlink()


    def procesar(self):
        self.pdf_a_imagenes()
        self.ejecutar_ocr()
        self.analizar_bloques()
        self.analizar_geometria_filas()
        # columnas = self.detectar_columnas()
        # self.visualizar_columnas(columnas)
        # self.crear_word()
        # self.limpiar_temporales()

    



