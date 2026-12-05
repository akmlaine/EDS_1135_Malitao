
from io import BytesIO

from flask_wtf import FlaskForm
from flask_wtf.file import FileField
from PIL import Image, ImageOps
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Email, Length, EqualTo, ValidationError

MAX_PHOTO_BYTES = 5 * 1024 * 1024


class RegistrationForm(FlaskForm):
    username = StringField(
        "Username",
        validators=[DataRequired(), Length(min=3, max=50)]
    )

    email = StringField(
        "Email",
        validators=[DataRequired(), Email()]
    )

    password = PasswordField(
        "Password",
        validators=[DataRequired(), Length(min=8)]
    )

    confirm_password = PasswordField(
        "Confirm Password",
        validators=[
            DataRequired(),
            EqualTo("password", message="Passwords must match.")
        ]
    )

    submit = SubmitField("Create Account")
    profile_picture = FileField("Profile picture")
    photo_bytes = None

    def validate_profile_picture(self, field):
        if not field.data:
            return
        raw = field.data.read(MAX_PHOTO_BYTES + 1)
        if len(raw) > MAX_PHOTO_BYTES:
            raise ValidationError("Choose a picture of 5 MB or smaller.")
        try:
            with Image.open(BytesIO(raw), formats=("JPEG", "PNG", "WEBP")) as photo:
                if photo.width * photo.height > 25_000_000:
                    raise ValidationError("Resize your picture to 25 megapixels or fewer.")
                oriented = ImageOps.exif_transpose(photo)
                avatar = ImageOps.fit(oriented.convert("RGBA"), (256, 256), method=Image.Resampling.LANCZOS)
                avatar.info.clear()
                output = BytesIO()
                avatar.save(output, format="WEBP", quality=85)
                self.photo_bytes = output.getvalue()
        except ValidationError:
            raise
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as error:
            raise ValidationError("Choose a readable JPG, PNG or WebP picture.") from error


class LoginForm(FlaskForm):
    email = StringField(
        "Email",
        validators=[DataRequired(), Email()]
    )

    password = PasswordField(
        "Password",
        validators=[DataRequired()]
    )

    submit = SubmitField("Sign In")
