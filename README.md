# Gargantua's Hoard

Lector local de repositorios para capturas con Baird. Abre `index.html` en Edge o Chrome, elige la carpeta del repositorio y pulsa **Iniciar recorrido**. Puedes llevar ese mismo archivo al ordenador cuya pantalla captura Baird.

Cada pantalla permanece dos segundos. Las últimas cinco filas visibles se repiten al comienzo de la siguiente, incluidas las continuaciones de líneas largas. La cabecera identifica el archivo en curso. El pie indica el número de pantalla y el intervalo de filas. **Anterior**, **Siguiente** y **Pausar** permiten cotejar un tramo. La última pantalla queda visible.

En **Exclusiones** puedes añadir o quitar nombres exactos y aplicar los filtros a todas las subcarpetas. **Exportar .txt** guarda cada ruta relativa seguida de su contenido. El lector admite UTF-8 y UTF-16 con marca de orden de bytes. La selección y el contenido se procesan en el navegador.

Hoard Hub descubre la aplicación mediante `faustus-plugin.json` y la arranca bajo demanda con Python. El servidor local también se puede iniciar con `python server.py`. El servidor MCP requiere el paquete Python `mcp` y ofrece `prepare_reader` para preparar un enlace local con exclusiones.
