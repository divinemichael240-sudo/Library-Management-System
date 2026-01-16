import sqlite3
import hashlib
from datetime import date

DB_NAME = "library.db"

# connection
def connect_db():
    return sqlite3.connect(DB_NAME)

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


# TABLES
def init_books_table():
    conn = connect_db()
    cur = conn.cursor()

    # Books
    cur.execute("""
    CREATE TABLE IF NOT EXISTS books (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        author TEXT NOT NULL,
        description TEXT,
        cover TEXT,
        category TEXT,
        quantity INTEGER DEFAULT 1,
        content TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # Users
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL
    )
    """)

    # Members
    cur.execute("""
    CREATE TABLE IF NOT EXISTS members (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT,
        member_type TEXT
    )
    """)

    # Loans
    cur.execute("""
    CREATE TABLE IF NOT EXISTS loans (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        book_id INTEGER,
        user_id INTEGER,
        member_id INTEGER,
        issue_date TEXT,
        return_date TEXT,
        returned INTEGER DEFAULT 0,
        FOREIGN KEY(book_id) REFERENCES books(id),
        FOREIGN KEY(user_id) REFERENCES users(id),
        FOREIGN KEY(member_id) REFERENCES members(id)
    )
    """)

    # Favourites
    cur.execute("""
    CREATE TABLE IF NOT EXISTS favourites (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        book_id INTEGER,
        added_date TEXT,
        FOREIGN KEY(user_id) REFERENCES users(id),
        FOREIGN KEY(book_id) REFERENCES books(id)
    )
    """)

    conn.commit()
    conn.close()


# USERS
def register_user(username, password, role="librarian"):
    conn = connect_db()
    cur = conn.cursor()
    try:
        cur.execute("""
        INSERT INTO users (username, password_hash, role)
        VALUES (?, ?, ?)
        """, (username, hash_password(password), role))
        conn.commit()
        user_id = cur.lastrowid
        conn.close()
        return user_id
    except sqlite3.IntegrityError:
        conn.close()
        return False


def authenticate_user(username, password):
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("""
    SELECT id, role FROM users
    WHERE username = ? AND password_hash = ?
    """, (username, hash_password(password)))
    user = cur.fetchone()
    conn.close()
    return user


