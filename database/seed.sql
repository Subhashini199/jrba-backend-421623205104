
PRAGMA foreign_keys = ON;

INSERT INTO books (title, author, genre, published_year, available_copies)
VALUES
('The Alchemist', 'Paulo Coelho', 'Fiction', 1988, 5),
('Wings of Fire', 'A.P.J. Abdul Kalam', 'Autobiography', 1999, 4),
('Atomic Habits', 'James Clear', 'Self Help', 2018, 6),
('The Guide', 'R.K. Narayan', 'Fiction', 1958, 3),
('Ponniyin Selvan', 'Kalki Krishnamurthy', 'Historical Fiction', 1950, 2),
('Rich Dad Poor Dad', 'Robert Kiyosaki', 'Finance', 1997, 5),
('Ikigai', 'Hector Garcia', 'Self Help', 2016, 4),
('1984', 'George Orwell', 'Dystopian', 1949, 3),
('Harry Potter', 'J.K. Rowling', 'Fantasy', 1997, 7),
('The Discovery of India', 'Jawaharlal Nehru', 'History', 1946, 2);

INSERT INTO members (name, email, joined_date)
VALUES
('Arun Kumar', 'arun@example.com', '2026-01-10'),
('Priya Devi', 'priya@example.com', '2026-01-15'),
('Karthik Raj', 'karthik@example.com', '2026-02-01'),
('Divya Sri', 'divya@example.com', '2026-02-10'),
('Rahul Kumar', 'rahul@example.com', '2026-03-05');

INSERT INTO loans (book_id, member_id, borrowed_on, due_on, returned_on, fine)
VALUES
(1, 1, '2026-03-01', '2026-03-15', '2026-03-10', 0),
(2, 2, '2026-03-02', '2026-03-16', NULL, 0),
(3, 3, '2026-03-03', '2026-03-17', '2026-03-12', 0),
(4, 4, '2026-03-04', '2026-03-18', NULL, 0),
(5, 5, '2026-03-05', '2026-03-19', '2026-03-15', 0),
(6, 1, '2026-03-06', '2026-03-20', NULL, 0),
(7, 2, '2026-03-07', '2026-03-21', '2026-03-17', 0),
(8, 3, '2026-03-08', '2026-03-22', NULL, 0);

