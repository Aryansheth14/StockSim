from flask_wtf import FlaskForm
from wtforms import EmailField, PasswordField, StringField, IntegerField, SubmitField, SelectField
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange


class RegistrationForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired(), Length(min=2, max=100)])
    email = EmailField("Email", validators=[DataRequired(), Email(), Length(max=255)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=6, max=128)])
    confirm_password = PasswordField(
        "Confirm Password",
        validators=[DataRequired(), EqualTo("password", message="Passwords must match")],
    )
    submit = SubmitField("Register")


class LoginForm(FlaskForm):
    email = EmailField("Email", validators=[DataRequired(), Email(), Length(max=255)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=6, max=128)])
    submit = SubmitField("Login")


class LookupForm(FlaskForm):
    symbol = StringField("Symbol", validators=[DataRequired(), Length(min=1, max=16)])
    submit = SubmitField("Lookup")


class TradeForm(FlaskForm):
    symbol = StringField("Symbol", validators=[DataRequired(), Length(min=1, max=16)])
    shares = IntegerField("Shares", validators=[DataRequired(), NumberRange(min=1, max=1000000)])
    trade_type = SelectField("Type", choices=[("BUY", "Buy"), ("SELL", "Sell")], validators=[DataRequired()])
    submit = SubmitField("Submit Trade")