# BOOKS
def seed_books():
    conn = connect_db()
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM books")
    if cur.fetchone()[0] > 0:
        conn.close()
        return

    # Sample book content
    sample_content = """The morning arrived quietly, the way important moments often do. No announcement. No warning. Just a pale light creeping across the room, touching the edges of things that had been exactly where they were the night before. The chair by the window. The book on the floor. The thoughts that hadn’t slept.

For a long time, nothing moved.

Then a breath. Slow. Careful. As if the air itself needed permission.

There was a sense—faint but persistent—that something had already changed. Not in a dramatic way. No thunder. No sudden realization. Just the uncomfortable awareness that the day ahead would not behave like the others. Days rarely do, once you start paying attention.

Outside, the world continued with impressive indifference. Cars passed. Voices rose and fell. Somewhere nearby, a door slammed shut with the confidence of someone who believed they were on time. It was tempting to believe that this noise meant normality, that life was still obedient to routine. That belief never lasts long.

The problem with memory is that it doesn’t ask when to arrive. It slips in uninvited, sits down heavily, and expects to be heard. A single thought was enough to unravel the quiet: This wasn’t how it was supposed to go.

That sentence had been repeated so many times it no longer sounded dramatic. It sounded factual. Like gravity. Like loss. Like the way certain choices echo longer than others.

There was a decision waiting to be made. Not a grand one. No speeches attached. Just a simple fork in the road: continue as planned, or stop pretending the plan still mattered. Both options carried weight. Both demanded something in return.

The strange thing about fear is how reasonable it can sound. It doesn’t shout. It explains. It lists consequences. It reminds you of past failures with a tone that suggests concern rather than cruelty. Courage, by contrast, rarely makes a good argument. It simply stands there, silent, waiting to see what you’ll do.

The clock on the wall clicked forward. Proof that time, at least, had chosen a side.

Whatever happened next would ripple outward—into conversations not yet spoken, into people not yet met, into versions of the future that would never exist if this moment passed untouched. That was the uncomfortable truth hiding beneath the calm surface of the room: moments like this were not neutral. They were loaded.

A hand reached for the book on the floor. The cover was worn, the pages slightly bent, as if they too had survived something. It opened easily to a marked place, the spine yielding without resistance. Some things, once opened often enough, stop fighting.

The words waited patiently.

And with them, the possibility that understanding—even imperfect understanding—might be enough to take the next step."""
    
    books = [
    ("Broken Vow", "Sophie Lark",
     "A dark mafia romance about loyalty, betrayal, and love tested by violence and power.",
     "covers/broken_vow.jpg", "Fiction", 1, sample_content),

    ("Black Hearts", "Jenna Wood",
     "A dark fantasy romance following a young woman drawn into a dangerous supernatural world of demons and forbidden love.",
     "covers/black_hearts.jpg", "Fiction", 1, sample_content),

    ("Die Arena", "Stephen King",
     "A brutal dystopian contest where survival is entertainment and stopping means death.",
     "covers/die_arena.jpg", "Philosophy", 1, sample_content),

    ("Gerald's Game", "Stephen King",
     "A psychological survival horror about a woman trapped alone after a deadly accident.",
     "covers/gerald's_game.jpg", "Self-help", 1, sample_content),

    ("God of Pain", "Rina Kent",
     "A dark romance exploring obsession, trauma, and the thin line between love and control.",
     "covers/god_of_pain.jpg", "Productivity", 1, sample_content),

    ("Brutal Prince", "Sophie Lark",
     "An enemies-to-lovers mafia romance fueled by power struggles and forced marriage.",
     "covers/brutal_prince.jpg", "Programming", 1, sample_content),

    ("Exquisite", "Jessica Klein",
     "A suspenseful romance wrapped in secrets, desire, and emotional vulnerability.",
     "covers/exquisite.jpg", "History", 1, sample_content),

    ("IT", "Stephen King",
     "A group of childhood friends confront an ancient evil that feeds on fear every 27 years.",
     "covers/it.jpg", "Finance", 1, sample_content),

    ("It Ends With Us", "Colleen Hoover",
     "An emotional romance tackling love, abuse, and the courage to break painful cycles.",
     "covers/it_ends_with_us.jpg", "Finance", 1, sample_content),

    ("Lisey's Story", "Stephen King",
     "A haunting love story blending grief, memory, and supernatural terror.",
     "covers/lisey's_story.jpg", "Self-help", 1, sample_content),

    ("Love Redesigned", "Lauren Asher",
     "A contemporary romance about rebuilding love, trust, and self-worth.",
     "covers/love_redesigned.jpg", "Fiction", 1, sample_content),

    ("Mercy", "Sara Cate",
     "A dark, provocative romance exploring forbidden desire and emotional healing.",
     "covers/mercy.jpg", "Fiction", 1, sample_content),

    ("Metropolis", "Wilhelm Mendoza",
     "A philosophical journey through ambition, identity, and human purpose.",
     "covers/metropolis.jpg", "Philosophy", 1, sample_content),

    ("Mile 81", "Stephen King",
     "A short horror tale about a mysterious car that consumes everything in its path.",
     "covers/mile_81.jpg", "Self-help", 1, sample_content),

    ("Once We Were Brothers", "Ronald H. Balson",
     "A legal thriller uncovering betrayal, survival, and justice rooted in the Holocaust.",
     "covers/once_we_were_brothers.jpg", "Productivity", 1, sample_content),

    ("The Secret", "Rhonda Byrne",
     "A motivational book centered on the Law of Attraction and mindset transformation.",
     "covers/secret.jpg", "Programming", 1, sample_content),

    ("Shadow Girl", "Liana Liu",
     "A psychological thriller blending grief, mystery, and supernatural tension.",
     "covers/shadow_girl.jpg", "History", 1, sample_content),

    ("Shore at the Edge of the World", "Angelina Hudson",
     "A haunting post-apocalyptic sci-fi story of isolation and survival.",
     "covers/shore_at_the_edge_of_the_world.jpg", "Finance", 1, sample_content),

    ("The Alchemist", "Paulo Coelho",
     "A timeless fable about destiny, dreams, and listening to your heart.",
     "covers/the_alchemist.jpg", "Finance", 1, sample_content),

    ("The Body", "Stephen King",
     "A coming-of-age story about friendship, loss, and the end of innocence.",
     "covers/the_body.jpg", "Self-help", 1, sample_content),

    ("The Co-worker", "Freida McFadden",
     "A fast-paced psychological thriller full of secrets, lies, and shocking twists.",
     "covers/the_cowoker.jpg", "Fiction", 1, sample_content),

    ("The Gunslinger", "Stephen King",
     "A dark fantasy western following a lone man pursuing destiny across a dying world.",
     "covers/the_gun_slinger.jpg", "Philosophy", 1, sample_content),

    ("The Right Move", "Liz Tomforde",
     "A slow-burn sports romance built on trust, banter, and emotional healing.",
     "covers/the_right_move.jpg", "Productivity", 1, sample_content),

    ("Verity", "Colleen Hoover",
     "A chilling romantic thriller uncovering disturbing truths hidden in a manuscript.",
     "covers/verity.jpg", "History", 1, sample_content),

    ("You've Reached Sam", "Dustin Thao",
     "A heartbreaking story about grief, love, and holding on after loss.",
     "covers/you've_reached_sam.jpg", "Finance", 1, sample_content),

    ("They Both Die at the End", "Adam Silvera",
     "Two strangers spend their last day alive learning how to truly live.",
     "covers/they_both_die_at_the_end.jpg", "Fiction", 1, sample_content),

    ("The Long Walk", "Stephen King",
     "A dystopian nightmare where teenagers walk until only one survives.",
     "covers/the_long_walk.jpg", "Philosophy", 1, sample_content),

    ("Misery", "Stephen King",
     "A novelist is held captive by an obsessed fan with terrifying intentions.",
     "covers/stephen_king.jpg", "Finance", 1, sample_content),

    ("In My Own Words", "Benjamin Akim",
     "An inspirational autobiography about resilience, faith, and finding your voice.",
     "covers/in_own_words.jpg", "Fiction", 1, sample_content),

    ("Strength of a Woman", "Gerry Winston",
     "A powerful memoir celebrating resilience, self-worth, and inner strength.",
     "covers/strenght_of_a_woman.jpg", "Finance", 1, sample_content),

    ("Success Faster", "Julie Nelson",
     "A practical guide to accelerating success in business and real estate.",
     "covers/success_faster.jpg", "Self-help", 1, sample_content),

    ("Wake Up Rabby", "Alice Becketh",
     "A gentle inspirational book encouraging self-awareness, purpose, and mindful living.",
     "covers/wake_up_rabby.jpg", "Self-help", 1, sample_content),

    ("Duma Key", "Stephen King",
     "A chilling supernatural novel about art, memory, and an island with a dark past.",
     "covers/duma_key.jpg", "Self-help", 1, sample_content),

    ("Other People's Money", "John Kay",
     "A critical examination of modern finance and how money is often misused.",
     "covers/offer_people's_money.jpg", "Programming", 1, sample_content),

    ("Ready to Roar", "Dave Bowden",
     "A motivational guide focused on confidence, leadership, and personal growth.",
     "covers/ready_to_roar.jpg", "History", 1, sample_content),

    ("Border Crossing", "Sneed B. Collard",
     "A thoughtful nonfiction story exploring borders, wildlife, and human impact.",
     "covers/border_crosssing.jpg", "Finance", 1, sample_content),

    ("Cujo", "Stephen King",
     "A terrifying horror novel about a once-friendly dog turned deadly.",
     "covers/cujo.jpg", "Self-help", 1, sample_content),

    ("Keeping 13", "Chloe Walsh",
     "An emotional young adult romance dealing with trauma, healing, and first love.",
     "covers/keeping_13.jpg", "Fiction", 1, sample_content),

    ("My Dear Benethon", "Johnson Stephens",
     "A reflective philosophical novel about love, loss, and personal meaning.",
     "covers/my_dear_benethon.jpg", "Philosophy", 1, sample_content),

    ("Prayers Is the Key", "Destiny Landry",
     "A faith-based book emphasizing prayer as a tool for strength and guidance.",
     "covers/prayers_is_the_key.jpg", "Self-help", 1, sample_content),

    ("Salem's Lot", "Stephen King",
     "A classic vampire horror novel set in a small town overtaken by evil.",
     "covers/salem's_lot.jpg", "Productivity", 1, sample_content),

    ("The Monster Sword", "Evelyn Scarborough",
     "A powerful memoir about survival, justice, and overcoming childhood abuse.",
     "covers/the_monster_sword.jpg", "Programming", 1, sample_content),

    ("Smart Money Secret", "Gerry Winston",
     "A practical personal finance guide focused on credit repair and financial freedom.",
     "covers/smart_money_secret.jpg", "Finance", 1, sample_content),

    ("Strenght Of A Woman", "Julie Nelson",
     "An empowering book celebrating resilience, courage, and womanhood.",
     "covers/strenght_of_a_woman.jpg", "Finance", 1, sample_content),

    ("Success Faster", "Napoleon Hill",
     "A classic success philosophy book centered on mindset, discipline, and ambition.",
     "covers/success_faster.jpg", "Self-help", 1, sample_content),

    ("In Own Words", "Benjamin Ackim",
     "A personal autobiography sharing lessons on leadership, faith, and growth.",
     "covers/in_own_words.jpg", "Fiction", 1, sample_content),

    ("The Flunctuation", "Donald Remphis",
     "A contemporary fiction novel exploring social justice and moral dilemmas.",
     "covers/the_flunctuation.jpg", "Fiction", 1, sample_content),

    ("The Defender", "Anna Huang",
     "A romantic suspense novel blending passion, secrets, and emotional intensity.",
     "covers/the_defender.jpg", "Fiction", 1, sample_content),

    ("The Stopover", "T L Swan",
     "A steamy contemporary romance sparked by a chance encounter and second chances.",
     "covers/the_stop_over.jpg", "Self-help", 1, sample_content),

    ("The Two of Us", "Taylor Torres",
     "A heartfelt romance about love, timing, and emotional connection.",
     "covers/the_two_of_us.jpg", "Programming", 1, sample_content),
]



    cur.executemany("""
    INSERT INTO books (title, author, description, cover, category, quantity, content)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """, books[:50])

    conn.commit()
    conn.close()


