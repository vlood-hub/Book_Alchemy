from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Author(db.Model):
    __tablename__ = 'authors'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(200), unique=True, nullable=False)
    birth_date = db.Column(db.Date, nullable=True)
    date_of_death = db.Column(db.Date, nullable=True)

    books = db.relationship('Book', backref='author', lazy=True, cascade="all, delete")

    def __repr__(self):
        return (f"<Author id={self.id} name={self.name!r} "
                f"birth_date={self.birth_date!r} date_of_death={self.date_of_death!r}>")

    def __str__(self):
        birth = getattr(self.birth_date, 'year', None) or 'n/a'
        death = getattr(self.date_of_death, 'year', None) or 'n/a'
        return f"{self.name} (b. {birth}, d. {death})"


class Book(db.Model):
    __tablename__ = 'books'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    isbn = db.Column(db.String(20), nullable=False, unique=True)
    title = db.Column(db.String(300), nullable=False)
    publication_year = db.Column(db.Integer, nullable=True)
    rating = db.Column(db.Integer, nullable=True)

    author_id = db.Column(db.Integer, db.ForeignKey('authors.id'), nullable=False)

    def __repr__(self):
        return f"<Book id={self.id} isbn={self.isbn!r} title={self.title!r}>"

    def __str__(self):
        year = self.publication_year or 'n/a'
        author_name = self.author.name if self.author else 'Unknown'
        return f"{self.title} ({year}) by {author_name}"