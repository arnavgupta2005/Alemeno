from decimal import Decimal
from datetime import date, datetime
from django.db.models import Sum, Q, Count
from .models import Customer, Loan


class CreditScoreCalculator:
    def __init__(self, customer):
        self.customer = customer
        self.credit_score = 0
        
    def calculate(self):
        if self.customer.current_debt > self.customer.approved_limit:
            return 0
        
        all_loans = Loan.objects.filter(customer=self.customer)
        
        if not all_loans.exists():
            return 50
        
        score_payment_history = self._calculate_payment_history_score(all_loans)
        
        score_loan_count = self._calculate_loan_count_score(all_loans)
        
        score_current_year = self._calculate_current_year_activity_score(all_loans)
        
        score_loan_volume = self._calculate_loan_volume_score(all_loans)
        
        self.credit_score = min(100, 
            score_payment_history + 
            score_loan_count + 
            score_current_year + 
            score_loan_volume
        )
        
        return self.credit_score
    
    def _calculate_payment_history_score(self, loans):
        total_emis = 0
        emis_on_time = 0
        
        for loan in loans:
            total_emis += loan.tenure
            emis_on_time += loan.emis_paid_on_time
        
        if total_emis == 0:
            return 20
        
        payment_ratio = emis_on_time / total_emis
        return int(payment_ratio * 40)
    
    def _calculate_loan_count_score(self, loans):
        loan_count = loans.count()
        
        if loan_count == 0:
            return 10
        elif 2 <= loan_count <= 5:
            return 20
        elif loan_count == 1:
            return 15
        elif 6 <= loan_count <= 10:
            return 15
        else:
            return 10
    
    def _calculate_current_year_activity_score(self, loans):
        current_year = date.today().year
        
        current_year_loans = loans.filter(
            Q(start_date__year=current_year) | Q(end_date__year__gte=current_year)
        )
        
        count = current_year_loans.count()
        
        if count == 0:
            return 5
        elif count <= 2:
            return 20
        elif count <= 4:
            return 15
        else:
            return 10
    
    def _calculate_loan_volume_score(self, loans):
        total_loan_amount = loans.aggregate(Sum('loan_amount'))['loan_amount__sum'] or Decimal('0')
        
        if self.customer.approved_limit == 0:
            return 10
        
        volume_ratio = float(total_loan_amount / self.customer.approved_limit)
        
        if volume_ratio < 0.5:
            return 20
        elif volume_ratio < 1.0:
            return 15
        elif volume_ratio < 2.0:
            return 10
        else:
            return 5


def calculate_monthly_installment(loan_amount, interest_rate, tenure):
    if tenure == 0:
        return Decimal('0')
    
    principal = Decimal(str(loan_amount))
    monthly_rate = Decimal(str(interest_rate)) / Decimal('12') / Decimal('100')
    n = Decimal(str(tenure))
    
    if monthly_rate == 0:
        return principal / n
    
    power_factor = (Decimal('1') + monthly_rate) ** n
    
    emi = (principal * monthly_rate * power_factor) / (power_factor - Decimal('1'))
    
    return emi.quantize(Decimal('0.01'))


def check_loan_eligibility(customer_id, loan_amount, interest_rate, tenure):
    try:
        customer = Customer.objects.get(customer_id=customer_id)
    except Customer.DoesNotExist:
        return {
            'approval': False,
            'corrected_interest_rate': interest_rate,
            'monthly_installment': Decimal('0'),
            'message': 'Customer not found'
        }
    
    calculator = CreditScoreCalculator(customer)
    credit_score = calculator.calculate()
    
    if credit_score > 50:
        min_interest_rate = Decimal('0')
        can_approve = True
    elif credit_score > 30:
        min_interest_rate = Decimal('12')
        can_approve = True
    elif credit_score > 10:
        min_interest_rate = Decimal('16')
        can_approve = True
    else:
        min_interest_rate = Decimal('100')
        can_approve = False
    
    corrected_rate = max(Decimal(str(interest_rate)), min_interest_rate)
    
    active_loans = Loan.objects.filter(
        customer=customer,
        end_date__gte=date.today()
    )
    
    total_current_emi = sum([loan.monthly_repayment for loan in active_loans])
    proposed_emi = calculate_monthly_installment(loan_amount, corrected_rate, tenure)
    total_emi_with_new_loan = total_current_emi + proposed_emi
    
    max_allowed_emi = customer.monthly_salary * Decimal('0.5')
    
    if total_emi_with_new_loan > max_allowed_emi:
        return {
            'approval': False,
            'corrected_interest_rate': corrected_rate,
            'monthly_installment': proposed_emi,
            'message': 'Sum of all EMIs exceeds 50% of monthly salary'
        }
    
    if not can_approve:
        return {
            'approval': False,
            'corrected_interest_rate': corrected_rate,
            'monthly_installment': proposed_emi,
            'message': f'Credit score too low: {credit_score}'
        }
    
    return {
        'approval': True,
        'corrected_interest_rate': corrected_rate,
        'monthly_installment': proposed_emi,
        'message': 'Loan approved'
    }
