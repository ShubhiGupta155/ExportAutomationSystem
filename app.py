from flask import Flask, render_template, request, redirect, url_for, flash, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_mail import Mail, Message
from dotenv import load_dotenv
from sqlalchemy import or_
import pandas as pd
import os
from modules.ai_email_generator import generate_email
load_dotenv()

app = Flask(__name__)

# =====================================================
# Database Configuration
# =====================================================

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///database.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SECRET_KEY"] = "export_automation_secret_key"
app.config["MAIL_SERVER"] = "smtp.gmail.com"
app.config["MAIL_PORT"] = 587
app.config["MAIL_USE_TLS"] = True
app.config["MAIL_USE_SSL"] = False

app.config["MAIL_USERNAME"] = os.getenv("MAIL_USERNAME")
app.config["MAIL_PASSWORD"] = os.getenv("MAIL_PASSWORD")
app.config["MAIL_DEFAULT_SENDER"] = os.getenv("MAIL_USERNAME")

db = SQLAlchemy(app)
mail = Mail(app)

# =====================================================
# Buyer Model
# =====================================================

class Buyer(db.Model):
    __tablename__ = "buyers"

    id = db.Column(db.Integer, primary_key=True)

    company_name = db.Column(db.String(150), nullable=False)

    contact_person = db.Column(db.String(100), nullable=False)

    email = db.Column(db.String(150), unique=True, nullable=False)

    country = db.Column(db.String(100), nullable=False)

    def __repr__(self):
        return f"<Buyer {self.company_name}>"


# =====================================================
# Dashboard
# =====================================================

@app.route("/")
def home():

    total_buyers = Buyer.query.count()

    return render_template(
        "index.html",
        total_buyers=total_buyers
    )


# =====================================================
# Buyer List + Search
# =====================================================

@app.route("/buyers")
def buyers():

    search = request.args.get("search")

    if search:

        buyer_list = Buyer.query.filter(

            or_(
                Buyer.company_name.ilike(f"%{search}%"),
                Buyer.contact_person.ilike(f"%{search}%"),
                Buyer.email.ilike(f"%{search}%"),
                Buyer.country.ilike(f"%{search}%")
            )

        ).all()

    else:

        buyer_list = Buyer.query.order_by(Buyer.id.desc()).all()

    return render_template(
        "buyers.html",
        buyers=buyer_list,
        search=search
    )


# =====================================================
# Add Buyer
# =====================================================

@app.route("/add_buyer", methods=["GET", "POST"])
def add_buyer():

    if request.method == "POST":

        buyer = Buyer(

            company_name=request.form["company_name"],

            contact_person=request.form["contact_person"],

            email=request.form["email"],

            country=request.form["country"]

        )

        db.session.add(buyer)

        db.session.commit()
        flash("Buyer added successfully!", "success")
        return redirect(url_for("buyers"))

    return render_template("add_buyer.html")


# =====================================================
# Edit Buyer
# =====================================================

@app.route("/edit_buyer/<int:id>", methods=["GET", "POST"])
def edit_buyer(id):

    buyer = Buyer.query.get_or_404(id)

    if request.method == "POST":

        buyer.company_name = request.form["company_name"]

        buyer.contact_person = request.form["contact_person"]

        buyer.email = request.form["email"]

        buyer.country = request.form["country"]

        db.session.commit()
        flash("Buyer updated successfully!", "success")
        return redirect(url_for("buyers"))

    return render_template(
        "edit_buyer.html",
        buyer=buyer
    )


# =====================================================
# Delete Buyer
# =====================================================

@app.route("/delete_buyer/<int:id>")
def delete_buyer(id):

    buyer = Buyer.query.get_or_404(id)

    db.session.delete(buyer)

    db.session.commit()
    flash("Buyer deleted successfully!", "danger")

    return redirect(url_for("buyers"))
# =====================================================
# Import Buyers from CSV
# =====================================================

@app.route("/import_buyers", methods=["GET", "POST"])
def import_buyers():

    if request.method == "POST":

        file = request.files.get("csv_file")

        if not file or file.filename == "":
            flash("Please select a CSV file.", "warning")
            return redirect(url_for("import_buyers"))

        upload_folder = "uploads"

        os.makedirs(upload_folder, exist_ok=True)

        file_path = os.path.join(upload_folder, file.filename)

        file.save(file_path)

        try:

            data = pd.read_csv(file_path)

            for _, row in data.iterrows():

                existing = Buyer.query.filter_by(
                    email=row["email"]
                ).first()

                if existing:
                    continue

                buyer = Buyer(
                    company_name=row["company_name"],
                    contact_person=row["contact_person"],
                    email=row["email"],
                    country=row["country"]
                )

                db.session.add(buyer)

            db.session.commit()

            flash("CSV imported successfully!", "success")

        except Exception as e:

            flash(f"Import failed: {e}", "danger")

        return redirect(url_for("buyers"))

    return render_template("import_buyers.html")

