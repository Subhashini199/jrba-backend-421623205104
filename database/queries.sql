
-- Q1: Display all books
SELECT * FROM books;

-- Q2: Display books with available copies
SELECT *
FROM books
WHERE available_copies > 0;

-- Q3: Display all members
SELECT * FROM members;

-- Q4: Display all active loans (not yet returned)
SELECT *
FROM loans
WHERE return_date IS NULL;

-- Q5: Display loan details with book and member names
SELECT
    loans.id AS loan_id,
    books.title AS book_title,
    members.name AS member_name,
    loans.loan_date,
    loans.return_date
FROM loans
JOIN books ON loans.book_id = books.id
JOIN members ON loans.member_id = members.id;

-- Q6: Count the number of loans for each book
SELECT
    books.title,
    COUNT(loans.id) AS total_loans
FROM books
LEFT JOIN loans ON books.id = loans.book_id
GROUP BY books.id, books.title;
