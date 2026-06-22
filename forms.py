# forms.py
from flask_wtf import FlaskForm
from wtforms import StringField, IntegerField, FloatField, PasswordField, SelectField, TextAreaField
from wtforms.validators import DataRequired, Length, NumberRange, Email, Optional, EqualTo

class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=80)])
    password = PasswordField('Password', validators=[DataRequired()])
    
class RegisterForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=80)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])

class ProductForm(FlaskForm):
    name = StringField('Product Name', validators=[DataRequired(), Length(min=2, max=100)])
    category = StringField('Category', validators=[DataRequired(), Length(max=50)])
    quantity = IntegerField('Quantity', validators=[DataRequired(), NumberRange(min=0)])
    unit_price = FloatField('Unit Price ($)', validators=[DataRequired(), NumberRange(min=0.01)])
    low_stock_threshold = IntegerField('Alert When Below', validators=[DataRequired(), NumberRange(min=0)])
    supplier = StringField('Supplier', validators=[Optional(), Length(max=100)])

class OrderForm(FlaskForm):
    product_id = SelectField('Product', coerce=int, validators=[DataRequired()])
    order_type = SelectField('Order Type', choices=[('IN', 'Stock IN'), ('OUT', 'Stock OUT')], validators=[DataRequired()])
    quantity = IntegerField('Quantity', validators=[DataRequired(), NumberRange(min=1)])
    note = StringField('Note', validators=[Optional(), Length(max=200)])

class SearchFilterForm(FlaskForm):
    search = StringField('Search', validators=[Optional()])
    category = SelectField('Category', validators=[Optional()])