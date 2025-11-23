from flask import Flask, render_template, request, redirect, session
import mysql.connector

def get_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="nmklop90",
        database="iconsaki"
    )


app = Flask(__name__)
app.secret_key = "abcd1234"
@app.route("/")
def home():
    return render_template("index.html")


@app.route("/play")
def play():
    db = get_db()
    cursor = db.cursor(dictionary=True)

    if "session_id" not in session:
        cursor.execute("INSERT INTO game_sessions () VALUES ()")
        db.commit()
        session["session_id"] = cursor.lastrowid

    session_id = session["session_id"]

    cursor.execute("SELECT question_id FROM user_responses WHERE session_id=%s", (session_id,))
    answered = [row["question_id"] for row in cursor.fetchall()]

    if answered:
        placeholders = ",".join(["%s"] * len(answered))
        query = f"SELECT * FROM questions WHERE is_active=1 AND question_id NOT IN ({placeholders}) LIMIT 1"
        cursor.execute(query, tuple(answered))
    else:
        cursor.execute("SELECT * FROM questions WHERE is_active=1 LIMIT 1")

    question = cursor.fetchone()

    if not question:
        return redirect("/result")

    return render_template("play.html", question=question)
@app.route("/save", methods=["POST"])
def save():
    db = get_db()
    cursor = db.cursor()

    session_id = session["session_id"]
    q_id = request.form["question_id"]
    answer_text = request.form["answer"]

    cursor.execute("SELECT answer_id FROM answers WHERE answer_text = %s", (answer_text,))
    answer_id = cursor.fetchone()[0]

    cursor.execute("""
        REPLACE INTO user_responses (session_id, question_id, answer_id)
        VALUES (%s, %s, %s)
    """, (session_id, q_id, answer_id))

    db.commit()
    return redirect("/play")

@app.route("/result")
def result():
    db = get_db()
    cursor = db.cursor(dictionary=True)

    session_id = session["session_id"]

    # COMPLEX JOIN QUERY
    cursor.execute("""
    SELECT p.person_id, p.name, p.description, COUNT(*) AS score
    FROM persons p
    JOIN person_answers pa ON p.person_id = pa.person_id
    JOIN user_responses ur ON pa.question_id = ur.question_id AND pa.answer_id = ur.answer_id
    WHERE ur.session_id = %s
    GROUP BY p.person_id, p.name, p.description
    ORDER BY score DESC
    LIMIT 1
    """, (session_id,))

    result = cursor.fetchone()

    return render_template("result.html", result=result)


@app.route("/admin/questions", methods=["GET", "POST"])
def admin_questions():
    db = get_db()
    cursor = db.cursor(dictionary=True)

    # Add question
    if request.method == "POST":
        text = request.form["question_text"]
        cursor.execute("INSERT INTO questions (question_text) VALUES (%s)", (text,))
        db.commit()

    # Delete question
    if "delete_id" in request.args:
        q_id = request.args.get("delete_id")
        cursor.execute("DELETE FROM person_answers WHERE question_id=%s", (q_id,))
        cursor.execute("DELETE FROM questions WHERE question_id=%s", (q_id,))
        db.commit()

    cursor.execute("SELECT * FROM questions ORDER BY question_id")
    questions = cursor.fetchall()

    return render_template("admin_questions.html", questions=questions)


if __name__ == "__main__":
    app.run(debug=True)
