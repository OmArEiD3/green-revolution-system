import io
import json
import re
from decimal import Decimal
from django.db import transaction
from django.db.models import Sum, Count, Q, Prefetch, Max, F
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from django.core import serializers as django_serializers
from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404
from django.middleware.csrf import get_token
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

from .models import (
    Member, PracticeType, Practice, Payment, Receipt,
    Expense, FinancialTransaction, AuditLog, DeliveryStop, RouteTemplate
)
from .serializers import (
    MemberSerializer, PracticeTypeSerializer, PracticeSerializer,
    PaymentSerializer, ReceiptSerializer, ExpenseSerializer,
    FinancialTransactionSerializer, AuditLogSerializer,
    DeliveryStopSerializer, DeliveryMergedMemberSerializer,
    RouteTemplateSerializer
)
from .services import FinancialService


class AuthViewSet(viewsets.ViewSet):
    permission_classes = [AllowAny]

    @action(detail=False, methods=['get'])
    def csrf(self, request):
        return Response({'csrfToken': get_token(request)})

    @action(detail=False, methods=['post'])
    def login(self, request):
        username = request.data.get('username', '').strip()
        # Do not strip password - keep exact characters entered (spaces, numbers, symbols, etc.)
        password = request.data.get('password', '')

        if not username or password is None or password == '':
            return Response({'success': False, 'error': 'يجب إدخال اسم المستخدم وكلمة المرور'}, status=status.HTTP_400_BAD_REQUEST)

        user = authenticate(request, username=username, password=password)
        if user is not None and user.is_active:
            login(request, user)
            return Response({
                'success': True,
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'first_name': user.first_name or 'المهندس المسؤول',
                    'email': user.email,
                    'is_staff': user.is_staff
                },
                'message': 'تم تسجيل الدخول بنجاح'
            })

        return Response({'success': False, 'error': 'اسم المستخدم أو كلمة المرور غير صحيحة'}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['get'])
    def me(self, request):
        if request.user.is_authenticated:
            return Response({
                'authenticated': True,
                'user': {
                    'id': request.user.id,
                    'username': request.user.username,
                    'first_name': request.user.first_name or 'المهندس المسؤول',
                    'is_staff': request.user.is_staff
                }
            })
        return Response({'authenticated': False})

    @action(detail=False, methods=['post'])
    def logout(self, request):
        logout(request)
        return Response({'success': True, 'message': 'تم تسجيل الخروج بنجاح'})

    @action(detail=False, methods=['get'])
    def list_users(self, request):
        """List system users for quick selection or password management."""
        if not request.user.is_authenticated:
            # Provide public display of active role names for login assistance
            users = User.objects.filter(is_active=True).values('id', 'username', 'first_name')
            return Response({'users': list(users)})
        users = User.objects.filter(is_active=True).values('id', 'username', 'first_name', 'is_staff')
        return Response({'users': list(users)})

    @action(detail=False, methods=['post'])
    def change_password(self, request):
        """Change current user's password with complete freedom (numbers only, letters only, any length)."""
        if not request.user.is_authenticated:
            return Response({'error': 'يجب تسجيل الدخول أولاً لتغيير كلمة المرور'}, status=status.HTTP_401_UNAUTHORIZED)

        new_password = request.data.get('new_password', '')
        if not new_password:
            return Response({'error': 'يرجى إدخال كلمة المرور الجديدة'}, status=status.HTTP_400_BAD_REQUEST)

        user = request.user
        user.set_password(new_password)
        user.save()
        update_session_auth_hash(request, user)

        AuditLog.objects.create(
            user=user,
            action='PASSWORD_CHANGED',
            entity_name='User',
            entity_id=user.id,
            old_values={'username': user.username},
            new_values={'password_updated': True}
        )

        return Response({
            'success': True,
            'message': 'تم تحديث كلمة المرور بنجاح وبدون أي قيود إجبارية'
        })

    @action(detail=False, methods=['post'])
    def update_user_password(self, request):
        """Allow staff/admin to set password for any user account without restrictions."""
        if not request.user.is_authenticated or not request.user.is_staff:
            return Response({'error': 'غير مصرح لك بتعيين كلمات مرور للمستخدمين'}, status=status.HTTP_403_FORBIDDEN)

        user_id = request.data.get('user_id')
        new_password = request.data.get('new_password', '')

        if not user_id or not new_password:
            return Response({'error': 'يرجى تحديد المستخدم وكلمة المرور الجديدة'}, status=status.HTTP_400_BAD_REQUEST)

        target_user = get_object_or_404(User, id=user_id)
        target_user.set_password(new_password)
        target_user.save()

        AuditLog.objects.create(
            user=request.user,
            action='USER_PASSWORD_RESET',
            entity_name='User',
            entity_id=target_user.id,
            old_values={'username': target_user.username},
            new_values={'reset_by': request.user.username}
        )

        return Response({
            'success': True,
            'message': f'تم تعيين كلمة المرور الجديدة للمستخدم "{target_user.username}" بنجاح'
        })