def get_all_books():
    """
    Fetch all books with calculated availability.
    Returns a list of dicts for UI.
    """
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("""
    SELECT 
        b.id, b.title, b.author, b.description, b.cover, b.category, b.quantity, b.content,
        (b.quantity - COUNT(l.id)) AS available
    FROM books b
    LEFT JOIN loans l ON b.id = l.book_id AND l.returned = 0
    GROUP BY b.id
    """)
    books = cur.fetchall()
    conn.close()

    result = []
    for b in books:
        result.append({
            "id": b[0],
            "title": b[1],
            "author": b[2],
            "description": b[3],
            "cover": b[4],
            "category": b[5],
            "quantity": b[6],
            "content": b[7],
            "available": b[8] > 0
        })
    return result


def borrow_book(book_id, user_id, return_date):
    conn = connect_db()
    cur = conn.cursor()

    cur.execute("""
    SELECT quantity - (
        SELECT COUNT(*) FROM loans
        WHERE book_id = ? AND returned = 0
    )
    FROM books WHERE id = ?
    """, (book_id, book_id))
    available = cur.fetchone()[0]

    if available <= 0:
        conn.close()
        return False

    cur.execute("""
    INSERT INTO loans (book_id, user_id, member_id, issue_date, return_date)
    VALUES (?, ?, ?, ?, ?)
    """, (book_id, user_id, 1, date.today().isoformat(), return_date))

    conn.commit()
    conn.close()
    return True


