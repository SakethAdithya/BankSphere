BankSphere — Banking Management System
BankSphere is an educational full-stack banking simulation built with Django and MySQL as part of a Python Full Stack internship. It provides customer authentication, account management, simulated financial transactions, loan management, fixed deposits, reports, and a read-only REST API.

Live demo: BankSphere on Railway

Internship task: TODO — replace with the exact task page URL before submission.
Educational project only. All accounts, funds, transactions and KYC records are simulated. Do not enter real financial or identity information. This application is not a production banking service.

Features
Module	Functionality
Authentication	Customer registration, login, logout; staff administration
Dashboard	Account statistics, recent transactions and Chart.js visualizations
Accounts	Account creation, balances, account details and status management
Transactions	Simulated deposits, withdrawals, fund transfers and transaction history
Beneficiaries	Add, view and remove transfer beneficiaries
Loans	Loan applications, EMI calculation, approval, disbursement and repayments
Fixed deposits	Deposit creation, simple interest and maturity calculation, redemption
Statements	Filtered transaction history, printable statements, CSV, PDF and Excel exports
REST API	Authenticated, customer-scoped read-only financial and profile endpoints
Administration	Customer records, KYC status and banking model management
Technology Stack
- Backend: Python, Django, Django REST Framework
- Database: MySQL, Django ORM, mysqlclient
- Frontend: HTML5, CSS3, Bootstrap 5, JavaScript, Chart.js
- Reports: ReportLab, OpenPyXL, CSV
- Deployment: Railway, Docker, Gunicorn, WhiteNoise
- Development tools: VS Code, Git, GitHub, MySQL Workbench
Architecture
```mermaid
flowchart TD
    U[Customer or staff browser] -->|HTTPS| D[Django application]
    D --> V[Views and forms]
    D --> A[Read-only REST API]
    V --> S[Banking service layer]
    S --> O[Django ORM]
    A --> O
    O --> M[(MySQL database)]
    V --> T[Templates and reports]
```
Database Models
Model	Purpose
Customer	User profile and KYC status
Account	Bank account details, type, balance and status
Transaction	Transaction ledger, reference and balance after operation
Loan	Loan principal, interest, tenure, EMI and application status
LoanPayment	Repayment schedule and paid status
FixedDeposit	Investment amount, rate, tenure and maturity
Beneficiary	Customer's saved recipient accounts
Branch	Branch contact and administrative details
A customer is linked to a Django user and may own multiple accounts. Each account can have transactions, and each loan can have payments.
Local Setup
Prerequisites
- Python 3.13 (the version used in this project; use a version compatible with requirements.txt)
- MySQL 8.x server
- Git and VS Code
1. Clone the repository and create a virtual environment
Replace the repository placeholder with the actual GitHub clone URL.
git clone YOUR_GITHUB_REPOSITORY_URL banking_system
cd banking_system
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
2. Prepare MySQL
For a fresh local installation, run the following as a MySQL administrator. Choose a unique password rather than using the placeholder.
CREATE DATABASE IF NOT EXISTS banking_db CHARACTER SET utf8mb4;
CREATE USER IF NOT EXISTS 'banking_user'@'localhost'
IDENTIFIED BY 'REPLACE_WITH_LOCAL_DB_PASSWORD';
GRANT ALL PRIVILEGES ON banking_db.* TO 'banking_user'@'localhost';
3. Set environment variables
Create a local .env from .env.example (do not overwrite an existing configuration).
SECRET_KEY=REPLACE_WITH_GENERATED_SECRET
DEBUG=True
DB_NAME=banking_db
DB_USER=banking_user
DB_PASSWORD=REPLACE_WITH_LOCAL_DB_PASSWORD
DB_HOST=localhost
DB_PORT=3306
Generate a new secret key:
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
Keep .env outside Git. Never publish passwords, secret keys, private SSH keys or real customer data.
4. Migrate and run
python manage.py migrate
python manage.py createsuperuser
python manage.py check
python manage.py runserver
Open http://127.0.0.1:8000/ for the customer website and http://127.0.0.1:8000/admin/ for administration.

Register fictional customers and use the admin portal to verify their KYC status before testing account operations.
REST API
Log in through the website first. The following endpoints are read-only and return records belonging to the authenticated customer.
Method	Endpoint	Description
GET	/api/	API index
GET	/api/profile/	Customer profile
GET	/api/accounts/	Bank accounts
GET	/api/transactions/	Transactions
GET	/api/loans/	Loans
GET	/api/loan-payments/	Scheduled loan payments
GET	/api/fixed-deposits/	Fixed deposits
GET	/api/beneficiaries/	Beneficiary accounts
The business operations remain in the authenticated website and validated service layer.
Security and Testing
Implemented controls include Django password hashing, session authentication, CSRF protection, ownership-filtered API queries, private API cache headers, transaction validation and atomic balance updates. Production uses separate settings, HTTPS, secure cookies and environment-based secrets.

To run the 16 banking and API test cases, first grant the application user access to the separate local test database using a MySQL administrator:
GRANT ALL PRIVILEGES ON test_banking_db.* TO 'banking_user'@'localhost';
Run:
python manage.py test accounts.test_api -v 2
python manage.py check
Test coverage includes customer authentication, ownership isolation, read-only API protection, deposits, withdrawals, insufficient funds, transfers, CSRF and caching controls.

Final test evidence: record the actual pass/fail result after running the suite. The test database is separate from the local application database.
Project Structure
banking_system/
├── accounts/
│   ├── migrations/
│   ├── static/accounts/
│   ├── templates/accounts/
│   ├── management/commands/
│   ├── models.py
│   ├── admin.py
│   ├── forms.py
│   ├── views.py
│   ├── urls.py
│   ├── services.py
│   ├── loan_services.py
│   ├── fd_services.py
│   ├── statement_services.py
│   ├── report_services.py
│   ├── api_permissions.py
│   ├── api_serializers.py
│   ├── api_views.py
│   ├── api_urls.py
│   └── test_api.py
├── banking/
│   ├── settings.py
│   ├── production.py
│   ├── urls.py
│   └── wsgi.py
├── .env.example
├── .gitignore
├── .dockerignore
├── Dockerfile
├── manage.py
└── requirements.txt
Deployment
BankSphere is deployed on Railway using a Dockerfile and a private MySQL service. Gunicorn runs Django and WhiteNoise serves collected static files. The deployment uses a separate production settings module and a generated HTTPS domain.

Environment variables are configured in Railway rather than committed to GitHub. The cloud database is independent of the local database. Free hosting is subject to the provider's limits and availability.
Screenshots and Demo
Add a sanitized screenshot gallery in docs/screenshots/ and link the recorded demonstration here before submission. Suggested screenshots:
- Login and registration
- Customer dashboard
- Accounts and account details
- Transfer form and transfer confirmation
- Transaction history and reports
- Loan management
- Fixed deposits
- Django admin and REST API
Demo video: TODO — insert the published video link.
Limitations and Future Scope
This is an educational demonstration, not a regulated banking product. Deposits and withdrawals do not integrate with real payment networks. The REST API is read-only. Future work could include scheduled interest posting, recurring-deposit maturity workflows, transaction idempotency keys, rate limiting, stronger audit trails, automated backups and expanded integration tests.
Author
Raj Saketh Adithya Rao
Python Full Stack Internship Project
