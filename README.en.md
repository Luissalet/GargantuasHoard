# Gargantua's Hoard

*Versión en español: [README.md](README.md).*

Gargantua is a local repository reader for screen capture with Baird. On Windows, double-click `Gargantua.cmd` to open the reader in your default browser. You can also copy `index.html` to the computer whose screen Baird captures and open it in Edge or Chrome. The reader's controls are in Spanish. Click **Elegir carpeta base…** and select the repository's root folder. The reader estimates the selected repository. Click **Generar recorrido**, then **Iniciar recorrido** to start paging through the files or **Cambiar carpeta base…** to select another folder. When the browser supports the native folder picker, it reopens at the current folder. Cancelling leaves the current selection in place.

To see Gargantua page through a snapshot of its own source, open `demo/Gargantua.html` or run `Gargantua.cmd demo`. The demo opens at the estimate for its own source and works as a single offline HTML file. To refresh the snapshot, run `python demo/build.py` from the repository. The build embeds the current UTF-8 text of tracked files and skips the generated HTML itself.

The estimate samples up to 12 KiB per file, using the beginning, middle and end of large files. The rankings show the ten largest files and folders by source lines or wrapped screen rows. Click **Excluir** beside a path to update the estimate. Generation determines the page count for the current layout. Large selections are indexed in blocks and only the visible blocks are rendered. Click **Revisar estimación** to adjust the selection.

Choose the interval, including fractional seconds, in **Segundos por pantalla**. It defaults to two seconds and the browser remembers your choice. The preview estimates the duration until the final screen appears. During playback, **Tiempo restante** counts down, freezes on pause and adjusts to speed changes and manual navigation. The reader repeats the last five visible rows at the top of the next page, including wrapped lines. The path above the text identifies the file at the top of the current page. The footer shows the page number and row range. **Anterior**, **Siguiente**, and **Pausar** let you inspect a section. The last page stays on screen.

**Exclusiones** opens a large dialog with the file tree and text rules. Check a path to exclude it and its descendants. Enable **Solo excluidos** to show the excluded paths and their parent folders. Clicking **Excluir** beside a ranked path updates the estimate immediately and reveals the checked path when you open the tree. Uncheck it there to include it again. **Aplicar filtros**, **Cerrar** and Escape keep edits and update the estimate.

Separate rules with commas or newlines. `run_df1*` (also `run_df1\*`) excludes names with that prefix at any depth. `run_df1/*` excludes the contents of that folder at the repository root. `?` matches one character and `logs/**/*.txt` matches text files at any depth under `logs`. A leading slash anchors a rule to the root and a trailing slash selects directories. A later `!` rule restores matches when their parent is accessible. Lines beginning with `#` are comments. Double-quote a literal name with commas or wildcards on a separate line. Choosing another repository clears path selections.

**Exportar .txt** saves `<folder>-hoard.txt` in UTF-8 with each relative path followed by its contents. The reader accepts UTF-8 and UTF-16 with a byte order mark. It skips files detected as binary, files in unsupported encodings, and files it cannot read. If a subfolder becomes unreadable during the walk, the reader counts the error and keeps the files it could read. The browser handles folder selection and file contents locally.

Hoard Hub discovers Gargantua via `faustus-plugin.json` and starts it on demand with Python. To serve the reader manually, run `python server.py` from the repository and open `http://127.0.0.1:5284/`. Use `--port` to change the port. Both `GET /` and `GET /index.html` serve the reader. `GET /api/health` returns the service status.

For MCP, run `python mcp_server.py` over standard input and output with Python 3.10 or later and the `mcp` package installed. The `prepare_reader` tool returns a local `file:` URL for the reader. Both arguments are optional. `exclude` supplies file or folder names (each passed literally, commas included) and replaces the default name rules when provided. `exclude_paths` supplies exact paths relative to the selected base folder, using `/` between components. The link leaves the folder selection to the person opening it.

The MCP tool `estimate_repository` returns estimated lines and screens and the highest-ranking paths for a local folder. It accepts the same exclusions, column width, rows per screen and an optional `seconds_per_screen` interval. The result includes `estimated_duration_seconds`. The `prepare_reader` tool accepts the same interval.

Both tools accept `exclude_patterns` for patterns and `exclude` for literal names.