def return_book(loan_id):
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("UPDATE loans SET returned = 1 WHERE id = ?", (loan_id,))
    conn.commit()
    conn.close()


def get_books(limit=30, randomize=False):
    """
    Fetch books with availability for dashboard sections.
    Returns list of dicts.
    """
    conn = connect_db()
    cur = conn.cursor()
    query = """
    SELECT 
        b.id, b.title, b.author, b.description, b.cover, b.category, b.quantity, b.content,
        (b.quantity - COUNT(l.id)) AS available
    FROM books b
    LEFT JOIN loans l ON b.id = l.book_id AND l.returned = 0
    GROUP BY b.id
    """
    if randomize:
        query += " ORDER BY RANDOM()"
    else:
        query += " ORDER BY b.created_at DESC"
    query += " LIMIT ?"

    cur.execute(query, (limit,))
    books = cur.fetchall()
    conn.close()

    result = []
    for b in books:
        result.append({
            "id": b[0],
            "title": b[1],
            "author": b[2],
            "description": b[3],
            "cover": b[4],
            "category": b[5],
            "quantity": b[6],
            "content": b[7],
            "available": b[8] > 0
        })
    return result


def migrate_books_table():
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("PRAGMA table_info(books)")
    columns = [c[1] for c in cur.fetchall()]

    if "quantity" not in columns:
        cur.execute("ALTER TABLE books ADD COLUMN quantity INTEGER DEFAULT 1")
    if "content" not in columns:
        cur.execute("ALTER TABLE books ADD COLUMN content TEXT")
    
    # Check if user_id column exists in loans table
    cur.execute("PRAGMA table_info(loans)")
    loan_columns = [c[1] for c in cur.fetchall()]
    if "user_id" not in loan_columns:
        cur.execute("ALTER TABLE loans ADD COLUMN user_id INTEGER")
    
    conn.commit()
    conn.close()


