from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Email, Length


class RegistrationForm(FlaskForm):
    name = StringField(
        'Full Name',
        validators=[
            DataRequired(),
            Length(min=3, max=120)
        ]
    )

    email = StringField(
        'Email',
        validators=[
            DataRequired(),
            Email()
        ]
    )

    contact = StringField(
        'Contact Number',
        validators=[
            Length(max=50)
        ]
    )

    password = PasswordField(
        'Password',
        validators=[
            DataRequired(),
            Length(min=6)
        ]
    )

    submit = SubmitField('Register')


class LoginForm(FlaskForm):

    email = StringField(
        'Email',
        validators=[
            DataRequired(),
            Email()
        ]
    )

    password = PasswordField(
        'Password',
        validators=[
            DataRequired()
        ]
    )

    submit = SubmitField('Login')


class ActionForm(FlaskForm):
    """Blank form used only to carry a CSRF token for
    Approve / Blacklist / Reactivate POST buttons."""
    submit = SubmitField('Confirm')


class EditProfileForm(FlaskForm):
    name = StringField(
        'Full Name',
        validators=[DataRequired(), Length(min=3, max=120)]
    )

    contact = StringField(
        'Contact Number',
        validators=[Length(max=50)]
    )

    submit = SubmitField('Save Changes')
