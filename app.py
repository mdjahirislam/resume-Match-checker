import os
from flask import Flask, render_template, request
from analyzer import analyze_resume

app = Flask(__name__)

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/analyze", methods=["POST"])
def analyze():
    resume_file = request.files.get("resume")
    job_description = request.form.get("job_description", "")

    if not resume_file or resume_file.filename == "":
        return render_template("index.html", error="দয়া করে একটি PDF রেজুমে আপলোড করো।")

    if not resume_file.filename.lower().endswith(".pdf"):
        return render_template("index.html", error="শুধুমাত্র PDF ফাইল সাপোর্টেড।")

    save_path = os.path.join(app.config["UPLOAD_FOLDER"], resume_file.filename)
    resume_file.save(save_path)

    try:
        result = analyze_resume(save_path, job_description)
    finally:
        if os.path.exists(save_path):
            os.remove(save_path)

    return render_template("result.html", result=result)


if __name__ == "__main__":
    app.run(debug=True)