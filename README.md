# Credit Approval System

A Django-based credit approval system that evaluates loan eligibility based on historical data and customer creditworthiness.

## Features

- Customer registration with automatic credit limit calculation
- Loan eligibility checking based on credit score
- Loan creation and management
- Background data ingestion using Celery
- RESTful API endpoints
- Dockerized application with PostgreSQL and Redis

## Tech Stack

- **Backend**: Django 4+ with Django Rest Framework
- **Database**: PostgreSQL
- **Task Queue**: Celery with Redis
- **Containerization**: Docker & Docker Compose

## Prerequisites

- Docker
- Docker Compose

## Installation & Setup

1. Clone the repository:
```bash
git clone <your-repo-url>
cd alemno
```

2. Build and start the containers:
```bash
docker-compose up --build
```

3. The application will be available at `http://localhost:8000`

4. To ingest the CSV data (run this after the containers are up):
```bash
docker-compose exec web python manage.py ingest_data
```

## API Endpoints

### 1. Register Customer
**POST** `/register`

Register a new customer with automatic approved limit calculation.

**Request Body:**
```json
{
  "first_name": "John",
  "last_name": "Doe",
  "age": 30,
  "monthly_income": 50000,
  "phone_number": "9876543210"
}
```

**Response:**
```json
{
  "customer_id": 1,
  "name": "John Doe",
  "age": 30,
  "monthly_income": 50000,
  "approved_limit": 1800000,
  "phone_number": "9876543210"
}
```

### 2. Check Loan Eligibility
**POST** `/check-eligibility`

Check if a customer is eligible for a loan based on their credit score.

**Request Body:**
```json
{
  "customer_id": 1,
  "loan_amount": 500000,
  "interest_rate": 10.5,
  "tenure": 24
}
```

**Response:**
```json
{
  "customer_id": 1,
  "approval": true,
  "interest_rate": 10.5,
  "corrected_interest_rate": 10.5,
  "tenure": 24,
  "monthly_installment": 23456.78
}
```

### 3. Create Loan
**POST** `/create-loan`

Process and create a new loan if the customer is eligible.

**Request Body:**
```json
{
  "customer_id": 1,
  "loan_amount": 500000,
  "interest_rate": 10.5,
  "tenure": 24
}
```

**Response:**
```json
{
  "loan_id": 1,
  "customer_id": 1,
  "loan_approved": true,
  "message": "Loan approved successfully",
  "monthly_installment": 23456.78
}
```

### 4. View Loan Details
**GET** `/view-loan/<loan_id>`

Get detailed information about a specific loan.

**Response:**
```json
{
  "loan_id": 1,
  "customer": {
    "id": 1,
    "first_name": "John",
    "last_name": "Doe",
    "phone_number": "9876543210",
    "age": 30
  },
  "loan_amount": 500000,
  "interest_rate": 10.5,
  "monthly_installment": 23456.78,
  "tenure": 24
}
```

### 5. View Customer Loans
**GET** `/view-loans/<customer_id>`

Get all loans for a specific customer.

**Response:**
```json
[
  {
    "loan_id": 1,
    "loan_amount": 500000,
    "interest_rate": 10.5,
    "monthly_installment": 23456.78,
    "repayments_left": 18
  }
]
```

## Credit Score Calculation

The system calculates credit scores (0-100) based on:

1. **Past Loans Paid on Time** (40 points): Ratio of EMIs paid on time
2. **Number of Loans** (20 points): Optimal range is 2-5 loans
3. **Loan Activity in Current Year** (20 points): Recent loan activity
4. **Loan Approved Volume** (20 points): Total loan amount vs approved limit

### Loan Approval Rules

- Credit score > 50: Approve loan
- 30 < Credit score ≤ 50: Approve with interest rate > 12%
- 10 < Credit score ≤ 30: Approve with interest rate > 16%
- Credit score ≤ 10: Don't approve
- Sum of all EMIs > 50% of monthly salary: Don't approve
- Current debt > approved limit: Credit score = 0

## Project Structure

```
alemno/
├── credit_system/          # Django project settings
│   ├── settings.py
│   ├── urls.py
│   ├── celery.py
│   └── ...
├── loans/                  # Main application
│   ├── models.py          # Customer and Loan models
│   ├── views.py           # API views
│   ├── serializers.py     # DRF serializers
│   ├── utils.py           # Credit score calculation
│   ├── tasks.py           # Celery background tasks
│   ├── urls.py            # URL routing
│   └── management/        # Management commands
│       └── commands/
│           └── ingest_data.py
├── customer_data.csv       # Customer data
├── loan_data.csv          # Loan data
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── manage.py
```

## Development

To run migrations:
```bash
docker-compose exec web python manage.py makemigrations
docker-compose exec web python manage.py migrate
```

To create a superuser:
```bash
docker-compose exec web python manage.py createsuperuser
```

To access Django admin:
Navigate to `http://localhost:8000/admin`

## Testing

The application includes proper error handling and validation for all endpoints.

## Notes

- The approved limit is calculated as: `36 × monthly_salary` (rounded to nearest lakh)
- Monthly installment uses compound interest formula
- Background workers handle CSV data ingestion
- All endpoints return appropriate HTTP status codes and error messages

## License

This project is for internship assessment purposes.
