from django.core.management.base import BaseCommand
from loans.tasks import ingest_customer_data, ingest_loan_data
import os


class Command(BaseCommand):
    def handle(self, *args, **options):
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
        
        customer_csv = os.path.join(base_dir, 'customer_data.csv')
        loan_csv = os.path.join(base_dir, 'loan_data.csv')
        
        self.stdout.write('Starting data ingestion...')
        
        customer_task = ingest_customer_data.delay(customer_csv)
        self.stdout.write(f'Customer data ingestion task started: {customer_task.id}')
        
        customer_result = customer_task.get()
        self.stdout.write(self.style.SUCCESS(customer_result))
        
        loan_task = ingest_loan_data.delay(loan_csv)
        self.stdout.write(f'Loan data ingestion task started: {loan_task.id}')
        
        loan_result = loan_task.get()
        self.stdout.write(self.style.SUCCESS(loan_result))
        
        self.stdout.write(self.style.SUCCESS('Data ingestion completed!'))