class MemberViewSet(viewsets.ModelViewSet):
    serializer_class = MemberSerializer
    # Search is handled entirely inside get_queryset() below (it already
    # covers name/mobile/national_id/guard info). A DRF SearchFilter backend
    # must NOT also be added here - it would re-filter the queryset using
    # its own narrower field list, silently cancelling out any match that
    # only came from a field it doesn't know about (e.g. guard_name).

    def get_queryset(self):
        qs = Member.objects.filter(is_deleted=False).annotate(
            practices_count=Count('practices', filter=Q(practices__is_deleted=False), distinct=True)
        )
        street = self.request.query_params.get('street')
        is_active = self.request.query_params.get('is_active')
        search_query = self.request.query_params.get('search')
        member_type = self.request.query_params.get('member_type')

        # Default to residential-only for LIST requests, so every existing
        # screen (dashboard, collections, practices, reports, ...) keeps
        # behaving exactly as before and never mixes in commercial entities
        # unless explicitly asked for via ?member_type=COMMERCIAL (or 'ALL').
        # Detail actions (retrieve/update/destroy) must NOT apply this
        # default filter - otherwise fetching or editing a COMMERCIAL member
        # by ID (e.g. to move it back to RESIDENTIAL) would 404, since it
        # wouldn't exist in a residential-only queryset.
        if self.action == 'list':
            if member_type == 'ALL':
                pass
            elif member_type in ('RESIDENTIAL', 'COMMERCIAL'):
                qs = qs.filter(member_type=member_type)
            else:
                qs = qs.filter(member_type='RESIDENTIAL')
        elif member_type in ('RESIDENTIAL', 'COMMERCIAL'):
            # Non-list actions may still filter explicitly if a caller wants to.
            qs = qs.filter(member_type=member_type)

        if street:
            qs = qs.filter(street_number=street)
        if is_active is not None:
            qs = qs.filter(is_active=(is_active.lower() == 'true'))
        if search_query:
            qs = qs.filter(
                Q(full_name__icontains=search_query) |
                Q(mobile_number__icontains=search_query) |
                Q(national_id__icontains=search_query) |
                Q(guard_name__icontains=search_query) |
                Q(guard_mobile__icontains=search_query) |
                Q(guard_mobile_2__icontains=search_query) |
                Q(id__iexact=search_query)
            )
        return qs.order_by('street_number', 'full_name')

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if not instance.can_be_deleted():
            # Soft delete instead
            instance.is_deleted = True
            instance.is_active = False
            instance.save()
            AuditLog.objects.create(
                user=request.user if request.user.is_authenticated else None,
                action='MEMBER_ARCHIVED',
                entity_name='Member',
                entity_id=instance.id,
                old_values={'full_name': instance.full_name, 'is_deleted': False},
                new_values={'is_deleted': True}
            )
            return Response({'message': 'تم أرشفة العضو لحماية السجلات المالية السابقة'}, status=status.HTTP_200_OK)
        
        # Hard delete safe
        AuditLog.objects.create(
            user=request.user if request.user.is_authenticated else None,
            action='MEMBER_DELETED',
            entity_name='Member',
            entity_id=instance.id,
            old_values={'full_name': instance.full_name}
        )
        instance.delete()
        return Response({'message': 'تم حذف العضو بنجاح'}, status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['get'])
    def statement(self, request, pk=None):
        member = self.get_object()
        year = request.query_params.get('year', timezone.now().year)
        month = request.query_params.get('month', timezone.now().month)

        practices = member.practices.filter(is_deleted=False).order_by('-year', '-month')
        if year and month:
            curr_practices = practices.filter(year=year, month=month)
        else:
            curr_practices = practices

        total_req = sum(p.required_amount for p in curr_practices)
        total_paid = sum(p.total_paid for p in curr_practices)
        total_rem = sum(p.remaining_amount for p in curr_practices)
        total_over = sum(p.overpayment_amount for p in curr_practices)

        payments = member.payments.filter(is_voided=False).order_by('-payment_date', '-created_at')
        receipts = member.receipts.all().order_by('-practice__year', '-practice__month')

        return Response({
            'member': MemberSerializer(member).data,
            'period': {'year': year, 'month': month},
            'summary': {
                'total_required': str(total_req),
                'total_paid': str(total_paid),
                'remaining': str(total_rem),
                'overpayment': str(total_over),
                'status': 'FULLY_PAID' if (total_req > 0 and total_paid >= total_req) else 'UNPAID'
            },
            'practices': PracticeSerializer(practices, many=True).data,
            'payments': PaymentSerializer(payments, many=True).data,
            'receipts': ReceiptSerializer(receipts, many=True).data,
        })

    @action(detail=False, methods=['get', 'post'], permission_classes=[AllowAny])
    def zone(self, request):
        """Get or update Green Revolution compound zone polygon coordinates.
        Stored safely in a JSON file without altering existing database records.
        """
        import os
        from django.conf import settings
        zone_file = os.path.join(settings.BASE_DIR, 'media', 'green_revolution_zone.json')

        if request.method == 'POST':
            polygon = request.data.get('polygon', [])
            if not isinstance(polygon, list) or len(polygon) < 3:
                return Response({'error': 'يجب توفير 3 نقاط على الأقل لتحديد الزون'}, status=status.HTTP_400_BAD_REQUEST)
            os.makedirs(os.path.dirname(zone_file), exist_ok=True)
            with open(zone_file, 'w', encoding='utf-8') as f:
                json.dump({'polygon': polygon, 'updated_at': timezone.now().isoformat()}, f, ensure_ascii=False, indent=2)
            return Response({'success': True, 'polygon': polygon})

        # GET
        if os.path.exists(zone_file):
            try:
                with open(zone_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return Response(data)
            except Exception:
                pass

        DEFAULT_ZONE = [
            [30.0610, 30.9720],
            [30.0645, 30.9880],
            [30.0540, 31.0020],
            [30.0390, 30.9950],
            [30.0330, 30.9780],
            [30.0420, 30.9650],
        ]
        return Response({'polygon': DEFAULT_ZONE})


class PracticeTypeViewSet(viewsets.ModelViewSet):
    queryset = PracticeType.objects.filter(is_active=True)
    serializer_class = PracticeTypeSerializer


class PracticeViewSet(viewsets.ModelViewSet):
    serializer_class = PracticeSerializer

    def get_queryset(self):
        qs = Practice.objects.filter(is_deleted=False).select_related('member', 'practice_type', 'receipt').prefetch_related('payments')
        year = self.request.query_params.get('year')
        month = self.request.query_params.get('month')
        member_id = self.request.query_params.get('member_id')
        street = self.request.query_params.get('street')
        search = self.request.query_params.get('search')
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')

        if year:
            qs = qs.filter(year=year)
        if month:
            qs = qs.filter(month=month)
        if member_id:
            qs = qs.filter(member_id=member_id)
        if street:
            qs = qs.filter(member__street_number=street)
        if date_from:
            qs = qs.filter(created_at__date__gte=date_from)
        if date_to:
            qs = qs.filter(created_at__date__lte=date_to)
        if search:
            qs = qs.filter(
                Q(member__full_name__icontains=search) |
                Q(member__mobile_number__icontains=search) |
                Q(member__national_id__icontains=search) |
                Q(member__guard_name__icontains=search) |
                Q(member__guard_mobile__icontains=search) |
                Q(member__guard_mobile_2__icontains=search)
            )
        return qs.order_by('member__street_number', 'member__full_name')

    def perform_create(self, serializer):
        practice = serializer.save()
        FinancialService.ensure_practice_receipt(practice)
        AuditLog.objects.create(
            user=self.request.user if self.request.user.is_authenticated else None,
            action='PRACTICE_CREATED',
            entity_name='Practice',
            entity_id=practice.id,
            new_values={
                'member_id': practice.member_id,
                'practice_type': practice.practice_type.name,
                'year': practice.year,
                'month': practice.month,
                'required_amount': str(practice.required_amount)
            }
        )

    def perform_update(self, serializer):
        old = serializer.instance
        old_values = {
            'required_amount': str(old.required_amount),
            'year': old.year,
            'month': old.month,
            'notes': old.notes,
        }
        practice = serializer.save()
        # Keep the linked receipt's amount in sync with any edited required_amount
        FinancialService.ensure_practice_receipt(practice)
        # Refresh so the response reflects the just-synced receipt amount,
        # not a stale cached copy from before the sync.
        practice.refresh_from_db()
        AuditLog.objects.create(
            user=self.request.user if self.request.user.is_authenticated else None,
            action='PRACTICE_UPDATED',
            entity_name='Practice',
            entity_id=practice.id,
            old_values=old_values,
            new_values={
                'required_amount': str(practice.required_amount),
                'year': practice.year,
                'month': practice.month,
                'notes': practice.notes,
            }
        )

    def destroy(self, request, *args, **kwargs):
        practice = self.get_object()
        if practice.total_paid > 0:
            return Response(
                {'error': 'لا يمكن حذف هذه الممارسة لوجود دفعات مسجلة عليها بالفعل. يرجى إلغاء الدفعات أولاً من شاشة التحصيل ثم إعادة المحاولة.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        practice.is_deleted = True
        practice.save(update_fields=['is_deleted'])
        AuditLog.objects.create(
            user=request.user if request.user.is_authenticated else None,
            action='PRACTICE_DELETED',
            entity_name='Practice',
            entity_id=practice.id,
            old_values={
                'member_id': practice.member_id,
                'required_amount': str(practice.required_amount),
                'year': practice.year,
                'month': practice.month,
            }
        )
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=['post'])
    def bulk_create_month(self, request):
        """
        Quick bulk creation of practice for all active members for a specific month and year.
        """
        year = int(request.data.get('year', timezone.now().year))
        month = int(request.data.get('month', timezone.now().month))
        practice_type_id = request.data.get('practice_type_id')
        required_amount = Decimal(str(request.data.get('required_amount', '560.00')))

        try:
            practice_type = PracticeType.objects.get(id=practice_type_id)
        except (PracticeType.DoesNotExist, ValueError, TypeError):
            return Response(
                {'error': 'يرجى اختيار نوع ممارسة صحيح.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Bulk monthly creation only applies to residential members; commercial
        # entities are managed separately and don't get automatic street practices.
        active_members = Member.objects.filter(
            is_active=True, is_deleted=False, member_type='RESIDENTIAL'
        )

        created_count = 0
        with transaction.atomic():
            for m in active_members:
                practice, created = Practice.objects.get_or_create(
                    member=m,
                    practice_type=practice_type,
                    year=year,
                    month=month,
                    is_deleted=False,
                    defaults={'required_amount': required_amount}
                )
                if created:
                    FinancialService.ensure_practice_receipt(practice)
                    created_count += 1

        return Response({
            'success': True,
            'created_count': created_count,
            'message': f"تم إنشاء {created_count} ممارسة لشهر {month}/{year} بقيمة {required_amount} ج.م"
        })


class PaymentViewSet(viewsets.ModelViewSet):
    serializer_class = PaymentSerializer

    def get_queryset(self):
        qs = Payment.objects.filter(is_voided=False).select_related('member', 'practice', 'practice__practice_type')
        member_id = self.request.query_params.get('member_id')
        practice_id = self.request.query_params.get('practice_id')
        street = self.request.query_params.get('street')
        year = self.request.query_params.get('year')
        month = self.request.query_params.get('month')
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        
        if member_id:
            qs = qs.filter(member_id=member_id)
        if practice_id:
            qs = qs.filter(practice_id=practice_id)
        if street:
            qs = qs.filter(member__street_number=street)
        if year:
            qs = qs.filter(payment_date__year=year)
        if month:
            qs = qs.filter(payment_date__month=month)
        if date_from:
            qs = qs.filter(payment_date__gte=date_from)
        if date_to:
            qs = qs.filter(payment_date__lte=date_to)
            
        return qs.order_by('-payment_date', '-created_at')

    def create(self, request, *args, **kwargs):
        practice_id = request.data.get('practice')
        amount = request.data.get('amount')
        payment_date = request.data.get('payment_date')
        payment_method = request.data.get('payment_method', 'CASH')
        notes = request.data.get('notes', '')

        if not practice_id or not amount:
            return Response({'error': 'يجب تحديد الممارسة والمبلغ'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            payment = FinancialService.record_payment(
                practice_id=practice_id,
                amount=amount,
                payment_date=payment_date,
                payment_method=payment_method,
                notes=notes,
                user=request.user if request.user.is_authenticated else None,
                ip_address=request.META.get('REMOTE_ADDR')
            )
            serializer = self.get_serializer(payment)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def void_payment(self, request, pk=None):
        reason = request.data.get('reason', '').strip()
        if not reason:
            return Response({'error': 'يجب توضيح سبب الإلغاء'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            payment = FinancialService.void_payment(
                payment_id=pk,
                reason=reason,
                user=request.user if request.user.is_authenticated else None,
                ip_address=request.META.get('REMOTE_ADDR')
            )
            return Response({'success': True, 'message': 'تم إلغاء الدفعة وعكس القيد المالي بنجاح'})
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class ReceiptViewSet(viewsets.ModelViewSet):
    serializer_class = ReceiptSerializer

    def get_queryset(self):
        qs = Receipt.objects.select_related('member', 'practice', 'practice__practice_type')
        status_filter = self.request.query_params.get('status')
        year = self.request.query_params.get('year')
        month = self.request.query_params.get('month')
        street = self.request.query_params.get('street')
        search = self.request.query_params.get('search')
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')

        if status_filter:
            qs = qs.filter(status=status_filter)
        if year:
            qs = qs.filter(practice__year=year)
        if month:
            qs = qs.filter(practice__month=month)
        if street:
            qs = qs.filter(member__street_number=street)
        if date_from:
            qs = qs.filter(
                Q(delivery_date__gte=date_from) |
                Q(received_date__gte=date_from) |
                Q(created_at__date__gte=date_from)
            )
        if date_to:
            qs = qs.filter(
                Q(delivery_date__lte=date_to) |
                Q(received_date__lte=date_to) |
                Q(created_at__date__lte=date_to)
            )
        if search:
            qs = qs.filter(
                Q(member__full_name__icontains=search) |
                Q(receipt_number__icontains=search) |
                Q(member__mobile_number__icontains=search) |
                Q(member__guard_name__icontains=search) |
                Q(member__guard_mobile__icontains=search) |
                Q(member__guard_mobile_2__icontains=search)
            )

        return qs.order_by('member__street_number', 'member__full_name')

    @action(detail=True, methods=['post'])
    def mark_delivered(self, request, pk=None):
        receipt = self.get_object()
        receipt.status = 'DELIVERED'
        receipt.delivery_date = timezone.now().date()
        receipt.save()

        # Bidirectional sync: If a delivery stop exists for this member/month, mark it DELIVERED
        matching_stops = DeliveryStop.objects.filter(
            member=receipt.member,
            year=receipt.practice.year,
            month=receipt.practice.month,
            status='PENDING'
        )
        if matching_stops.exists():
            matching_stops.update(
                status='DELIVERED',
                delivered_at=timezone.now(),
                delivered_by=request.user if request.user.is_authenticated else None,
                receipt_synced=True
            )
            renumber_pending_stops(receipt.practice.year, receipt.practice.month)

        AuditLog.objects.create(
            user=request.user if request.user.is_authenticated else None,
            action='RECEIPT_MARKED_DELIVERED',
            entity_name='Receipt',
            entity_id=receipt.id,
            new_values={'status': 'DELIVERED', 'delivery_date': str(receipt.delivery_date)}
        )
        return Response({'success': True, 'message': 'تم تسجيل تسليم الإيصال للعضو ومزامنة خط السير'})

    @action(detail=True, methods=['post'])
    def mark_received(self, request, pk=None):
        receipt = self.get_object()
        receipt.status = 'RECEIVED'
        receipt.received_date = timezone.now().date()
        receipt.save()

        AuditLog.objects.create(
            user=request.user if request.user.is_authenticated else None,
            action='RECEIPT_MARKED_RECEIVED',
            entity_name='Receipt',
            entity_id=receipt.id,
            new_values={'status': 'RECEIVED', 'received_date': str(receipt.received_date)}
        )
        return Response({'success': True, 'message': 'تم تسجيل استلام الإيصال من شركة الكهرباء'})


class ExpenseViewSet(viewsets.ModelViewSet):
    serializer_class = ExpenseSerializer

    def get_queryset(self):
        qs = Expense.objects.filter(is_deleted=False)
        year = self.request.query_params.get('year')
        month = self.request.query_params.get('month')
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        if year:
            qs = qs.filter(expense_date__year=year)
        if month:
            qs = qs.filter(expense_date__month=month)
        if date_from:
            qs = qs.filter(expense_date__gte=date_from)
        if date_to:
            qs = qs.filter(expense_date__lte=date_to)
        return qs.order_by('-expense_date', '-created_at')

    def create(self, request, *args, **kwargs):
        title = request.data.get('title')
        amount = request.data.get('amount')
        expense_date = request.data.get('expense_date')
        payment_method = request.data.get('payment_method', 'CASH')
        description = request.data.get('description', '')
        document_image = request.FILES.get('document_image')

        try:
            expense = FinancialService.record_expense(
                title=title,
                amount=amount,
                expense_date=expense_date,
                payment_method=payment_method,
                description=description,
                document_image=document_image,
                user=request.user if request.user.is_authenticated else None,
                ip_address=request.META.get('REMOTE_ADDR')
            )
            return Response(self.get_serializer(expense).data, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class FinancialTransactionViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = FinancialTransactionSerializer

    def get_queryset(self):
        qs = FinancialTransaction.objects.select_related('member', 'practice', 'payment', 'expense')
        tx_type = self.request.query_params.get('type')
        year = self.request.query_params.get('year')
        month = self.request.query_params.get('month')
        member_id = self.request.query_params.get('member_id')
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')

        if tx_type:
            qs = qs.filter(transaction_type=tx_type)
        if year:
            qs = qs.filter(transaction_date__year=year)
        if month:
            qs = qs.filter(transaction_date__month=month)
        if date_from:
            qs = qs.filter(transaction_date__gte=date_from)
        if date_to:
            qs = qs.filter(transaction_date__lte=date_to)
        if member_id:
            qs = qs.filter(member_id=member_id)

        return qs.order_by('-transaction_date', '-created_at')

    @action(detail=False, methods=['post'])
    def record_manual_overpayment(self, request):
        amount = request.data.get('amount')
        source_name = request.data.get('source_name', '').strip()
        payment_method = request.data.get('payment_method', 'CASH')
        description = request.data.get('description', '')
        transaction_date = request.data.get('transaction_date')

        if not amount or not source_name:
            return Response({'error': 'يجب تحديد المبلغ والجهة أو الشخص الدافع'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            tx = FinancialService.record_manual_overpayment(
                amount=amount,
                source_name=source_name,
                transaction_date=transaction_date,
                payment_method=payment_method,
                description=description,
                user=request.user if request.user.is_authenticated else None,
                ip_address=request.META.get('REMOTE_ADDR')
            )
            return Response(self.get_serializer(tx).data, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.select_related('user').order_by('-created_at')
    serializer_class = AuditLogSerializer


class ReportViewSet(viewsets.ViewSet):
    @action(detail=False, methods=['get'])
    def dashboard(self, request):
        year = int(request.query_params.get('year', timezone.now().year))
        month = int(request.query_params.get('month', timezone.now().month))

        # Residential and Commercial member totals
        total_members = Member.objects.filter(
            is_active=True, is_deleted=False, member_type='RESIDENTIAL'
        ).count()
        total_commercial = Member.objects.filter(
            is_active=True, is_deleted=False, member_type='COMMERCIAL'
        ).count()

        practices = Practice.objects.filter(year=year, month=month, is_deleted=False).prefetch_related('payments')
        total_required = practices.aggregate(total=Sum('required_amount'))['total'] or Decimal('0.00')

        # Real collections and overpayments for this month
        collections = FinancialTransaction.objects.filter(
            transaction_type='PRACTICE_COLLECTION',
            transaction_date__year=year,
            transaction_date__month=month
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')

        overpayments = FinancialTransaction.objects.filter(
            transaction_type='OVERPAYMENT',
            transaction_date__year=year,
            transaction_date__month=month
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')

        expenses = FinancialTransaction.objects.filter(
            transaction_type='EXPENSE',
            transaction_date__year=year,
            transaction_date__month=month
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')

        remaining = max(Decimal('0.00'), total_required - collections)
        net_balance = (collections + overpayments) - expenses

        # Fast in-memory status count using prefetched payments
        fully_paid_count = 0
        unpaid_count = 0

        for p in practices:
            if p.payment_status == 'FULLY_PAID':
                fully_paid_count += 1
            else:
                unpaid_count += 1

        # Receipts status
        receipts = Receipt.objects.filter(practice__year=year, practice__month=month)
        receipts_received = receipts.filter(status='RECEIVED').count()
        receipts_delivered = receipts.filter(status='DELIVERED').count()
        receipts_not_received = receipts.filter(status='NOT_RECEIVED').count()

        return Response({
            'period': {'year': year, 'month': month},
            'members': {
                'total_members': total_members,
                'total_commercial': total_commercial,
            },
            'collections': {
                'total_required': str(total_required),
                'total_paid': str(collections),
                'remaining': str(remaining),
            },
            'payment_status': {
                'fully_paid': fully_paid_count,
                'unpaid': unpaid_count,
            },
            'receipts': {
                'total': receipts.count(),
                'received': receipts_received,
                'delivered': receipts_delivered,
                'not_received': receipts_not_received,
            },
            'financials': {
                'overpayments': str(overpayments),
                'expenses': str(expenses),
                'net_balance': str(net_balance),
            }
        })

    @action(detail=False, methods=['get'])
    def streets(self, request):
        year = int(request.query_params.get('year', timezone.now().year))
        month = int(request.query_params.get('month', timezone.now().month))

        # Query 1: Get residential member counts grouped by street in a single query
        member_counts_qs = (
            Member.objects.filter(is_active=True, is_deleted=False, member_type='RESIDENTIAL')
            .values('street_number')
            .annotate(c=Count('id'))
        )
        member_counts = {item['street_number']: item['c'] for item in member_counts_qs}

        # Query 2: Fetch all practices for the month with prefetched payments in a single query
        practices = (
            Practice.objects.filter(
                member__member_type='RESIDENTIAL',
                year=year,
                month=month,
                is_deleted=False
            )
            .select_related('member')
            .prefetch_related('payments')
        )

        practices_by_street = {s: [] for s in range(1, 21)}
        for p in practices:
            st = p.member.street_number
            if st in practices_by_street:
                practices_by_street[st].append(p)

        streets_data = []
        for s in range(1, 21):
            s_practices = practices_by_street[s]
            req = sum((p.required_amount for p in s_practices), Decimal('0.00'))
            paid = sum((p.total_paid for p in s_practices), Decimal('0.00'))
            rem = sum((p.remaining_amount for p in s_practices), Decimal('0.00'))

            streets_data.append({
                'street_number': s,
                'street_name': f"شارع {s}",
                'members_count': member_counts.get(s, 0),
                'required_amount': str(req),
                'paid_amount': str(paid),
                'remaining_amount': str(rem),
                'practices_count': len(s_practices)
            })

        return Response({'year': year, 'month': month, 'streets': streets_data})

    @action(detail=False, methods=['get'])
    def commercial(self, request):
        """
        Commercial entities report with period filtering, totals, and member breakdown.
        """
        year = request.query_params.get('year')
        month = request.query_params.get('month')
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')
        search = request.query_params.get('search', '').strip()

        # Query commercial practices
        qs = Practice.objects.filter(
            member__member_type='COMMERCIAL',
            is_deleted=False
        ).select_related('member', 'practice_type', 'receipt').prefetch_related('payments')

        if year:
            qs = qs.filter(year=int(year))
        if month:
            qs = qs.filter(month=int(month))
        if date_from:
            qs = qs.filter(created_at__date__gte=date_from)
        if date_to:
            qs = qs.filter(created_at__date__lte=date_to)
        if search:
            qs = qs.filter(
                Q(member__full_name__icontains=search) |
                Q(member__mobile_number__icontains=search) |
                Q(member__national_id__icontains=search) |
                Q(member__guard_name__icontains=search) |
                Q(member__guard_mobile__icontains=search) |
                Q(member__guard_mobile_2__icontains=search)
            )

        practices = list(qs.order_by('member__full_name', '-year', '-month'))

        total_commercial_members = Member.objects.filter(
            is_active=True, is_deleted=False, member_type='COMMERCIAL'
        ).count()

        total_required = sum((p.required_amount for p in practices), Decimal('0.00'))
        total_paid = sum((p.total_paid for p in practices), Decimal('0.00'))
        total_remaining = sum((p.remaining_amount for p in practices), Decimal('0.00'))
        total_overpayment = sum((p.overpayment_amount for p in practices), Decimal('0.00'))
        fully_paid_count = sum(1 for p in practices if p.payment_status == 'FULLY_PAID')
        unpaid_count = len(practices) - fully_paid_count
        collection_rate = (
            min(100, round(float(total_paid / total_required) * 100))
            if total_required > Decimal('0.00') else 0
        )

        rows = []
        for p in practices:
            rows.append({
                'id': p.id,
                'member_id': p.member_id,
                'member_name': p.member.full_name,
                'mobile_number': p.member.mobile_number,
                'national_id': p.member.national_id,
                'practice_type_name': p.practice_type.name,
                'year': p.year,
                'month': p.month,
                'required_amount': str(p.required_amount),
                'total_paid': str(p.total_paid),
                'remaining_amount': str(p.remaining_amount),
                'overpayment_amount': str(p.overpayment_amount),
                'payment_status': p.payment_status,
                'receipt_status': p.receipt.status if hasattr(p, 'receipt') and p.receipt else 'NONE',
                'receipt_status_display': (
                    p.receipt.get_status_display()
                    if hasattr(p, 'receipt') and p.receipt else 'بدون إيصال'
                ),
                'receipt_number': p.receipt.receipt_number if hasattr(p, 'receipt') and p.receipt else '',
                'created_at': p.created_at.strftime('%Y-%m-%d'),
            })

        return Response({
            'period': {'year': year, 'month': month, 'date_from': date_from, 'date_to': date_to},
            'summary': {
                'total_commercial_members': total_commercial_members,
                'total_practices': len(practices),
                'total_required': str(total_required),
                'total_paid': str(total_paid),
                'total_remaining': str(total_remaining),
                'total_overpayment': str(total_overpayment),
                'fully_paid_count': fully_paid_count,
                'unpaid_count': unpaid_count,
                'collection_rate': collection_rate,
            },
            'records': rows,
        })

    @action(detail=False, methods=['get'])
    def export_excel(self, request):
        year = int(request.query_params.get('year', timezone.now().year))
        month = int(request.query_params.get('month', timezone.now().month))
        street = request.query_params.get('street')

        wb = openpyxl.Workbook()

        header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True, size=11)
        total_fill = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")
        total_font = Font(color="0F172A", bold=True, size=11)
        center_align = Alignment(horizontal="center", vertical="center")

        # ---------------------------------------------------------------------
        # Sheet 1: الممارسات السكنية (الشوارع 1 إلى 20)
        # ---------------------------------------------------------------------
        ws1 = wb.active
        ws1.title = "الممارسات السكنية (1-20)"
        ws1.views.sheetView[0].rightToLeft = True

        headers_res = [
            "م", "اسم العضو", "الشارع", "رقم الموبايل", "نوع الممارسة",
            "المطلوب (ج.م)", "المدفوع (ج.م)", "المتبقي (ج.م)", "الزيادة (ج.م)",
            "حالة السداد", "حالة الإيصال"
        ]
        ws1.append(headers_res)

        for col_num, cell in enumerate(ws1[1], 1):
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = center_align

        practices_res = (
            Practice.objects.filter(
                member__member_type='RESIDENTIAL',
                year=year,
                month=month,
                is_deleted=False
            )
            .select_related('member', 'practice_type', 'receipt')
            .prefetch_related('payments')
        )
        if street:
            practices_res = practices_res.filter(member__street_number=street)

        row_idx = 1
        res_req_sum = Decimal('0.00')
        res_paid_sum = Decimal('0.00')
        res_rem_sum = Decimal('0.00')
        res_over_sum = Decimal('0.00')

        for p in practices_res:
            res_req_sum += p.required_amount
            res_paid_sum += p.total_paid
            res_rem_sum += p.remaining_amount
            res_over_sum += p.overpayment_amount

            ws1.append([
                row_idx,
                p.member.full_name,
                f"شارع {p.member.street_number}",
                p.member.mobile_number,
                p.practice_type.name,
                float(p.required_amount),
                float(p.total_paid),
                float(p.remaining_amount),
                float(p.overpayment_amount),
                "مسدد بالكامل" if p.payment_status == 'FULLY_PAID' else "غير مسدد",
                p.receipt.get_status_display() if hasattr(p, 'receipt') and p.receipt else 'بدون إيصال'
            ])
            row_idx += 1

        # Summary total row for residential
        summary_res_row = [
            "الإجمالي", "", "", "", "",
            float(res_req_sum), float(res_paid_sum), float(res_rem_sum), float(res_over_sum),
            "", ""
        ]
        ws1.append(summary_res_row)
        for cell in ws1[ws1.max_row]:
            cell.fill = total_fill
            cell.font = total_font
            cell.alignment = center_align

        # Auto column width
        for col in ws1.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            col_letter = openpyxl.utils.get_column_letter(col[0].column)
            ws1.column_dimensions[col_letter].width = max(max_len + 4, 13)

        # ---------------------------------------------------------------------
        # Sheet 2: الجهات والأنشطة التجارية
        # ---------------------------------------------------------------------
        ws2 = wb.create_sheet(title="الجهات والأنشطة التجارية")
        ws2.views.sheetView[0].rightToLeft = True

        comm_header_fill = PatternFill(start_color="065F46", end_color="065F46", fill_type="solid")
        headers_comm = [
            "م", "اسم النشاط / الجهة التجارية", "رقم الهاتف", "الرقم القومي / السجل",
            "نوع الممارسة", "المطلوب (ج.م)", "المدفوع (ج.م)", "المتبقي (ج.م)",
            "الزيادة (ج.م)", "حالة السداد", "حالة الإيصال"
        ]
        ws2.append(headers_comm)
        for col_num, cell in enumerate(ws2[1], 1):
            cell.fill = comm_header_fill
            cell.font = header_font
            cell.alignment = center_align

        practices_comm = (
            Practice.objects.filter(
                member__member_type='COMMERCIAL',
                year=year,
                month=month,
                is_deleted=False
            )
            .select_related('member', 'practice_type', 'receipt')
            .prefetch_related('payments')
        )

        row_idx = 1
        comm_req_sum = Decimal('0.00')
        comm_paid_sum = Decimal('0.00')
        comm_rem_sum = Decimal('0.00')
        comm_over_sum = Decimal('0.00')

        for p in practices_comm:
            comm_req_sum += p.required_amount
            comm_paid_sum += p.total_paid
            comm_rem_sum += p.remaining_amount
            comm_over_sum += p.overpayment_amount

            ws2.append([
                row_idx,
                p.member.full_name,
                p.member.mobile_number,
                p.member.national_id or "-",
                p.practice_type.name,
                float(p.required_amount),
                float(p.total_paid),
                float(p.remaining_amount),
                float(p.overpayment_amount),
                "مسدد بالكامل" if p.payment_status == 'FULLY_PAID' else "غير مسدد",
                p.receipt.get_status_display() if hasattr(p, 'receipt') and p.receipt else 'بدون إيصال'
            ])
            row_idx += 1

        # Summary total row for commercial
        summary_comm_row = [
            "الإجمالي", "", "", "", "",
            float(comm_req_sum), float(comm_paid_sum), float(comm_rem_sum), float(comm_over_sum),
            "", ""
        ]
        ws2.append(summary_comm_row)
        for cell in ws2[ws2.max_row]:
            cell.fill = total_fill
            cell.font = total_font
            cell.alignment = center_align

        for col in ws2.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            col_letter = openpyxl.utils.get_column_letter(col[0].column)
            ws2.column_dimensions[col_letter].width = max(max_len + 4, 13)

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)

        filename = f"Green_Revolution_Full_Report_{month}_{year}.xlsx"
        response = HttpResponse(
            output.read(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response

    # Models are listed in FK-dependency-safe order: parents before children.
    # Backup restore/wipe operations must respect this order (insert in this
    # order, delete in reverse) to avoid foreign-key errors.
    BACKUP_MODELS_ORDER = [
        Member, PracticeType, Practice, Payment, Receipt, Expense,
        FinancialTransaction, DeliveryStop, AuditLog,
    ]

    @action(detail=False, methods=['get'])
    def backup_export(self, request):
        """Download a full JSON backup of all data (excludes Django's own
        auth/session tables for security - no password hashes in this file)."""
        all_objects = []
        for model in self.BACKUP_MODELS_ORDER:
            if model == DeliveryStop:
                all_objects.extend(model.objects.filter(parent__isnull=True).order_by('position', 'id'))
                all_objects.extend(model.objects.filter(parent__isnull=False).order_by('id'))
            else:
                all_objects.extend(model.objects.all())

        data = django_serializers.serialize('json', all_objects, indent=2)
        timestamp = timezone.now().strftime('%Y%m%d_%H%M%S')
        response = HttpResponse(data, content_type='application/json')
        response['Content-Disposition'] = f'attachment; filename="green_revolution_backup_{timestamp}.json"'
        return response

    @action(detail=False, methods=['post'], parser_classes=[MultiPartParser, FormParser])
    def backup_inspect(self, request):
        """Inspect and validate a backup file without modifying the database."""
        uploaded_file = request.FILES.get('backup_file')
        if not uploaded_file:
            return Response({'error': 'يرجى اختيار ملف النسخة الاحتياطية (JSON) أولاً.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            content = uploaded_file.read().decode('utf-8')
            deserialized_objects = list(django_serializers.deserialize('json', content))
            if not deserialized_objects:
                return Response({'error': 'الملف فارغ أو لا يحتوي على بيانات صالحة.'}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({'error': f'ملف النسخة الاحتياطية غير صالح أو تالف: {str(e)}'}, status=status.HTTP_400_BAD_REQUEST)

        counts = {
            'members_residential': 0,
            'members_commercial': 0,
            'practice_types': 0,
            'practices': 0,
            'payments': 0,
            'receipts': 0,
            'expenses': 0,
            'transactions': 0,
            'audit_logs': 0,
            'delivery_stops': 0,
            'other': 0,
        }

        total_payments_amount = Decimal('0.00')
        total_expenses_amount = Decimal('0.00')

        for d_obj in deserialized_objects:
            instance = d_obj.object
            model_name = instance._meta.model_name
            if model_name == 'member':
                if getattr(instance, 'member_type', 'RESIDENTIAL') == 'COMMERCIAL':
                    counts['members_commercial'] += 1
                else:
                    counts['members_residential'] += 1
            elif model_name == 'practicetype':
                counts['practice_types'] += 1
            elif model_name == 'practice':
                counts['practices'] += 1
            elif model_name == 'payment':
                counts['payments'] += 1
                if not getattr(instance, 'is_voided', False):
                    total_payments_amount += getattr(instance, 'amount', Decimal('0.00')) or Decimal('0.00')
            elif model_name == 'receipt':
                counts['receipts'] += 1
            elif model_name == 'expense':
                counts['expenses'] += 1
                if not getattr(instance, 'is_deleted', False):
                    total_expenses_amount += getattr(instance, 'amount', Decimal('0.00')) or Decimal('0.00')
            elif model_name == 'financialtransaction':
                counts['transactions'] += 1
            elif model_name == 'auditlog':
                counts['audit_logs'] += 1
            elif model_name == 'deliverystop':
                counts['delivery_stops'] += 1
            else:
                counts['other'] += 1

        return Response({
            'valid': True,
            'filename': uploaded_file.name,
            'file_size_bytes': uploaded_file.size,
            'total_objects': len(deserialized_objects),
            'counts': counts,
            'financial_totals': {
                'total_payments': str(total_payments_amount),
                'total_expenses': str(total_expenses_amount),
            },
            'verified_at': timezone.now().strftime('%Y-%m-%d %H:%M:%S'),
            'message': 'النسخة الاحتياطية سليمة ومتوافقة بالكامل مع هيكل قاعدة البيانات.',
        })

    @action(detail=False, methods=['post'], parser_classes=[MultiPartParser, FormParser])
    def backup_restore(self, request):
        """Replace ALL current data with the contents of an uploaded backup
        file. Extremely destructive by design - protected by a required
        confirmation phrase, and an automatic safety snapshot of the current
        data taken right before anything is deleted."""
        CONFIRM_PHRASE = 'نعم متأكد'
        if request.data.get('confirm_phrase', '').strip() != CONFIRM_PHRASE:
            return Response(
                {'error': f'يجب كتابة عبارة التأكيد "{CONFIRM_PHRASE}" بالضبط للمتابعة، ولم تتم أي عملية.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        uploaded_file = request.FILES.get('backup_file')
        if not uploaded_file:
            return Response({'error': 'يرجى اختيار ملف النسخة الاحتياطية (JSON) أولاً.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            content = uploaded_file.read().decode('utf-8')
            deserialized_objects = list(django_serializers.deserialize('json', content))
            if not deserialized_objects:
                return Response({'error': 'الملف فارغ أو لا يحتوي على بيانات صالحة.'}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({'error': f'ملف النسخة الاحتياطية غير صالح أو تالف: {str(e)}'}, status=status.HTTP_400_BAD_REQUEST)

        # Automatic safety net: snapshot the CURRENT data before wiping
        # anything, in case the wrong file was uploaded by mistake.
        safety_objects = []
        for model in self.BACKUP_MODELS_ORDER:
            if model == DeliveryStop:
                safety_objects.extend(model.objects.filter(parent__isnull=True).order_by('position', 'id'))
                safety_objects.extend(model.objects.filter(parent__isnull=False).order_by('id'))
            else:
                safety_objects.extend(model.objects.all())
        safety_snapshot = django_serializers.serialize('json', safety_objects, indent=2)

        # Sort deserialized objects so parent DeliveryStops precede child DeliveryStops
        def sort_key(d_obj):
            if isinstance(d_obj.object, DeliveryStop) and d_obj.object.parent_id is not None:
                return 1
            return 0
        sorted_objects = sorted(deserialized_objects, key=sort_key)

        try:
            with transaction.atomic():
                for model in reversed(self.BACKUP_MODELS_ORDER):
                    model.objects.all().delete()
                for obj in sorted_objects:
                    obj.save()
        except Exception as e:
            # transaction.atomic() has already rolled back any partial
            # changes at this point - the original data is intact.
            return Response(
                {'error': f'فشلت عملية الاستعادة وتم التراجع تلقائياً؛ بياناتك الأصلية سليمة ولم تتأثر. سبب الفشل: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )

        AuditLog.objects.create(
            user=request.user if request.user.is_authenticated else None,
            action='DATA_RESTORED',
            entity_name='System',
            new_values={'objects_restored': len(deserialized_objects)}
        )

        timestamp = timezone.now().strftime('%Y%m%d_%H%M%S')
        return JsonResponse({
            'success': True,
            'message': f'تم استعادة {len(deserialized_objects)} سجل بنجاح من النسخة الاحتياطية.',
            'safety_snapshot': safety_snapshot,
            'safety_snapshot_filename': f'green_revolution_SAFETY_before_restore_{timestamp}.json',
        })


def renumber_pending_stops(year, month):
    stops = list(DeliveryStop.objects.filter(
        year=year, month=month, status='PENDING', parent__isnull=True
    ).order_by('position', 'id'))
    for idx, stop in enumerate(stops, start=1):
        if stop.position != idx:
            stop.position = idx
            stop.save(update_fields=['position'])


def normalize_guard_phone(phone):
    if not phone:
        return ''
    digits = re.sub(r'\D', '', str(phone))
    if len(digits) >= 8:
        return digits[-10:]
    return ''


def normalize_guard_name(name):
    if not name:
        return ''
    name = re.sub(r'[\s_]+', ' ', str(name).strip()).lower()
    trans = str.maketrans('أإآةى', 'اااهي')
    normalized = name.translate(trans)
    return normalized if len(normalized) >= 2 else ''


def get_member_guard_keys(member):
    """Return set of identifiers representing the responsible guard for auto-merging."""
    keys = set()
    if not member:
        return keys
    p1 = normalize_guard_phone(getattr(member, 'guard_mobile', None))
    if p1:
        keys.add(f"phone:{p1}")
    p2 = normalize_guard_phone(getattr(member, 'guard_mobile_2', None))
    if p2:
        keys.add(f"phone:{p2}")
    g_name = normalize_guard_name(getattr(member, 'guard_name', None))
    has_g = getattr(member, 'has_guard', False)
    if g_name and (has_g or p1 or p2 or len(g_name) >= 3):
        keys.add(f"name:{g_name}")
    return keys


def ensure_delivery_tables_exist():
    """Ensure DeliveryStop and RouteTemplate tables exist, running migrate automatically if needed."""
    try:
        from django.db import connection
        tables = connection.introspection.table_names()
        if 'management_deliverystop' not in tables or 'management_routetemplate' not in tables:
            from django.core.management import call_command
            call_command('migrate', interactive=False)
    except Exception as _e:
        import logging
        logging.getLogger('django').warning(f"Could not auto-check/apply delivery migrations: {_e}")


class DeliveryStopViewSet(viewsets.ModelViewSet):
    serializer_class = DeliveryStopSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        ensure_delivery_tables_exist()
        if self.action != 'list':
            return DeliveryStop.objects.all().select_related('member', 'delivered_by').prefetch_related(
                Prefetch('children', queryset=DeliveryStop.objects.select_related('member').order_by('id'))
            )

        year = self.request.query_params.get('year')
        month = self.request.query_params.get('month')
        if not year or not month:
            now = timezone.now()
            year = year or now.year
            month = month or now.month
        try:
            year = int(year)
            month = int(month)
        except (TypeError, ValueError):
            now = timezone.now()
            year = now.year
            month = now.month

        qs = DeliveryStop.objects.filter(year=year, month=month)

        flat = self.request.query_params.get('flat')
        if not (flat == '1' or str(flat).lower() == 'true'):
            qs = qs.filter(parent__isnull=True)

        status_param = self.request.query_params.get('status')
        if status_param in ('PENDING', 'DELIVERED'):
            qs = qs.filter(status=status_param)

        street = self.request.query_params.get('street')
        if street:
            qs = qs.filter(Q(member__street_number=street) | Q(children__member__street_number=street)).distinct()

        member_type = self.request.query_params.get('member_type')
        if member_type in ('RESIDENTIAL', 'COMMERCIAL'):
            qs = qs.filter(Q(member__member_type=member_type) | Q(children__member__member_type=member_type)).distinct()

        search = self.request.query_params.get('search')
        if search:
            search = search.strip()
            search_q = (
                Q(member__full_name__icontains=search) |
                Q(member__mobile_number__icontains=search) |
                Q(member__guard_name__icontains=search) |
                Q(member__guard_mobile__icontains=search) |
                Q(member__guard_mobile_2__icontains=search) |
                Q(children__member__full_name__icontains=search) |
                Q(children__member__mobile_number__icontains=search) |
                Q(children__member__guard_name__icontains=search) |
                Q(children__member__guard_mobile__icontains=search) |
                Q(children__member__guard_mobile_2__icontains=search)
            )
            if search.isdigit():
                search_q |= Q(member__id=int(search)) | Q(children__member__id=int(search))
            qs = qs.filter(search_q).distinct()

        return qs.select_related('member', 'delivered_by').prefetch_related(
            Prefetch('children', queryset=DeliveryStop.objects.select_related('member').order_by('id'))
        ).order_by('position', 'id')

    def list(self, request, *args, **kwargs):
        try:
            ensure_delivery_tables_exist()
            return super().list(request, *args, **kwargs)
        except Exception as e:
            import traceback, logging
            logging.getLogger('django').error(f"Error in DeliveryStop list: {e}\n{traceback.format_exc()}")
            return Response(
                {'error': f"فشل في تحميل خط السير: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST
            )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        data = getattr(self.request, 'data', {}) if hasattr(self.request, 'data') else {}
        year = self.request.query_params.get('year') or (data.get('year') if isinstance(data, dict) else None)
        month = self.request.query_params.get('month') or (data.get('month') if isinstance(data, dict) else None)
        if not year or not month:
            now = timezone.now()
            year = year or now.year
            month = month or now.month
        try:
            year = int(year)
            month = int(month)
        except (TypeError, ValueError):
            now = timezone.now()
            year = now.year
            month = now.month

        receipts = Receipt.objects.filter(
            practice__year=year,
            practice__month=month,
            practice__is_deleted=False
        ).select_related('practice')
        receipts_by_member_id = {r.member_id: r for r in receipts if r.member_id is not None}
        context['receipts_by_member_id'] = receipts_by_member_id
        return context

    def create(self, request, *args, **kwargs):
        try:
            ensure_delivery_tables_exist()
            member_id = request.data.get('member')
            year = request.data.get('year')
            month = request.data.get('month')
            if member_id and year and month:
                try:
                    y = int(year)
                    m = int(month)
                    exists = DeliveryStop.objects.filter(member_id=member_id, year=y, month=m).select_related('member').first()
                    if exists:
                        m_name = getattr(exists.member, 'full_name', 'العضو')
                        return Response(
                            {'error': f'العضو مضاف بالفعل إلى خط السير لهذا الشهر ({m}/{y}) - {m_name}'},
                            status=status.HTTP_400_BAD_REQUEST
                        )
                except (TypeError, ValueError):
                    pass
            return super().create(request, *args, **kwargs)
        except Exception as e:
            import traceback, logging
            logging.getLogger('django').error(f"Error in DeliveryStop create: {e}\n{traceback.format_exc()}")
            return Response(
                {'error': f"فشلت إضافة العضو لخط السير: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST
            )

    def perform_create(self, serializer):
        with transaction.atomic():
            member = serializer.validated_data['member']
            year = serializer.validated_data['year']
            month = serializer.validated_data['month']
            desired_pos = self.request.data.get('position')
            explicit_parent = serializer.validated_data.get('parent')

            auto_merge = self.request.data.get('merge_with_guard') or self.request.data.get('auto_merge')
            if isinstance(auto_merge, str):
                auto_merge = auto_merge.lower() in ('true', '1')

            matched_parent = None
            # If auto_merge requested and user didn't specify an explicit position/parent, check matching guard
            if auto_merge and not explicit_parent and (desired_pos is None or desired_pos == ''):
                member_keys = get_member_guard_keys(member)
                if member_keys:
                    existing_stops = DeliveryStop.objects.filter(
                        year=year, month=month, status='PENDING'
                    ).select_related('member', 'parent')

                    for stop in existing_stops:
                        stop_keys = get_member_guard_keys(stop.member)
                        if member_keys & stop_keys:
                            matched_parent = stop.parent if stop.parent_id else stop
                            break

            if matched_parent:
                instance = serializer.save(parent=matched_parent, position=0)
            elif desired_pos is not None:
                try:
                    desired_pos = int(desired_pos)
                except (TypeError, ValueError):
                    desired_pos = None

                if desired_pos is not None and desired_pos > 0:
                    DeliveryStop.objects.filter(
                        year=year, month=month, status='PENDING', parent__isnull=True, position__gte=desired_pos
                    ).update(position=F('position') + 1)
                    instance = serializer.save(position=desired_pos)
                else:
                    max_pos = DeliveryStop.objects.filter(
                        year=year, month=month, status='PENDING', parent__isnull=True
                    ).aggregate(m=Max('position'))['m'] or 0
                    instance = serializer.save(position=max_pos + 1)
            else:
                max_pos = DeliveryStop.objects.filter(
                    year=year, month=month, status='PENDING', parent__isnull=True
                ).aggregate(m=Max('position'))['m'] or 0
                instance = serializer.save(position=max_pos + 1)

            renumber_pending_stops(year, month)
            return instance

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        year, month = instance.year, instance.month
        with transaction.atomic():
            instance.delete()
            renumber_pending_stops(year, month)
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=['post'])
    def bulk_add(self, request):
        try:
            ensure_delivery_tables_exist()
            year = request.data.get('year', timezone.now().year)
            month = request.data.get('month', timezone.now().month)
            source = request.data.get('source', 'receipts')
            street = request.data.get('street')
            member_type = request.data.get('member_type')

            try:
                year = int(year)
                month = int(month)
            except (TypeError, ValueError):
                return Response({'error': 'السنة أو الشهر غير صحيح'}, status=status.HTTP_400_BAD_REQUEST)

            existing_member_ids = set(
                DeliveryStop.objects.filter(year=year, month=month).values_list('member_id', flat=True)
            )

            if source == 'receipts':
                member_qs = Member.objects.filter(
                    is_active=True,
                    is_deleted=False,
                    receipts__practice__year=year,
                    receipts__practice__month=month,
                    receipts__practice__is_deleted=False,
                    receipts__status__in=['NOT_RECEIVED', 'RECEIVED']
                )
            elif source == 'all':
                member_qs = Member.objects.filter(is_active=True, is_deleted=False)
            else:
                return Response({'error': 'مصدر التعبئة غير صالح'}, status=status.HTTP_400_BAD_REQUEST)

            if street:
                member_qs = member_qs.filter(street_number=street)
            if member_type in ('RESIDENTIAL', 'COMMERCIAL'):
                member_qs = member_qs.filter(member_type=member_type)

            member_qs = member_qs.exclude(id__in=existing_member_ids).distinct().order_by('street_number', 'full_name')

            # Deduplicate by ID to guarantee UNIQUE constraint safety
            seen_ids = set(existing_member_ids)
            members = []
            for m in member_qs:
                if m.id not in seen_ids:
                    seen_ids.add(m.id)
                    members.append(m)

            if not members:
                return Response({'added_count': 0, 'message': 'لم يتم العثور على أعضاء جدد لإضافتهم'}, status=status.HTTP_200_OK)

            auto_merge_guards = request.data.get('auto_merge_guards', False)
            if isinstance(auto_merge_guards, str):
                auto_merge_guards = auto_merge_guards.lower() in ('true', '1')

            with transaction.atomic():
                max_pos = DeliveryStop.objects.filter(
                    year=year, month=month, status='PENDING', parent__isnull=True
                ).aggregate(m=Max('position'))['m'] or 0

                existing_stops = DeliveryStop.objects.filter(
                    year=year, month=month, status='PENDING'
                ).select_related('member', 'parent')

                guard_to_primary = {}
                if auto_merge_guards:
                    for s in existing_stops:
                        prim = s.parent if s.parent_id else s
                        for k in get_member_guard_keys(s.member):
                            guard_to_primary[k] = prim

                new_stops = []
                for m in members:
                    m_keys = get_member_guard_keys(m)
                    matched_prim = None
                    if auto_merge_guards:
                        for k in m_keys:
                            if k in guard_to_primary:
                                matched_prim = guard_to_primary[k]
                                break

                    if matched_prim:
                        new_stop, created = DeliveryStop.objects.get_or_create(
                            member=m,
                            year=year,
                            month=month,
                            defaults={
                                'position': 0,
                                'status': 'PENDING',
                                'parent': matched_prim
                            }
                        )
                        for k in m_keys:
                            guard_to_primary[k] = matched_prim
                        if created:
                            new_stops.append(new_stop)
                    else:
                        max_pos += 1
                        new_stop, created = DeliveryStop.objects.get_or_create(
                            member=m,
                            year=year,
                            month=month,
                            defaults={
                                'position': max_pos,
                                'status': 'PENDING'
                            }
                        )
                        if auto_merge_guards:
                            for k in m_keys:
                                guard_to_primary[k] = new_stop
                        if created:
                            new_stops.append(new_stop)

                renumber_pending_stops(year, month)

            return Response({
                'added_count': len(new_stops),
                'message': f'تمت إضافة {len(new_stops)} عضو إلى خط السير بنجاح'
            }, status=status.HTTP_201_CREATED)
        except Exception as e:
            import traceback, logging
            logging.getLogger('django').error(f"Error in bulk_add: {e}\n{traceback.format_exc()}")
            return Response(
                {'error': f"فشلت التعبئة التلقائية: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['post'])
    def clear_route(self, request):
        """
        Clear/delete all delivery stops for the specified month and year.
        """
        try:
            ensure_delivery_tables_exist()
            year = request.data.get('year', timezone.now().year)
            month = request.data.get('month', timezone.now().month)

            try:
                year = int(year)
                month = int(month)
            except (TypeError, ValueError):
                return Response({'error': 'السنة أو الشهر غير صحيح'}, status=status.HTTP_400_BAD_REQUEST)

            stops = DeliveryStop.objects.filter(year=year, month=month)
            count = stops.count()
            if count == 0:
                return Response({
                    'success': True,
                    'message': 'خط السير فارغ بالفعل لهذا الشهر',
                    'deleted_count': 0
                })

            with transaction.atomic():
                # Unlink hierarchy first to ensure clean cascade
                DeliveryStop.objects.filter(year=year, month=month, parent__isnull=False).update(parent=None)
                stops.delete()

                AuditLog.objects.create(
                    user=request.user if request.user.is_authenticated else None,
                    action='DELIVERY_ROUTE_CLEARED',
                    entity_name='DeliveryStop',
                    entity_id=0,
                    old_values={'year': year, 'month': month, 'stops_count': count},
                    new_values={'deleted_count': count}
                )

            return Response({
                'success': True,
                'message': f'تم تفريغ خط السير وحذف {count} عضو/محطة بنجاح',
                'deleted_count': count
            })
        except Exception as e:
            import traceback, logging
            logging.getLogger('django').error(f"Error in clear_route: {e}\n{traceback.format_exc()}")
            return Response({'error': f'فشل في تفريغ خط السير: {str(e)}'}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'])
    def reorder(self, request):
        ids = request.data.get('ids', [])
        if not isinstance(ids, list):
            ids = request.data.getlist('ids')
        ids = [int(x) for x in ids if str(x).isdigit()]
        if not ids:
            return Response({'error': 'قائمة المعرفات مطلوبة'}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            sample = DeliveryStop.objects.filter(id__in=ids).first()
            for idx, stop_id in enumerate(ids, start=1):
                DeliveryStop.objects.filter(id=stop_id).update(position=idx)
            if sample:
                remaining = DeliveryStop.objects.filter(
                    year=sample.year, month=sample.month, status='PENDING', parent__isnull=True
                ).exclude(id__in=ids).order_by('position', 'id')
                curr = len(ids) + 1
                for r in remaining:
                    r.position = curr
                    r.save(update_fields=['position'])
                    curr += 1

        return Response({'success': True, 'message': 'تم تحديث الترتيب بنجاح'})

    @action(detail=True, methods=['post'])
    def move(self, request, pk=None):
        stop = self.get_object()
        if stop.status != 'PENDING' or stop.parent_id is not None:
            return Response({'error': 'لا يمكن تحريك هذا العنصر'}, status=status.HTTP_400_BAD_REQUEST)

        to_direction = request.data.get('to')
        target_pos = request.data.get('position')

        with transaction.atomic():
            pending_stops = list(DeliveryStop.objects.filter(
                year=stop.year, month=stop.month, status='PENDING', parent__isnull=True
            ).order_by('position', 'id'))

            if stop not in pending_stops:
                return Response({'error': 'العنصر غير موجود في القائمة النشطة'}, status=status.HTTP_400_BAD_REQUEST)

            idx = pending_stops.index(stop)
            pending_stops.pop(idx)

            if to_direction == 'top':
                pending_stops.insert(0, stop)
            elif to_direction == 'bottom':
                pending_stops.append(stop)
            elif to_direction == 'up':
                new_idx = max(0, idx - 1)
                pending_stops.insert(new_idx, stop)
            elif to_direction == 'down':
                new_idx = min(len(pending_stops), idx + 1)
                pending_stops.insert(new_idx, stop)
            elif target_pos is not None:
                try:
                    target_pos = int(target_pos)
                    new_idx = max(0, min(len(pending_stops), target_pos - 1))
                    pending_stops.insert(new_idx, stop)
                except ValueError:
                    return Response({'error': 'الموضع غير صالح'}, status=status.HTTP_400_BAD_REQUEST)
            else:
                return Response({'error': 'اتجاه أو موضع التحريك مطلوب'}, status=status.HTTP_400_BAD_REQUEST)

            for i, s in enumerate(pending_stops, start=1):
                if s.position != i:
                    s.position = i
                    s.save(update_fields=['position'])

        serializer = self.get_serializer(stop)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def deliver(self, request, pk=None):
        stop = self.get_object()
        if stop.parent_id is not None:
            return Response({'error': 'التسليم المباشر لعضو مدموج مرفوض؛ يجب تسليم المجموعة من العضو الرئيسي.'}, status=status.HTTP_400_BAD_REQUEST)

        sync_receipt = request.data.get('sync_receipt', True)
        if isinstance(sync_receipt, str):
            sync_receipt = sync_receipt.lower() in ('true', '1')

        now = timezone.now()
        with transaction.atomic():
            stop.status = 'DELIVERED'
            stop.delivered_at = now
            stop.delivered_by = request.user if request.user.is_authenticated else None

            if sync_receipt:
                primary_receipt = Receipt.objects.filter(
                    member=stop.member,
                    practice__year=stop.year,
                    practice__month=stop.month,
                    practice__is_deleted=False
                ).first()
                if primary_receipt:
                    old_st = primary_receipt.status
                    primary_receipt.status = 'DELIVERED'
                    primary_receipt.delivery_date = now.date()
                    if not primary_receipt.received_date:
                        primary_receipt.received_date = now.date()
                    primary_receipt.save()
                    stop.receipt_synced = True
                    AuditLog.objects.create(
                        user=request.user if request.user.is_authenticated else None,
                        action='RECEIPT_DELIVERED_VIA_ROUTE',
                        entity_name='Receipt',
                        entity_id=primary_receipt.id,
                        old_values={'status': old_st},
                        new_values={'status': 'DELIVERED', 'delivery_date': str(primary_receipt.delivery_date)}
                    )
                else:
                    stop.receipt_synced = False
            else:
                stop.receipt_synced = False

            stop.save()

            for child in stop.children.all():
                child.status = 'DELIVERED'
                child.delivered_at = now
                child.delivered_by = stop.delivered_by
                if sync_receipt:
                    child_receipt = Receipt.objects.filter(
                        member=child.member,
                        practice__year=child.year,
                        practice__month=child.month,
                        practice__is_deleted=False
                    ).first()
                    if child_receipt:
                        old_st = child_receipt.status
                        child_receipt.status = 'DELIVERED'
                        child_receipt.delivery_date = now.date()
                        if not child_receipt.received_date:
                            child_receipt.received_date = now.date()
                        child_receipt.save()
                        child.receipt_synced = True
                        AuditLog.objects.create(
                            user=request.user if request.user.is_authenticated else None,
                            action='RECEIPT_DELIVERED_VIA_ROUTE',
                            entity_name='Receipt',
                            entity_id=child_receipt.id,
                            old_values={'status': old_st},
                            new_values={'status': 'DELIVERED', 'delivery_date': str(child_receipt.delivery_date)}
                        )
                    else:
                        child.receipt_synced = False
                else:
                    child.receipt_synced = False
                child.save()

            renumber_pending_stops(stop.year, stop.month)

        serializer = self.get_serializer(stop)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def undo_delivery(self, request, pk=None):
        stop = self.get_object()
        if stop.parent_id is not None:
            return Response({'error': 'التراجع المباشر لعضو مدموج مرفوض؛ يجب التراجع من العضو الرئيسي.'}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            stop.status = 'PENDING'
            stop.delivered_at = None
            stop.delivered_by = None

            if stop.receipt_synced:
                primary_receipt = Receipt.objects.filter(
                    member=stop.member,
                    practice__year=stop.year,
                    practice__month=stop.month,
                    practice__is_deleted=False
                ).first()
                if primary_receipt and primary_receipt.status == 'DELIVERED':
                    primary_receipt.status = 'RECEIVED'
                    primary_receipt.delivery_date = None
                    primary_receipt.save()
                    AuditLog.objects.create(
                        user=request.user if request.user.is_authenticated else None,
                        action='RECEIPT_UNDELIVERED_VIA_ROUTE',
                        entity_name='Receipt',
                        entity_id=primary_receipt.id,
                        old_values={'status': 'DELIVERED'},
                        new_values={'status': 'RECEIVED', 'delivery_date': None}
                    )
                stop.receipt_synced = False

            for child in stop.children.all():
                child.status = 'PENDING'
                child.delivered_at = None
                child.delivered_by = None
                if child.receipt_synced:
                    child_receipt = Receipt.objects.filter(
                        member=child.member,
                        practice__year=child.year,
                        practice__month=child.month,
                        practice__is_deleted=False
                    ).first()
                    if child_receipt and child_receipt.status == 'DELIVERED':
                        child_receipt.status = 'RECEIVED'
                        child_receipt.delivery_date = None
                        child_receipt.save()
                        AuditLog.objects.create(
                            user=request.user if request.user.is_authenticated else None,
                            action='RECEIPT_UNDELIVERED_VIA_ROUTE',
                            entity_name='Receipt',
                            entity_id=child_receipt.id,
                            old_values={'status': 'DELIVERED'},
                            new_values={'status': 'RECEIVED', 'delivery_date': None}
                        )
                    child.receipt_synced = False
                child.save()

            max_pos = DeliveryStop.objects.filter(
                year=stop.year, month=stop.month, status='PENDING', parent__isnull=True
            ).aggregate(m=Max('position'))['m'] or 0
            stop.position = max_pos + 1
            stop.save()
            renumber_pending_stops(stop.year, stop.month)

        serializer = self.get_serializer(stop)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def merge(self, request, pk=None):
        stop = self.get_object()
        if stop.parent_id is not None:
            return Response({'error': 'لا يمكن الدمج في عضو تابع، يجب الدمج في العضو الرئيسي'}, status=status.HTTP_400_BAD_REQUEST)

        member_ids = request.data.get('member_ids', [])
        stop_ids = request.data.get('stop_ids', [])

        target_stops = DeliveryStop.objects.filter(
            year=stop.year, month=stop.month
        ).filter(
            Q(id__in=stop_ids) | Q(member_id__in=member_ids)
        ).exclude(id=stop.id)

        if not target_stops.exists():
            return Response({'error': 'لم يتم العثور على أعضاء للدمج'}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            for target in target_stops:
                target.children.update(parent=stop, position=0)
                target.parent = stop
                target.position = 0
                target.save()

            renumber_pending_stops(stop.year, stop.month)

        serializer = self.get_serializer(stop)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def unmerge(self, request, pk=None):
        stop = self.get_object()
        child_id = request.data.get('child_id')

        with transaction.atomic():
            if stop.parent_id is not None:
                child = stop
                primary = child.parent
            else:
                primary = stop
                if not child_id:
                    return Response({'error': 'معرف العضو المطلوب فصله مطلوب'}, status=status.HTTP_400_BAD_REQUEST)
                child = primary.children.filter(id=child_id).first()
                if not child:
                    return Response({'error': 'العضو غير موجود ضمن المجموعة'}, status=status.HTTP_404_NOT_FOUND)

            child.parent = None
            child.position = (primary.position if primary else 1) + 1
            DeliveryStop.objects.filter(
                year=child.year, month=child.month, status='PENDING', parent__isnull=True, position__gte=child.position
            ).exclude(id=child.id).update(position=F('position') + 1)
            child.save()

            renumber_pending_stops(child.year, child.month)

        serializer = self.get_serializer(child)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def make_primary(self, request, pk=None):
        stop = self.get_object()
        new_primary_id = request.data.get('new_primary_id')

        with transaction.atomic():
            if stop.parent_id is not None:
                new_primary = stop
                old_primary = stop.parent
            else:
                old_primary = stop
                if not new_primary_id:
                    return Response({'error': 'معرف العضو الرئيسي الجديد مطلوب'}, status=status.HTTP_400_BAD_REQUEST)
                new_primary = old_primary.children.filter(id=new_primary_id).first()
                if not new_primary:
                    return Response({'error': 'العضو المحدد غير موجود في المجموعة'}, status=status.HTTP_404_NOT_FOUND)

            orig_pos = old_primary.position
            new_primary.parent = None
            new_primary.position = orig_pos
            new_primary.save()

            old_primary.parent = new_primary
            old_primary.position = 0
            old_primary.save()

            DeliveryStop.objects.filter(parent=old_primary).exclude(id=new_primary.id).update(parent=new_primary)

        serializer = self.get_serializer(new_primary)
        return Response(serializer.data)

    @action(detail=False, methods=['post'])
    def auto_merge_guard(self, request):
        try:
            year = request.data.get('year', timezone.now().year)
            month = request.data.get('month', timezone.now().month)
            dry_run = request.data.get('dry_run', True)
            if isinstance(dry_run, str):
                dry_run = dry_run.lower() in ('true', '1')

            try:
                year = int(year)
                month = int(month)
            except (TypeError, ValueError):
                return Response({'error': 'السنة أو الشهر غير صحيح'}, status=status.HTTP_400_BAD_REQUEST)

            stops = DeliveryStop.objects.filter(
                year=year, month=month, status='PENDING'
            ).select_related('member')

            stop_list = list(stops)
            key_to_stops = {}
            for s in stop_list:
                keys = get_member_guard_keys(s.member)
                for k in keys:
                    key_to_stops.setdefault(k, set()).add(s.id)

            # Merge connected sets of stop IDs
            stop_by_id = {s.id: s for s in stop_list}
            visited_stop_ids = set()
            merged_groups = []

            for s in stop_list:
                if s.id in visited_stop_ids:
                    continue
                s_keys = get_member_guard_keys(s.member)
                if not s_keys:
                    continue

                # BFS to find all connected stops
                component_ids = set()
                queue = [s.id]
                visited_in_comp = {s.id}

                while queue:
                    curr_id = queue.pop(0)
                    component_ids.add(curr_id)
                    curr_stop = stop_by_id[curr_id]
                    for k in get_member_guard_keys(curr_stop.member):
                        for neighbor_id in key_to_stops.get(k, ()):
                            if neighbor_id not in visited_in_comp:
                                visited_in_comp.add(neighbor_id)
                                queue.append(neighbor_id)

                visited_stop_ids.update(component_ids)
                if len(component_ids) > 1:
                    group_stops = [stop_by_id[sid] for sid in component_ids]
                    merged_groups.append(group_stops)

            def get_stop_order(x):
                pos = getattr(x, 'position', None)
                return (pos if (pos is not None and pos > 0) else 999999, x.id)

            preview = []
            for group in merged_groups:
                sorted_group = sorted(group, key=get_stop_order)
                primary = sorted_group[0]
                others = sorted_group[1:]

                g_phone = getattr(primary.member, 'guard_mobile', '') or getattr(primary.member, 'guard_mobile_2', '') or (others[0].member.guard_mobile if others else '')
                g_name = getattr(primary.member, 'guard_name', '') or (others[0].member.guard_name if others else 'مسجل')

                preview.append({
                    'guard_mobile': g_phone or '',
                    'guard_name': g_name or 'مسجل',
                    'primary': {
                        'id': primary.id,
                        'member_name': getattr(primary.member, 'full_name', ''),
                        'street_number': getattr(primary.member, 'street_number', 0),
                        'position': primary.position or 0
                    },
                    'members': [
                        {
                            'id': o.id,
                            'member_name': getattr(o.member, 'full_name', ''),
                            'street_number': getattr(o.member, 'street_number', 0)
                        }
                        for o in others
                    ]
                })

            if dry_run:
                return Response({
                    'dry_run': True,
                    'groups_count': len(preview),
                    'members_count': sum(len(g['members']) + 1 for g in preview),
                    'groups': preview
                })

            with transaction.atomic():
                for group in merged_groups:
                    sorted_group = sorted(group, key=get_stop_order)
                    primary = sorted_group[0]
                    if primary.parent_id is not None:
                        primary.parent = None
                        primary.save(update_fields=['parent'])

                    others = sorted_group[1:]
                    for o in others:
                        o.children.update(parent=primary, position=0)
                        o.parent = primary
                        o.position = 0
                        o.save()
                renumber_pending_stops(year, month)

            return Response({
                'dry_run': False,
                'merged_groups_count': len(preview),
                'merged_members_count': sum(len(g['members']) + 1 for g in preview),
                'message': f'تم دمج {len(preview)} مجموعة بنجاح'
            })
        except Exception as e:
            return Response({'error': f'فشل الدمج التلقائي: {str(e)}'}, status=status.HTTP_400_BAD_REQUEST)


    @action(detail=False, methods=['get'])
    def templates(self, request):
        """List all saved route templates."""
        try:
            ensure_delivery_tables_exist()
            templates = RouteTemplate.objects.all().order_by('-updated_at')
            serializer = RouteTemplateSerializer(templates, many=True)
            return Response(serializer.data)
        except Exception as e:
            return Response({'error': f"فشل في جلب القوالب: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'])
    def save_template(self, request):
        """Save current active route ordering and hierarchy as a reusable template."""
        try:
            ensure_delivery_tables_exist()
            year = request.data.get('year', timezone.now().year)
            month = request.data.get('month', timezone.now().month)
            name = request.data.get('name', '').strip()
            description = request.data.get('description', '').strip()

            try:
                year = int(year)
                month = int(month)
            except (TypeError, ValueError):
                return Response({'error': 'السنة أو الشهر غير صحيح'}, status=status.HTTP_400_BAD_REQUEST)

            if not name:
                name = f"خط سير {month}/{year} المحفوظ"

            stops = DeliveryStop.objects.filter(
                year=year, month=month, parent__isnull=True
            ).select_related('member').prefetch_related('children__member').order_by('position', 'id')

            if not stops.exists():
                return Response({'error': 'لا توجد محطات في خط سير هذا الشهر لحفظها كقالب'}, status=status.HTTP_400_BAD_REQUEST)

            stops_data = []
            for s in stops:
                children_member_ids = list(s.children.values_list('member_id', flat=True))
                stops_data.append({
                    'member_id': s.member_id,
                    'member_name': s.member.full_name,
                    'street_number': s.member.street_number,
                    'position': s.position,
                    'children_member_ids': children_member_ids
                })

            template = RouteTemplate.objects.create(
                name=name,
                description=description,
                stops_data=stops_data
            )
            return Response(RouteTemplateSerializer(template).data, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({'error': f"فشل حفظ القالب: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'])
    def apply_template(self, request):
        """Apply a saved template or copy order and groups from previous month."""
        try:
            ensure_delivery_tables_exist()
            target_year = request.data.get('year', timezone.now().year)
            target_month = request.data.get('month', timezone.now().month)
            template_id = request.data.get('template_id')
            source_year = request.data.get('source_year')
            source_month = request.data.get('source_month')

            try:
                target_year = int(target_year)
                target_month = int(target_month)
            except (TypeError, ValueError):
                return Response({'error': 'السنة أو الشهر المستهدف غير صحيح'}, status=status.HTTP_400_BAD_REQUEST)

            stops_data = None
            source_label = ""
            if template_id:
                tpl = get_object_or_404(RouteTemplate, id=template_id)
                stops_data = tpl.stops_data
                source_label = f"قالب \"{tpl.name}\""
            elif source_year and source_month:
                try:
                    source_year = int(source_year)
                    source_month = int(source_month)
                except (TypeError, ValueError):
                    return Response({'error': 'الشهر أو السنة المصدر غير صحيح'}, status=status.HTTP_400_BAD_REQUEST)
                source_stops = DeliveryStop.objects.filter(
                    year=source_year, month=source_month, parent__isnull=True
                ).prefetch_related('children').order_by('position', 'id')
                stops_data = []
                for s in source_stops:
                    stops_data.append({
                        'member_id': s.member_id,
                        'position': s.position,
                        'children_member_ids': list(s.children.values_list('member_id', flat=True))
                    })
                source_label = f"ترتيب شهر {source_month}/{source_year}"
            else:
                return Response({'error': 'يجب تحديد معرف القالب أو الشهر المصدر'}, status=status.HTTP_400_BAD_REQUEST)

            if not stops_data:
                return Response({'error': 'خط السير المصدر فارغ، لا توجد محطات لتطبيقها'}, status=status.HTTP_400_BAD_REQUEST)

            with transaction.atomic():
                applied_count = 0
                existing_stops = {
                    s.member_id: s for s in DeliveryStop.objects.filter(year=target_year, month=target_month)
                }

                for idx, item in enumerate(stops_data, start=1):
                    m_id = item['member_id']
                    if not Member.objects.filter(id=m_id, is_active=True, is_deleted=False).exists():
                        continue

                    primary_stop = existing_stops.get(m_id)
                    if not primary_stop:
                        primary_stop = DeliveryStop.objects.create(
                            member_id=m_id,
                            year=target_year,
                            month=target_month,
                            position=idx,
                            status='PENDING'
                        )
                        existing_stops[m_id] = primary_stop
                    else:
                        primary_stop.position = idx
                        primary_stop.parent = None
                        primary_stop.save(update_fields=['position', 'parent'])
                    applied_count += 1

                    for child_m_id in item.get('children_member_ids', []):
                        if not Member.objects.filter(id=child_m_id, is_active=True, is_deleted=False).exists():
                            continue
                        child_stop = existing_stops.get(child_m_id)
                        if not child_stop:
                            child_stop = DeliveryStop.objects.create(
                                member_id=child_m_id,
                                year=target_year,
                                month=target_month,
                                position=0,
                                parent=primary_stop,
                                status='PENDING'
                            )
                            existing_stops[child_m_id] = child_stop
                        else:
                            child_stop.parent = primary_stop
                            child_stop.position = 0
                            child_stop.save(update_fields=['parent', 'position'])

                renumber_pending_stops(target_year, target_month)

            return Response({
                'success': True,
                'message': f'تم تطبيق {source_label} بنجاح على شهر {target_month}/{target_year}',
                'stops_count': applied_count
            })
        except Exception as e:
            return Response({'error': f"فشل تطبيق القالب: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['delete'], url_path='templates/(?P<template_id>[^/.]+)')
    def delete_template(self, request, template_id=None):
        tpl = get_object_or_404(RouteTemplate, id=template_id)
        tpl.delete()
        return Response({'success': True, 'message': 'تم حذف القالب بنجاح'})


