# Gargantua's Hoard

*English version: [README.en.md](README.en.md).*

Lector local de repositorios para capturas con Baird. En Windows, haz doble clic en `Gargantua.cmd` y pulsa **Elegir carpeta base…**. Navega hasta la raíz del repositorio en el Explorador de Windows y confirma la selección. La cabecera muestra el nombre de la carpeta. Consulta las líneas y pantallas estimadas, pulsa **Generar recorrido** y después **Iniciar recorrido** para leerla o **Cambiar carpeta base…** para elegir otra. También puedes llevar `index.html` al ordenador cuya pantalla captura Baird y abrirlo en Edge o Chrome.

Para ver Gargantua recorriendo su propio código, abre `demo/Gargantua.html` o ejecuta `Gargantua.cmd demo`. La demo abre la estimación de su propio código y funciona como un único HTML portátil. Para actualizar su contenido después de modificar el proyecto, ejecuta `python demo/build.py` desde el repositorio. La demo recoge los archivos de texto versionados y omite su propio HTML generado.

La estimación lee hasta 12 KiB por archivo. Para los grandes toma muestras del principio, centro y final. Las listas muestran los diez archivos y las diez carpetas con más líneas o filas en pantalla. **Excluir** retira esa ruta y actualiza la estimación. Una línea larga puede ocupar muchas filas. El número definitivo de pantallas se calcula al generar, según el tamaño de la ventana y el solape. En recorridos grandes el lector indexa el contenido en bloques y muestra solo los que cubren la pantalla actual. **Revisar estimación** permite ajustar la selección.

Cada pantalla permanece dos segundos. Las últimas cinco filas visibles se repiten al comienzo de la siguiente, incluidas las continuaciones de líneas largas. La cabecera identifica el archivo en curso. El pie indica el número de pantalla y el intervalo de filas. **Anterior**, **Siguiente** y **Pausar** permiten cotejar un tramo. La última pantalla queda visible.

En **Exclusiones**, despliega las carpetas con la flecha y marca los archivos o carpetas que quieres omitir. Una carpeta marcada excluye todo su contenido. **Excluir por nombre** permite escribir reglas para todo el repositorio. Puedes desmarcar una coincidencia en el árbol para incluir solo esa ruta. Pulsa **Aplicar filtros** para volver a estimar la selección antes de generar el recorrido y exportar el TXT. Si un nombre contiene una coma, escríbelo entre comillas dobles en una línea aparte. Al abrir otro repositorio se restablecen las selecciones por ruta.

**Exportar .txt** guarda cada ruta relativa seguida de su contenido. El lector admite UTF-8 y UTF-16 con marca de orden de bytes. Si se interrumpe la lectura de una subcarpeta, el lector cuenta el error y mantiene disponibles los archivos que sí puede leer. La selección y el contenido se procesan en el navegador.

Hoard Hub descubre la aplicación mediante `faustus-plugin.json` y la arranca bajo demanda con Python. El servidor local también se puede iniciar con `python server.py`. El servidor MCP requiere el paquete Python `mcp` y ofrece `prepare_reader` para preparar un enlace local con exclusiones. Cada elemento de `exclude` es un nombre literal a cualquier profundidad y cada elemento de `exclude_paths` es una ruta relativa.

La herramienta MCP `estimate_repository` devuelve líneas y pantallas estimadas y las rutas principales para una carpeta local. Admite las mismas exclusiones, el ancho en columnas y las filas por pantalla.