def get_all_members():
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("SELECT id, name FROM members")
    rows = cur.fetchall()
    conn.close()
    return [{"id": r[0], "name": r[1]} for r in rows]


def get_active_loans(user_id=None):
    conn = connect_db()
    cur = conn.cursor()
    
    if user_id:
        cur.execute("""
            SELECT l.id, b.title, l.return_date,
                   (julianday('now') - julianday(l.return_date)) * 5 AS late_fee
            FROM loans l
            JOIN books b ON l.book_id = b.id
            WHERE l.returned = 0 AND l.user_id = ?
        """, (user_id,))
    else:
        cur.execute("""
            SELECT l.id, b.title, l.return_date,
                   (julianday('now') - julianday(l.return_date)) * 5 AS late_fee
            FROM loans l
            JOIN books b ON l.book_id = b.id
            WHERE l.returned = 0
        """)
    
    rows = cur.fetchall()
    conn.close()

    loans = []
    for r in rows:
        late_fee = max(int(r[3]), 0)
        loans.append({
            "loan_id": r[0],
            "book_title": r[1],
            "return_date": r[2],
            "late_fee": f"${late_fee}"
        })
    return loans


def mark_loan_returned(loan_id):
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("UPDATE loans SET returned = 1 WHERE id = ?", (loan_id,))
    conn.commit()
    conn.close()


def get_books_filtered(search_text="", category="Categories", limit=50):
    conn = sqlite3.connect("library.db")
    cur = conn.cursor()

    query = """
        SELECT 
            b.id,
            b.title,
            b.author,
            b.description,
            b.cover,
            b.category,
            b.quantity,
            b.content,
            (b.quantity - COUNT(l.id)) AS available
        FROM books b
        LEFT JOIN loans l ON b.id = l.book_id AND l.returned = 0
        WHERE 1=1
    """
    params = []

    if search_text:
        query += " AND (b.title LIKE ? OR b.author LIKE ?)"
        params.extend([f"%{search_text}%", f"%{search_text}%"])

    if category and category != "Categories":
        query += " AND b.category = ?"
        params.append(category)

    query += " GROUP BY b.id ORDER BY RANDOM() LIMIT ?"
    params.append(limit)

    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()

    books = []
    for r in rows:
        books.append({
            "id": r[0],
            "title": r[1],
            "author": r[2],
            "description": r[3],
            "cover": r[4],
            "category": r[5],
            "quantity": r[6],
            "content": r[7],
            "available": r[8] > 0
        })

    return books


