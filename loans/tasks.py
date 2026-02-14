from celery import shared_task
from django.apps import apps
import pandas as pd
from datetime import datetime
from decimal import Decimal
import os


@shared_task
def ingest_customer_data(csv_path):
    Customer = apps.get_model('loans', 'Customer')
    
    try:
        # Read CSV file
        df = pd.read_csv(csv_path)
        
        customers_to_create = []
        for _, row in df.iterrows():
            customers_to_create.append(Customer(
                customer_id=int(row['Customer ID']),
                first_name=str(row['First Name']),
                last_name=str(row['Last Name']),
                age=int(row['Age']),
                phone_number=str(row['Phone Number']),
                monthly_salary=Decimal(str(row['Monthly Salary'])),
                approved_limit=Decimal(str(row['Approved Limit'])),
                current_debt=Decimal('0')
            ))
        
        Customer.objects.bulk_create(customers_to_create, ignore_conflicts=True)
        
        return f"Successfully ingested {len(customers_to_create)} customers"
    except Exception as e:
        return f"Error ingesting customer data: {str(e)}"


@shared_task
def ingest_loan_data(csv_path):
    Loan = apps.get_model('loans', 'Loan')
    Customer = apps.get_model('loans', 'Customer')
    
    try:
        # Read CSV file
        df = pd.read_csv(csv_path)
        
        loans_to_create = []
        for _, row in df.iterrows():
            try:
                customer = Customer.objects.get(customer_id=int(row['Customer ID']))
                
                start_date = pd.to_datetime(row['Date of Approval']).date()
                end_date = pd.to_datetime(row['End Date']).date()
                
                loans_to_create.append(Loan(
                    loan_id=int(row['Loan ID']),
                    customer=customer,
                    loan_amount=Decimal(str(row['Loan Amount'])),
                    tenure=int(row['Tenure']),
                    interest_rate=Decimal(str(row['Interest Rate'])),
                    monthly_repayment=Decimal(str(row['Monthly payment'])),
                    emis_paid_on_time=int(row['EMIs paid on Time']),
                    start_date=start_date,
                    end_date=end_date
                ))
            except Customer.DoesNotExist:
                continue
        
        Loan.objects.bulk_create(loans_to_create, ignore_conflicts=True)
        
        update_current_debt()
        
        return f"Successfully ingested {len(loans_to_create)} loans"
    except Exception as e:
        return f"Error ingesting loan data: {str(e)}"


def update_current_debt():
    Customer = apps.get_model('loans', 'Customer')
    Loan = apps.get_model('loans', 'Loan')
    
    from django.db.models import Sum, Q
    from datetime import date
    
    customers = Customer.objects.all()
    for customer in customers:
        active_loans = Loan.objects.filter(
            customer=customer,
            end_date__gte=date.today()
        )
        
        total_debt = Decimal('0')
        for loan in active_loans:
            emis_left = loan.repayments_left
            outstanding = loan.monthly_repayment * emis_left
            total_debt += outstanding
        
        customer.current_debt = total_debt
        customer.save(update_fields=['current_debt'])
