from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from decimal import Decimal
from datetime import date, timedelta

from .models import Customer, Loan
from .serializers import (
    CustomerRegistrationSerializer,
    CustomerRegistrationResponseSerializer,
    LoanEligibilitySerializer,
    LoanEligibilityResponseSerializer,
    CreateLoanSerializer,
    CreateLoanResponseSerializer,
    LoanDetailSerializer,
    LoanListItemSerializer
)
from .utils import check_loan_eligibility, calculate_monthly_installment


class RegisterCustomerView(APIView):
    def post(self, request):
        serializer = CustomerRegistrationSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        customer = serializer.save()
        
        response_data = {
            'customer_id': customer.customer_id,
            'name': f"{customer.first_name} {customer.last_name}",
            'age': customer.age,
            'monthly_income': int(customer.monthly_salary),
            'approved_limit': int(customer.approved_limit),
            'phone_number': customer.phone_number
        }
        
        response_serializer = CustomerRegistrationResponseSerializer(data=response_data)
        if response_serializer.is_valid():
            return Response(response_serializer.data, status=status.HTTP_201_CREATED)
        
        return Response(response_serializer.errors, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class CheckEligibilityView(APIView):
    def post(self, request):
        serializer = LoanEligibilitySerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        customer_id = serializer.validated_data['customer_id']
        loan_amount = serializer.validated_data['loan_amount']
        interest_rate = serializer.validated_data['interest_rate']
        tenure = serializer.validated_data['tenure']
        
        # Check eligibility
        eligibility_result = check_loan_eligibility(
            customer_id, loan_amount, interest_rate, tenure
        )
        
        response_data = {
            'customer_id': customer_id,
            'approval': eligibility_result['approval'],
            'interest_rate': interest_rate,
            'corrected_interest_rate': eligibility_result['corrected_interest_rate'],
            'tenure': tenure,
            'monthly_installment': eligibility_result['monthly_installment']
        }
        
        response_serializer = LoanEligibilityResponseSerializer(data=response_data)
        if response_serializer.is_valid():
            return Response(response_serializer.data, status=status.HTTP_200_OK)
        
        return Response(response_serializer.errors, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class CreateLoanView(APIView):
    def post(self, request):
        serializer = CreateLoanSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        customer_id = serializer.validated_data['customer_id']
        loan_amount = serializer.validated_data['loan_amount']
        interest_rate = serializer.validated_data['interest_rate']
        tenure = serializer.validated_data['tenure']
        
        eligibility_result = check_loan_eligibility(
            customer_id, loan_amount, interest_rate, tenure
        )
        
        if not eligibility_result['approval']:
            response_data = {
                'loan_id': None,
                'customer_id': customer_id,
                'loan_approved': False,
                'message': eligibility_result['message'],
                'monthly_installment': eligibility_result['monthly_installment']
            }
            
            response_serializer = CreateLoanResponseSerializer(data=response_data)
            if response_serializer.is_valid():
                return Response(response_serializer.data, status=status.HTTP_200_OK)
            
            return Response(response_serializer.errors, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        try:
            customer = Customer.objects.get(customer_id=customer_id)
            
            corrected_rate = eligibility_result['corrected_interest_rate']
            monthly_installment = eligibility_result['monthly_installment']
            
            start_date = date.today()
            end_date = start_date + timedelta(days=30 * tenure)
            
            loan = Loan.objects.create(
                customer=customer,
                loan_amount=loan_amount,
                tenure=tenure,
                interest_rate=corrected_rate,
                monthly_repayment=monthly_installment,
                emis_paid_on_time=0,
                start_date=start_date,
                end_date=end_date
            )
            
            customer.current_debt += (monthly_installment * tenure)
            customer.save()
            
            response_data = {
                'loan_id': loan.loan_id,
                'customer_id': customer_id,
                'loan_approved': True,
                'message': 'Loan approved successfully',
                'monthly_installment': monthly_installment
            }
            
            response_serializer = CreateLoanResponseSerializer(data=response_data)
            if response_serializer.is_valid():
                return Response(response_serializer.data, status=status.HTTP_201_CREATED)
            
            return Response(response_serializer.errors, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
        except Customer.DoesNotExist:
            return Response(
                {'error': 'Customer not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ViewLoanView(APIView):
    def get(self, request, loan_id):
        loan = get_object_or_404(Loan, loan_id=loan_id)
        
        customer_data = {
            'id': loan.customer.customer_id,
            'first_name': loan.customer.first_name,
            'last_name': loan.customer.last_name,
            'phone_number': loan.customer.phone_number,
            'age': loan.customer.age
        }
        
        response_data = {
            'loan_id': loan.loan_id,
            'customer': customer_data,
            'loan_amount': loan.loan_amount,
            'interest_rate': loan.interest_rate,
            'monthly_installment': loan.monthly_repayment,
            'tenure': loan.tenure
        }
        
        return Response(response_data, status=status.HTTP_200_OK)


class ViewCustomerLoansView(APIView):
    def get(self, request, customer_id):
        customer = get_object_or_404(Customer, customer_id=customer_id)
        
        loans = Loan.objects.filter(customer=customer)
        
        serializer = LoanListItemSerializer(loans, many=True)
        
        return Response(serializer.data, status=status.HTTP_200_OK)