# =====================================================
# Export Buyers to CSV
# =====================================================

@app.route("/export_buyers")
def export_buyers():

    buyers = Buyer.query.all()

    if not buyers:
        flash("No buyers available to export.", "warning")
        return redirect(url_for("buyers"))

    data = []

    for buyer in buyers:

        data.append({
            "company_name": buyer.company_name,
            "contact_person": buyer.contact_person,
            "email": buyer.email,
            "country": buyer.country
        })

    df = pd.DataFrame(data)

    export_folder = "exports"
    os.makedirs(export_folder, exist_ok=True)

    file_path = os.path.join(export_folder, "buyers_export.csv")

    df.to_csv(file_path, index=False)

    return send_file(
        file_path,
        as_attachment=True,
        download_name="buyers_export.csv"
    )
# =====================================================
# Reports
# =====================================================

@app.route("/reports")
def reports():

    total_buyers = Buyer.query.count()

    return render_template(
        "reports.html",
        total_buyers=total_buyers
    )


# =====================================================
# Send Email
# =====================================================

@app.route("/send_email", methods=["GET", "POST"])
def send_email():

    recipient = request.args.get("email", "")

    if request.method == "POST":

        recipient = request.form["recipient"]
        subject = request.form["subject"]
        body = request.form["body"]

        try:

            msg = Message(
                subject=subject,
                recipients=[recipient]
            )

            msg.body = body

            mail.send(msg)

            flash("Email sent successfully!", "success")

        except Exception as e:

            flash(f"Error: {e}", "danger")

        return redirect(url_for("send_email"))

    return render_template(
        "send_email.html",
        recipient=recipient
    )
@app.route("/bulk_email", methods=["POST"])
def bulk_email():

    buyer_ids = request.form.getlist("buyer_ids")

    if not buyer_ids:
        flash("Please select at least one buyer.", "warning")
        return redirect(url_for("buyers"))

    buyers = Buyer.query.filter(
        Buyer.id.in_(buyer_ids)
    ).all()

    return render_template(
        "bulk_email.html",
        buyers=buyers
    )
@app.route("/send_bulk_email", methods=["POST"])
def send_bulk_email():

    print("=== send_bulk_email called ===")

    emails = request.form.getlist("emails")
    subject = request.form["subject"]
    body = request.form["body"]

    print("Emails:", emails)
    print("Subject:", subject)

    success = 0
    failed = 0

    for email in emails:
        try:
            msg = Message(
                subject=subject,
                recipients=[email]
            )
            msg.body = body
            mail.send(msg)
            success += 1

        except Exception as e:
            print("Email error:", e)
            failed += 1

    flash(
        f"Emails sent: {success}, Failed: {failed}",
        "success"
    )

    return redirect(url_for("buyers"))
# =====================================================
# AI Email Generator
# =====================================================

@app.route("/ai_email")
def ai_email():
    return render_template(
        "ai_email.html",
        subject="",
        body="",
        prompt=""
    )


@app.route("/generate_ai_email", methods=["POST"])
def generate_ai_email():

    prompt = request.form["prompt"]

    try:
        result = generate_email(prompt)

        subject = ""
        body = ""

        if "Subject:" in result and "Body:" in result:
            parts = result.split("Body:")
            subject = parts[0].replace("Subject:", "").strip()
            body = parts[1].strip()
        else:
            body = result

        return render_template(
            "ai_email.html",
            prompt=prompt,
            subject=subject,
            body=body
        )

    except Exception as e:
        flash(f"AI Error: {e}", "danger")

        return render_template(
            "ai_email.html",
            prompt=prompt,
            subject="",
            body=""
        )
# =====================================================
# Settings
# =====================================================

@app.route("/settings")
def settings():

    return render_template("settings.html")


# =====================================================
# Run Application
# =====================================================

if __name__ == "__main__":

    with app.app_context():
        db.create_all()
    print(app.url_map)
    app.run(debug=True)
   