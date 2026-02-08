Family Monthly Expenses Tracker
A Python-based personal finance tool for planning monthly expenses with realistic credit card logic, data normalization, and funding obligation tracking.
This project focuses on business rules, data validation, and real-life financial behavior, rather than UI or framework complexity.




Overview
The program helps plan monthly expenses for an individual or a family by:
* tracking Debit and Credit payments,
* managing multiple credit cards with limits and available credit,
* calculating required funding (top-ups) for credit card expenses,
* preventing unclassified transactions,
* validating and normalizing user input,
* exporting results to a structured PDF report.
The project was developed using AI-assisted coding, with full ownership of requirements, logic design, testing, and refinements.






Key Features
1. Profile-based planning
* User defines whose expenses are being tracked (e.g. Veronika, Vadim, Family).
* Profile name is reflected in report titles and filenames.


2. Flexible date handling
* User selects year and month at the start.
* Supports leap years and correct day validation.
* Early payment date is automatically calculated as 4 days before the actual payment date.


3. Expense normalization and validation
* Expense names are normalized (brands, services, personal names).
* Matching is case-insensitive and keyword-based.
* Duplicate detection prevents accidental double entries.
* Expenses are always classified as Debit or Credit — no “Other” category.
4. Credit card setup (before expenses)
* User can add multiple credit cards.
* Each card includes:
   * card name
   * card owner
   * credit limit
   * available credit at the start of the month
* A summary table is shown immediately to validate input correctness.


5. Credit expenses with funding logic (core feature)
* Credit expenses are not blocked if available credit is insufficient.
* Instead, the program:
   * calculates how much needs to be funded (top-up) before the payment date,
   * tracks funding obligations per card,
   * updates projected available credit.
* Cards are treated as unique by (card name + card owner).
This reflects real-life behavior where credit payments create future cash obligations.


6. User-friendly correction commands
* 0000 or delete
→ step back to the previous field and re-enter it.
* 1111 or delete <expense details>
→ delete a specific expense with confirmation.


7. Output and reporting
   * Final expense table is sorted by date.
   * Credit Card Funding Summary shows:
   * card owner
   * card name
   * credit limit
   * starting available credit
   * total credit charges
   * total required funding
   * ending available credit
   * Results are exported to a PDF report.


Design Philosophy
   * Focus on correctness over UI
   * Explicit business rules instead of implicit assumptions
   * No hidden or ambiguous states
   * Realistic financial modeling:
   * credit ≠ free money
   * expenses can create future obligations


Tech Stack
   * Python
   * Standard library (no heavy frameworks)
   * PDF generation for reporting
   * AI-assisted development (requirements-driven)


What this project demonstrates
   * Business logic design
   * Data normalization and validation
   * Rule-based classification
   * Edge case handling
   * Financial modeling thinking
   * Product-oriented problem solving
This project is not about advanced algorithms or frameworks.
It is about turning real-world requirements into deterministic, testable logic.


Limitations / Future Improvements
   * No GUI (CLI-based interaction)
   * No persistence between sessions
   * No interest or minimum payment calculations
   * Credit card payments are modeled as full funding (no partial payments)
These limitations are intentional to keep the scope focused and the logic clear.


Author Notes
This project was completed as a finished version and intentionally frozen to avoid feature creep.
It represents a Junior level Python project with strong emphasis on business logic and system design, suitable for a portfolio.