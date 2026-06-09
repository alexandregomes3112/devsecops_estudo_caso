import logging
from flask import (Blueprint, render_template, redirect, url_for,
                   request, flash, abort)
from flask_login import login_required, current_user
from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, Length

from app import db
from app.models import Task

main_bp = Blueprint("main", __name__)
logger = logging.getLogger("tasks")


class TaskForm(FlaskForm):
    title = StringField("Título", validators=[DataRequired(), Length(1, 140)])
    description = TextAreaField("Descrição")
    submit = SubmitField("Salvar")


@main_bp.route("/")
def index():
    return redirect(url_for("main.tasks"))


@main_bp.route("/health")
def health():
    return {"status": "ok"}, 200


@main_bp.route("/tasks")
@login_required
def tasks():
    q = request.args.get("q", "").strip()
    query = Task.query.filter_by(user_id=current_user.id)
    if q:
        query = query.filter(Task.title.ilike(f"%{q}%"))
    items = query.order_by(Task.created_at.desc()).all()
    return render_template("tasks.html", tasks=items, form=TaskForm(), q=q)


@main_bp.route("/tasks/create", methods=["POST"])
@login_required
def create_task():
    form = TaskForm()
    if form.validate_on_submit():
        task = Task(title=form.title.data,
                    description=form.description.data or "",
                    user_id=current_user.id)
        db.session.add(task)
        db.session.commit()
        logger.info("TASK_CREATE user=%s id=%s", current_user.username, task.id)
    return redirect(url_for("main.tasks"))


@main_bp.route("/tasks/<int:task_id>/toggle", methods=["POST"])
@login_required
def toggle_task(task_id):
    task = db.session.get(Task, task_id)
    if not task or task.user_id != current_user.id:
        abort(404)
    task.done = not task.done
    db.session.commit()
    logger.info("TASK_TOGGLE user=%s id=%s done=%s",
                current_user.username, task.id, task.done)
    return redirect(url_for("main.tasks"))


@main_bp.route("/tasks/<int:task_id>/delete", methods=["POST"])
@login_required
def delete_task(task_id):
    task = db.session.get(Task, task_id)
    if not task or task.user_id != current_user.id:
        abort(404)
    db.session.delete(task)
    db.session.commit()
    logger.info("TASK_DELETE user=%s id=%s", current_user.username, task_id)
    return redirect(url_for("main.tasks"))
