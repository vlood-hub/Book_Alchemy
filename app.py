from flask import Flask, render_template, request, url_for, flash, redirect
from data_models import db, Author, Book
from datetime import datetime
from sqlalchemy.orm import joinedload
from sqlalchemy import or_, func
from pathlib import Path

BASE_DIR = Path(__file__).parent
DB_DIR = BASE_DIR / "data"
DB_FILE = DB_DIR / "library.sqlite"

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{DB_FILE}"
app.secret_key = "dev"

db.init_app(app)

@app.route('/')
def home():
    """Display the book library, search through it and sort the results."""
    query = Book.query.options(joinedload(Book.author)).join(Author)

    # Search
    search_query = request.args.get('q', '').strip()
    if search_query:
        pattern = f"%{search_query}%"
        query = query.filter(
            or_(
                func.lower(Book.title).like(func.lower(pattern)), # Search by Book Title
                func.lower(Author.name).like(func.lower(pattern)), # Search by Author Name
                func.lower(Book.isbn).like(func.lower(pattern)) # Search by ISBN
            )
        )

    # Sort
    sort_by = request.args.get('sort', 'title')
    if sort_by == 'author':
        query = query.order_by(
            func.lower(Author.name),
            func.lower(Book.title)
        )
    elif sort_by == 'title':
        query = query.order_by(
            func.lower(Book.title)
        )
    books = query.all()

    return render_template('home.html', books=books, current_sort=sort_by, q=search_query)


@app.route('/add_author', methods=['GET', 'POST'])
def add_author():
    "Handles the author addition form"
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        birth_date_raw = request.form.get('birth_date', '').strip()
        death_date_raw = request.form.get('date_of_death', '').strip()

        if not name:
            flash("Name is required.", "author_danger")
            return redirect(url_for('add_author'))

        try:
            birth_date = datetime.strptime(birth_date_raw,
                                            '%Y-%m-%d').date() if birth_date_raw else None
            date_of_death = datetime.strptime(death_date_raw,
                                              '%Y-%m-%d').date() if death_date_raw else None

            author = Author(name=name, birth_date=birth_date, date_of_death=date_of_death)
            db.session.add(author)
            db.session.commit()

            flash(f"Author '{name}' added successfully.", "author_success")
            return redirect(url_for('add_author'))
        except Exception as e:
            db.session.rollback()
            flash(f"This author already exists", "author_danger")
            return redirect(url_for('add_author'))

    return render_template('add_author.html')


@app.route('/add_book', methods=['GET', 'POST'])
def add_book():
    """Handles the book addition form."""
    if request.method == 'POST':
        isbn = request.form.get('isbn', '').strip()
        title = request.form.get('title', '').strip()
        pub_year_raw = request.form.get('publication_year', '').strip()
        author_id_raw = request.form.get('author_id', '').strip()

        if not isbn:
            flash("ISBN is required.", "book_danger")
            return redirect(url_for('add_book'))
        if not title:
            flash("Title is required.", "book_danger")
            return redirect(url_for('add_book'))
        if not author_id_raw:
            flash("Please select an author.", "book_danger")
            return redirect(url_for('add_book'))

        try:
            publication_year = int(pub_year_raw) if pub_year_raw else None
        except ValueError:
            flash("Publication year must be a number (YYYY) or left empty.", "book_danger")
            return redirect(url_for('add_book'))

        try:
            author_id = int(author_id_raw)
        except ValueError:
            flash("Invalid author selection.", "book_danger")
            return redirect(url_for('add_book'))

        author = Author.query.get(author_id)
        if not author:
            flash("Selected author does not exist.", "book_danger")
            return redirect(url_for('add_book'))

        try:
            book = Book(
                isbn=isbn,
                title=title,
                publication_year=publication_year,
                author_id=author_id
                )
            db.session.add(book)
            db.session.commit()
            flash(f"Book '{title}' added successfully.", "book_success")
            return redirect(url_for('add_book'))
        except Exception as e:
            db.session.rollback()
            flash(f"The book couldn't be add right now. Please try again later.", "book_danger")
            return redirect(url_for('add_book'))

    # GET: render form with author dropdown
    authors = Author.query.order_by(Author.name).all()
    return render_template('add_book.html', authors=authors)


@app.route('/book/<int:book_id>/delete', methods=['POST'])
def delete_book(book_id):
    """Delete a book and remove its author if they have no other books."""
    book = Book.query.get(book_id)
    if not book:
        flash("Book not found.", "home_danger")
        return redirect(url_for('home'))

    title = book.title
    author_id = book.author_id

    try:
        db.session.delete(book)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f"Error deleting book: {e}", "home_danger")
        return redirect(url_for('home'))

    # If author has no other books, delete the author as well
    remaining = Book.query.filter_by(author_id=author_id).count()
    if remaining == 0:
        author = Author.query.get(author_id)
        if author:
            try:
                db.session.delete(author)
                db.session.commit()
                flash(f"Deleted book '{title}' and removed author '{author.name}' \
                       (no remaining books).", "home_success")
                return redirect(url_for('home'))
            except Exception as e:
                db.session.rollback()
                # Book already deleted; notify about author cleanup failure
                flash(f"Book '{title}' deleted but failed to remove author: {e}", "home_warning")
                return redirect(url_for('home'))

    flash(f"Deleted book '{title}'.", "home_success")
    return redirect(url_for('home'))


@app.route('/book/<int:book_id>/rate', methods=['POST'])
def rate_book(book_id):
    """Set the book rating."""
    book = Book.query.get_or_404(book_id)
    rating = request.form.get('rating')

    if rating:
        book.rating = int(rating)
        db.session.commit()

        return redirect(url_for('home', _anchor=f"book-{book.id}"))

    return redirect(url_for('home'))


@app.route('/author/<int:author_id>/delete', methods=['POST'])
def delete_author(author_id):
    """Delete author and all their books."""
    author = Author.query.get_or_404(author_id)
    author_name = author.name

    try:
        db.session.delete(author)
        db.session.commit()
        flash(f"Author '{author_name}' and all their books were deleted successfully.",
               "home_success")
    except Exception as e:
        db.session.rollback()
        flash(f"Error deleting author: {e}", "home_danger")

    return redirect(url_for('home'))


if __name__ == '__main__':
    with app.app_context():
        db.create_all()

    app.run(host="0.0.0.0", port=5000)