def get_library_stats(user_id=None):
    conn = sqlite3.connect("library.db")
    cur = conn.cursor()

    cur.execute("SELECT SUM(quantity) FROM books")
    total = cur.fetchone()[0] or 0

    if user_id:
        cur.execute("SELECT COUNT(*) FROM loans WHERE returned = 0 AND user_id = ?", (user_id,))
    else:
        cur.execute("SELECT COUNT(*) FROM loans WHERE returned = 0")
    borrowed = cur.fetchone()[0] or 0

    available = total - borrowed

    if user_id:
        cur.execute("""
            SELECT COUNT(*) FROM loans
            WHERE return_date <= date('now', '+3 days')
            AND returned = 0
            AND user_id = ?
        """, (user_id,))
    else:
        cur.execute("""
            SELECT COUNT(*) FROM loans
            WHERE return_date <= date('now', '+3 days')
            AND returned = 0
        """)
    due_soon = cur.fetchone()[0] or 0

    conn.close()

    return {
        "total": total,
        "available": available,
        "borrowed": borrowed,
        "due_soon": due_soon
    }


def get_borrowed_books_count(user_id=None):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    if user_id:
        cur.execute("SELECT COUNT(*) FROM loans WHERE returned = 0 AND user_id = ?", (user_id,))
    else:
        cur.execute("SELECT COUNT(*) FROM loans WHERE returned = 0")
    count = cur.fetchone()[0]
    conn.close()
    return count


def add_to_favourites(user_id, book_id):
    conn = connect_db()
    cur = conn.cursor()
    try:
        cur.execute("""
        INSERT INTO favourites (user_id, book_id, added_date)
        VALUES (?, ?, ?)
        """, (user_id, book_id, date.today().isoformat()))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        conn.close()
        return False


def get_favourites(user_id):
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT b.title, b.author, f.added_date
        FROM favourites f
        JOIN books b ON f.book_id = b.id
        WHERE f.user_id = ?
        ORDER BY f.added_date DESC
    """, (user_id,))
    rows = cur.fetchall()
    conn.close()
    return [{"title": r[0], "author": r[1], "added_date": r[2]} for r in rows]


def get_user_borrowing_stats(user_id):
    """Get borrowing statistics for smart tips"""
    conn = connect_db()
    cur = conn.cursor()
    
    # Total books borrowed
    cur.execute("SELECT COUNT(*) FROM loans WHERE user_id = ?", (user_id,))
    total_borrowed = cur.fetchone()[0] or 0
    
    # Books returned on time
    cur.execute("""
        SELECT COUNT(*) FROM loans 
        WHERE user_id = ? AND returned = 1 
        AND return_date >= issue_date
    """, (user_id,))
    on_time_returns = cur.fetchone()[0] or 0
    
    # Overdue books
    cur.execute("""
        SELECT COUNT(*) FROM loans 
        WHERE user_id = ? AND returned = 0 
        AND return_date < date('now')
    """, (user_id,))
    overdue = cur.fetchone()[0] or 0
    
    # Favorite category
    cur.execute("""
        SELECT b.category, COUNT(*) as count
        FROM loans l
        JOIN books b ON l.book_id = b.id
        WHERE l.user_id = ?
        GROUP BY b.category
        ORDER BY count DESC
        LIMIT 1
    """, (user_id,))
    fav_cat = cur.fetchone()
    favorite_category = fav_cat[0] if fav_cat else "No data yet"
    
    conn.close()
    
    return {
        "total_borrowed": total_borrowed,
        "on_time_returns": on_time_returns,
        "overdue": overdue,
        "favorite_category": favorite_category
    }


print('Database storage successful')