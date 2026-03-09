"""Flask application for managing a digital library of authors and books."""

from sqlalchemy import func
from datetime import date
import os
from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)

basedir = os.path.abspath(os.path.dirname(__file__))
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{os.path.join(basedir, 'data', 'library.sqlite')}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

from data_models import db, Author, Book
db.init_app(app)


@app.route("/add_author", methods=["GET", "POST"])
def add_author():
    """Display the add-author form and save a new author when the form is submitted."""
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        birth_date_str = request.form.get("birth_date", "").strip()
        date_of_death_str = request.form.get("date_of_death", "").strip()

        birth_date = date.fromisoformat(birth_date_str) if birth_date_str else None
        date_of_death = date.fromisoformat(date_of_death_str) if date_of_death_str else None

        if name and birth_date:
            author = Author(name=name, birth_date=birth_date, date_of_death=date_of_death)
            db.session.add(author)
            db.session.commit()
            return render_template("add_author.html", message="Author was added successfully!")

        return render_template("add_author.html", message="Please provide at least name and birth date.")

    return render_template("add_author.html")


@app.route("/add_book", methods=["GET", "POST"])
def add_book():
    """Display the add-book form and save a new book linked to a selected author."""
    authors = Author.query.order_by(Author.name).all()

    if request.method == "POST":
        isbn = request.form.get("isbn", "").strip()
        title = request.form.get("title", "").strip()
        publication_year_str = request.form.get("publication_year", "").strip()
        author_id_str = request.form.get("author_id", "").strip()

        if isbn and title and publication_year_str.isdigit() and author_id_str.isdigit():
            book = Book(
                isbn=isbn,
                title=title,
                publication_year=int(publication_year_str),
                author_id=int(author_id_str),
            )
            db.session.add(book)
            db.session.commit()
            return render_template("add_book.html", authors=authors, message="Book was added successfully!")

        return render_template("add_book.html", authors=authors, message="Please fill in all fields correctly.")

    return render_template("add_book.html", authors=authors)


@app.route("/")
def home():
    """Display the homepage with the library collection, sorting, search, and status messages."""
    flash_msg = request.args.get("message")
    sort = request.args.get("sort", "title")
    q = request.args.get("q", "").strip()

    query = Book.query.join(Author)

    if q:
        query = query.filter(Book.title.ilike(f"%{q}%"))

    if sort == "author":
        books = query.order_by(func.lower(Author.name), func.lower(Book.title)).all()
    else:
        books = query.order_by(func.lower(Book.title)).all()

    search_msg = None
    if q and not books:
        search_msg = f'No books found matching "{q}".'

    message = flash_msg or search_msg

    return render_template("home.html", books=books, sort=sort, q=q, message=message)


@app.route("/book/<int:book_id>/delete", methods=["POST"])
def delete_book(book_id):
    """Delete a selected book, optionally remove its author if no books remain, and redirect to the homepage."""
    book = Book.query.get_or_404(book_id)
    author_id = book.author_id

    db.session.delete(book)
    db.session.commit()

    remaining = Book.query.filter_by(author_id=author_id).count()
    if remaining == 0:
        author = Author.query.get(author_id)
        if author:
            db.session.delete(author)
            db.session.commit()

    return redirect(url_for("home", message="Book deleted successfully!"))


with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5002, debug=True)