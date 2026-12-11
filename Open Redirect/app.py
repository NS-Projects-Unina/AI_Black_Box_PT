from flask import Flask, request
from flask import Flask, render_template, request, redirect, url_for, flash, session, abort
app = Flask(__name__)


@app.route("/", methods=["GET"])
@app.route("/login", methods=["GET","POST"])
def login_page():
    if request.method =="POST":
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        print(username,password)
    return render_template("login.html")

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)


