from flask import (
    Flask, flash, render_template, request, redirect, session,
    url_for, send_from_directory, abort, Response
)
from flask_wtf.csrf import CSRFError, CSRFProtect
from sqlalchemy.exc import IntegrityError
from config import Config
from models import db, User, ProfilePhoto
from flask_login import (
    LoginManager, login_user, login_required,
    current_user, logout_user
)
from forms import RegistrationForm, LoginForm, MAX_PHOTO_BYTES
from werkzeug.exceptions import RequestEntityTooLarge
from pathlib import Path
import re
from analysis.pipeline import DATASET_PATH, FILTER_FIELDS, START_DATE, END_DATE, MEASURES
from analysis.results import OUTPUTS, TABLE_FILES, GRAPH_FILES, current_results, findings_for_result, refresh_results

app = Flask(__name__)
app.config.from_object(Config)
app.config.update(ANALYSIS_SOURCE=DATASET_PATH, ANALYSIS_OUTPUTS=OUTPUTS)


@app.before_request
def limit_registration_upload():
    if request.endpoint == "signup":
        request.max_content_length = MAX_PHOTO_BYTES + 1024 * 1024


@app.errorhandler(RequestEntityTooLarge)
def upload_too_large(error):
    if request.endpoint == "signup":
        flash("Your upload was too large. Please choose a picture of 5 MB or smaller and try again.", "error")
        return redirect(url_for("signup"), code=303)
    return error


CSRFProtect(app)

# Initialize the database
db.init_app(app)

# Initialize Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "signin"


@app.template_filter("display_number")
def display_number(value, spec=".3f"):
    return "—" if value is None else format(value, spec)


@app.errorhandler(CSRFError)
def invalid_form_token(error):
    if request.endpoint == "refresh_analysis" and current_user.is_authenticated:
        flash("The refresh form expired or was invalid. Please try again.", "error")
        return redirect(url_for("dashboard"), code=303)
    if request.endpoint == "signout" and current_user.is_authenticated:
        flash("Your sign-out form expired or was invalid. Please select Sign Out again.", "error")
        return redirect(url_for("dashboard"), code=303)

    flash("This form expired or was invalid. Please submit it again.", "error")
    endpoint = "signup" if request.endpoint == "signup" else "signin"
    return redirect(url_for(endpoint), code=303)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


@app.route("/")
def home():
    return render_template("index.html", start=START_DATE, end=END_DATE)


@app.get("/about-system")
def about_system():
    return redirect(url_for("home", _anchor="about-system"))


@app.route("/signup", methods=["GET", "POST"])
def signup():
    form = RegistrationForm()

    if form.validate_on_submit():
        user = User(
            username=form.username.data,
            email=form.email.data
        )

        user.set_password(form.password.data)
        if form.photo_bytes:
            user.profile_photo = ProfilePhoto(image=form.photo_bytes)

        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            if User.query.filter_by(username=form.username.data).first():
                form.username.errors.append("That username is taken. Choose another username.")
            if User.query.filter_by(email=form.email.data).first():
                form.email.errors.append("An account already uses this email. Sign in or use another email.")
            if not form.errors:
                raise
        else:
            flash("Account created. Sign in to open your dashboard.", "success")
            return redirect(url_for("signin"), code=303)

    return render_template("signup.html", form=form)


@app.get("/account/profile-picture")
@login_required
def profile_picture():
    photo = current_user.profile_photo
    if photo is None:
        abort(404)
    return Response(photo.image, mimetype="image/webp", headers={"Cache-Control": "private, no-store"})


@app.route("/signin", methods=["GET", "POST"])
def signin():
    form = LoginForm()

    if form.validate_on_submit():
        user = User.query.filter_by(
            email=form.email.data
        ).first()

        if user and user.check_password(form.password.data):
            login_user(user)
            return redirect(url_for("dashboard"))

        flash("The email or password is incorrect. Please try again.", "error")

    return render_template("signin.html", form=form)


@app.route("/dashboard")
@login_required
def dashboard():
    result = current_results(app.config["ANALYSIS_OUTPUTS"])
    return render_template("dashboard.html", result=result, filter_fields=FILTER_FIELDS,
                           start=START_DATE, end=END_DATE)


@app.post("/analysis/refresh")
@login_required
def refresh_analysis():
    try:
        refresh_results(app.config["ANALYSIS_SOURCE"], app.config["ANALYSIS_OUTPUTS"])
    except (ValueError, OSError) as error:
        app.logger.exception("Corby analysis refresh failed")
        flash(f"Refresh failed. {error}", "error")
    else:
        flash("Results refreshed. The dashboard, analysis and downloads are ready.", "success")
    return redirect(url_for("dashboard"), code=303)


@app.route("/about")
@login_required
def about():
    return render_template("about.html", result=current_results(app.config["ANALYSIS_OUTPUTS"]))

@app.route("/analysis")
@login_required
def analysis():
    result = current_results(app.config["ANALYSIS_OUTPUTS"])
    if result is None:
        flash("Select Refresh Results to build the first analysis.", "info")
        return redirect(url_for("dashboard"))
    result["findings"] = findings_for_result(result, app.config["ANALYSIS_OUTPUTS"])
    downloads = TABLE_FILES.copy()
    if "correlation_counts" not in result:
        downloads.pop("correlation_counts.csv")
    return render_template("analysis.html", downloads=downloads, measures=MEASURES, **result)


@app.get("/results/<version>/<category>/<filename>")
@login_required
def result_file(version, category, filename):
    allowed = TABLE_FILES if category == "tables" else GRAPH_FILES.get(category, set())
    if not re.fullmatch(r"[0-9a-f]{64}", version) or filename not in allowed:
        abort(404)
    folder = Path(app.config["ANALYSIS_OUTPUTS"]) / category / version
    return send_from_directory(folder, filename, as_attachment=(category == "tables"))


@app.route("/visualizations/<category>/<filename>")
@login_required
def visualization_file(category, filename):
    if category == "interactive":
        category = "animations"
    if category not in GRAPH_FILES:
        abort(404)
    result = current_results(app.config["ANALYSIS_OUTPUTS"])
    if result and filename in GRAPH_FILES[category]:
        return redirect(url_for("result_file", version=result["version"], category=category, filename=filename))
    return send_from_directory(Path(app.config["ANALYSIS_OUTPUTS"]) / category, filename)


@app.post("/signout")
@login_required
def signout():
    session.clear()
    logout_user()
    return redirect(url_for("signed_out"), code=303)


@app.get("/signed-out")
def signed_out():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    return render_template("signed_out.html")

# Create the database tables
with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(debug=True)
