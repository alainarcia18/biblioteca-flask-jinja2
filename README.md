# Biblioteca Personal — Flask + Jinja2 + KeyDB

Aplicación web de gestión de biblioteca personal desarrollada con **Flask**, **Jinja2** y **KeyDB / Redis**, separando completamente la lógica del backend de la presentación visual.

## Estructura del proyecto

```text
biblioteca-flask-jinja2/
├── app.py                  # Rutas Flask, validaciones y mensajes flash()
├── db.py                   # Capa de datos con redis-py (KeyDB / Redis Cloud)
├── requirements.txt        # Dependencias del proyecto
├── .env.example            # Plantilla de variables de entorno
├── .gitignore              # Exclusiones para Git/GitHub
├── templates/
│   ├── base.html           # Plantilla base (layout, navbar, flash y footer)
│   ├── macros.html         # Macros Jinja2 reutilizables (formulario, tabla y badges)
│   ├── index.html          # Listado de libros con bucle {% for %} y estadísticas
│   ├── agregar.html        # Formulario para agregar libro
│   ├── editar.html         # Formulario dinámico precargado con datos del libro
│   ├── eliminar.html       # Página de confirmación previa a la eliminación
│   ├── buscar.html         # Búsqueda dinámica y filtros por campo/estado
│   └── 404.html            # Página personalizada de error 404
└── static/
    ├── css/styles.css      # Hoja de estilos responsiva
    ├── js/app.js           # Cierre interactivo de alertas flash
    └── img/logo.svg        # Logotipo vectorial de la barra de navegación
```

## Conceptos de Jinja2 aplicados

- **Herencia de plantillas**: Todas las vistas heredan de `base.html` mediante `{% extends "base.html" %}` y sobrescriben `{% block title %}` y `{% block content %}`.
- **Variables y filtros**: Renderizado dinámico (`{{ libro.titulo }}`, `{{ resultados | length }}`, `{{ url_for(...) }}`).
- **Estructuras de control**: Bucles `{% for %}` para tablas y `<select>`, condicionales `{% if %}` / `{% elif %}` / `{% else %}` para estados vacíos, navegación activa y etiquetas de estado.
- **Macros reutilizables**: `templates/macros.html` encapsula el formulario (`render_libro_form`), la tabla (`render_tabla_libros`) y las insignias (`render_estado_badge`).
- **Mensajes flash**: `flash()` en `app.py` y `get_flashed_messages(with_categories=true)` en `base.html`.

## Configuración y ejecución en Windows (PowerShell / VS Code)

1. Abre la carpeta descomprimida en **Visual Studio Code** y abre una terminal PowerShell.
2. Crea y activa el entorno virtual:

```powershell
py -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

3. Instala las dependencias:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

4. Configura tu archivo `.env` copiando `.env.example`:

```powershell
Copy-Item .env.example .env
```

5. Edita `.env` según la base de datos que prefieras:
   - **Opción A (Nube — Redis Cloud gratis)**: descomenta `REDIS_URL` y pega tu cadena de conexión `redis://default:PASSWORD@HOST:PUERTO/0`.
   - **Opción B (Local — KeyDB / Docker)**: deja `KEYDB_HOST=127.0.0.1` y `KEYDB_PORT=6379` con tu contenedor o servicio KeyDB activo.

6. Ejecuta la aplicación:

```powershell
.\.venv\Scripts\python.exe app.py
```

Abre `http://127.0.0.1:5000` en tu navegador.
