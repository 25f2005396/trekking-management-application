from flask_wtf import FlaskForm
from wtforms import StringField, IntegerField, TextAreaField, SelectField, DateField, SubmitField
from wtforms.validators import DataRequired, Length, NumberRange


class TrekForm(FlaskForm):
    name = StringField(
        'Trek Name',
        validators=[DataRequired(), Length(min=3, max=150)]
    )

    location = StringField(
        'Location',
        validators=[DataRequired(), Length(min=2, max=150)]
    )

    difficulty = SelectField(
        'Difficulty',
        choices=[('Easy', 'Easy'), ('Moderate', 'Moderate'), ('Hard', 'Hard')],
        validators=[DataRequired()]
    )

    duration = IntegerField(
        'Duration (days)',
        validators=[DataRequired(), NumberRange(min=1, max=90)]
    )

    total_slots = IntegerField(
        'Total Slots',
        validators=[DataRequired(), NumberRange(min=1, max=500)]
    )

    description = TextAreaField(
        'Description'
    )

    start_date = DateField(
        'Start Date',
        validators=[DataRequired()]
    )

    end_date = DateField(
        'End Date',
        validators=[DataRequired()]
    )

    submit = SubmitField('Save Trek')

    def validate(self, extra_validators=None):
        if not super().validate(extra_validators):
            return False

        if self.end_date.data < self.start_date.data:
            self.end_date.errors.append('End date must be on or after the start date.')
            return False

        return True


class AssignStaffForm(FlaskForm):
    staff_id = SelectField(
        'Assign Staff',
        coerce=int,
        validators=[DataRequired()]
    )

    submit = SubmitField('Assign')


class StaffTrekUpdateForm(FlaskForm):
    available_slots = IntegerField(
        'Available Slots',
        validators=[DataRequired(), NumberRange(min=0, max=500)]
    )

    status = SelectField(
        'Status',
        choices=[('Open', 'Open'), ('Closed', 'Closed'), ('Completed', 'Completed')],
        validators=[DataRequired()]
    )

    submit = SubmitField('Update Trek')
