import database
from dotenv import load_dotenv

load_dotenv()

books = database.get_all_books()
print(f"Total books in database: {len(books)}")

for book in books:
    print(book)