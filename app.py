"""Aplicación web de Biblioteca Personal con Flask y plantillas dinámicas Jinja2."""

from __future__ import annotations

import os
from datetime import datetime

from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request, url_for

import db

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-biblioteca-jinja2-secret-key")


@app.context_processor
def inject_globals() -> dict[str, object]:
    """Inyecta variables globales disponibles en todas las plantillas Jinja2."""
    return {
        "current_year": datetime.now().year,
        "estados_validos": db.ESTADOS_VALIDOS,
    }


def _validar_formulario_libro(form_data: dict[str, str]) -> tuple[dict[str, str], list[str]]:
    """Extrae y valida los campos del formulario de libro."""
    datos = {
        "titulo": form_data.get("titulo", "").strip(),
        "autor": form_data.get("autor", "").strip(),
        "genero": form_data.get("genero", "").strip(),
        "estado": form_data.get("estado", "Pendiente").strip(),
        "anio": form_data.get("anio", "").strip(),
        "isbn": form_data.get("isbn", "").strip(),
    }

    errores: list[str] = []
    if not datos["titulo"]:
        errores.append("El título del libro es obligatorio.")
    if not datos["autor"]:
        errores.append("El autor del libro es obligatorio.")
    if not datos["genero"]:
        errores.append("El género del libro es obligatorio.")
    if datos["estado"] not in db.ESTADOS_VALIDOS:
        errores.append("Selecciona un estado de lectura válido.")
    if datos["anio"]:
        if not datos["anio"].isdigit() or not (1000 <= int(datos["anio"]) <= datetime.now().year + 1):
            errores.append(f"El año debe ser un número válido entre 1000 y {datetime.now().year + 1}.")

    return datos, errores


@app.route("/")
def index():
    """Vista principal: muestra el listado completo de libros y estadísticas."""
    try:
        libros = db.listar_libros()
        estadisticas = db.obtener_estadisticas(libros)
    except db.DatabaseConnectionError as exc:
        flash(str(exc), "error")
        libros = []
        estadisticas = db.obtener_estadisticas([])

    return render_template("index.html", libros=libros, estadisticas=estadisticas)


@app.route("/agregar", methods=["GET", "POST"])
def agregar_libro():
    """Vista para registrar un nuevo libro mediante formulario Jinja2."""
    if request.method == "POST":
        datos, errores = _validar_formulario_libro(request.form)
        if errores:
            for error in errores:
                flash(error, "error")
            return render_template("agregar.html", libro=datos), 400

        try:
            nuevo = db.crear_libro(**datos)
            flash(f'Libro "{nuevo["titulo"]}" agregado correctamente a tu biblioteca.', "success")
            return redirect(url_for("index"))
        except db.DatabaseConnectionError as exc:
            flash(str(exc), "error")
            return render_template("agregar.html", libro=datos), 503

    return render_template("agregar.html", libro={})


@app.route("/editar/<book_id>", methods=["GET", "POST"])
def editar_libro(book_id: str):
    """Vista para editar un libro existente cargando sus datos dinámicamente."""
    try:
        libro_actual = db.obtener_libro(book_id)
    except db.DatabaseConnectionError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))

    if not libro_actual:
        flash(f"No se encontró ningún libro con el ID {book_id}.", "warning")
        return redirect(url_for("index"))

    if request.method == "POST":
        datos, errores = _validar_formulario_libro(request.form)
        if errores:
            for error in errores:
                flash(error, "error")
            datos["id"] = book_id
            return render_template("editar.html", libro=datos), 400

        try:
            actualizado = db.actualizar_libro(book_id=book_id, **datos)
            if actualizado:
                flash(f'Libro "{actualizado["titulo"]}" actualizado correctamente.', "success")
            else:
                flash("El libro ya no existe en la base de datos.", "warning")
            return redirect(url_for("index"))
        except db.DatabaseConnectionError as exc:
            flash(str(exc), "error")
            datos["id"] = book_id
            return render_template("editar.html", libro=datos), 503

    return render_template("editar.html", libro=libro_actual)


@app.route("/eliminar/<book_id>", methods=["GET", "POST"])
def eliminar_libro(book_id: str):
    """Vista de confirmación antes de eliminar un libro existente."""
    try:
        libro = db.obtener_libro(book_id)
    except db.DatabaseConnectionError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))

    if not libro:
        flash(f"No se encontró ningún libro con el ID {book_id}.", "warning")
        return redirect(url_for("index"))

    if request.method == "POST":
        try:
            if db.eliminar_libro(book_id):
                flash(f'Libro "{libro["titulo"]}" eliminado definitivamente.', "success")
            else:
                flash("No fue posible eliminar el libro porque ya no existe.", "warning")
            return redirect(url_for("index"))
        except db.DatabaseConnectionError as exc:
            flash(str(exc), "error")
            return render_template("eliminar.html", libro=libro), 503

    return render_template("eliminar.html", libro=libro)


@app.route("/buscar")
def buscar_libros():
    """Vista dinámica de búsqueda y filtrado de libros."""
    termino = request.args.get("q", "").strip()
    campo = request.args.get("campo", "todos").strip()
    estado = request.args.get("estado", "").strip()
    busqueda_activa = any([termino, estado, campo != "todos"])

    try:
        resultados = db.buscar_libros(termino=termino, campo=campo, estado=estado) if busqueda_activa else db.listar_libros()
    except db.DatabaseConnectionError as exc:
        flash(str(exc), "error")
        resultados = []

    return render_template(
        "buscar.html",
        resultados=resultados,
        termino=termino,
        campo=campo,
        estado=estado,
        busqueda_activa=busqueda_activa,
    )


@app.errorhandler(404)
def pagina_no_encontrada(_error):
    """Renderiza una vista personalizada para rutas inexistentes."""
    return render_template("404.html"), 404


if __name__ == "__main__":
    debug_mode = os.getenv("FLASK_DEBUG", "True").lower() in ("true", "1", "yes")
    app.run(host="127.0.0.1", port=5000, debug=debug_mode)
