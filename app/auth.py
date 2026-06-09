import logging
from flask import (Blueprint, render_template, redirect, url_for,
                   request, flash)
from flask_login import login_user, logout_user, login_required, current_user
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Length

from app import db
from app.models import User

auth_bp = Blueprint("auth", __name__)
logger = logging.getLogger("auth")


class LoginForm(FlaskForm):
    username = StringField("Usuário", validators=[DataRequired(), Length(3, 80)])
    password = PasswordField("Senha", validators=[DataRequired()])
    submit = SubmitField("Entrar")


class RegisterForm(FlaskForm):
    username = StringField("Usuário", validators=[DataRequired(), Length(3, 80)])
    password = PasswordField("Senha", validators=[DataRequired(), Length(6, 128)])
    submit = SubmitField("Registrar")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.tasks"))
    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(username=form.username.data).first():
            flash("Usuário já existe.", "danger")
            return render_template("register.html", form=form)
        user = User(username=form.username.data)
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        logger.info("AUTH_REGISTER_SUCCESS user=%s ip=%s",
                    user.username, request.remote_addr)
        flash("Conta criada. Faça login.", "success")
        return redirect(url_for("auth.login"))
    return render_template("register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.tasks"))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            logger.info("AUTH_LOGIN_SUCCESS user=%s ip=%s",
                        user.username, request.remote_addr)
            return redirect(url_for("main.tasks"))
        # Log de FRACASSO de autenticação (usado p/ detecção de brute force)
        logger.warning("AUTH_LOGIN_FAILURE user=%s ip=%s",
                       form.username.data, request.remote_addr)
        flash("Credenciais inválidas.", "danger")
    return render_template("login.html", form=form)


@auth_bp.route("/logout")
@login_required
def logout():
    logger.info("AUTH_LOGOUT user=%s ip=%s",
                current_user.username, request.remote_addr)
    logout_user()
    return redirect(url_for("auth.login"))
