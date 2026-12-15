
# BUGS.md

## Loan Logic Bugs and Fixes

| # | Function | What goes wrong | Cause in code | Fix | How I found it |
|---|---|---|---|---|---|
| 1 | due_date() | Due date is one day early. | Used LOAN_DAYS - 1. | Added the full 14 days. | Tested due date with a sample borrowing date. |
| 2 | days_late() | Late days are calculated incorrectly. | Date subtraction was reversed. | Subtracted due date from return date. | Tested early and late returns. |
| 3 | calculate_fine() | Fine may exceed ₹100. | Compared late days instead of fine amount. | Applied the maximum fine limit of ₹100. | Tested a long overdue period. |
| 4 | can_borrow() | Member can borrow more than 3 books. | Used <= instead of <. | Allowed borrowing only when active loans are below 3. | Tested with 2 and 3 active loans. |
| 5 | is_overdue() | Overdue check causes incorrect date comparison. | Compared a date object with a string. | Converted both values into date objects. | Tested overdue and due-date conditions. |
| 6 | member_summary() | Total fine is not calculated correctly. | Read the wrong dictionary key, "fines". | Changed the key to "fine". | Tested member summary with sample loan data. |
