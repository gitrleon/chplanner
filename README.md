# CHPlanner (Crestron Home Planner)

**CHPlanner** es una aplicación de escritorio para generar automáticamente configuraciones y
documentación técnica de instalaciones **Crestron Home**. A partir de los
requisitos de una vivienda (estancias, iluminación y motores), selecciona y
dimensiona los equipos y genera el listado de materiales y la documentación
de conexionado.

> Proyecto desarrollado como parte del **Trabajo Fin de Estudio** del **Grado en
> Ingeniería Informática** de la **Universidad Internacional de La Rioja (UNIR)**.
> Autor: Raúl de León de la Fuente. Licencia: [MIT](LICENSE).


## Requisitos

- Python 3.12 (recomendado; funciona con 3.10 o superior).
- Windows 10/11: no necesita nada más (usa Microsoft Edge WebView2, que ya viene con el sistema).
- Linux: el modo escritorio necesita GTK o Qt para `pywebview`; si no los tienes, usa `--navegador`.

## Ejecutar en desarrollo

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux
pip install -r requirements-dev.txt

python app.py                   # ventana de escritorio
python app.py --navegador       # en el navegador
```

Los proyectos se guardan en `~/CHPlanner/proyectos/`
(en Windows, `C:\Users\<usuario>\CHPlanner\proyectos\`).


## Generar el ejecutable

PyInstaller solo genera ejecutables para el sistema en el que se ejecuta, así
que el `.exe` de Windows hay que construirlo en Windows.

```bat
construir_windows.bat            :: dist\CHPlanner.exe
construir_windows.bat consola    :: igual, pero con consola para ver errores
```

En macOS o Linux: `./construir.sh`.
