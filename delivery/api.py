from io import BytesIO
from time import time

import pyotp
from openpyxl import Workbook
from rest_framework.viewsets import GenericViewSet
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied, ValidationError

from django.db import IntegrityError, transaction
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Avg, Count, Sum
from django.http import FileResponse

from django.contrib.auth.models import User
from django.contrib.auth import logout as django_logout
from django.contrib.auth import login as django_login
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.validators import UnicodeUsernameValidator

from delivery.models import *
from delivery.permissions import AdminWrites, DeliveryEditor, TotpRequired, is_courier
from delivery.serializers import *

class ListPagination(PageNumberPagination):
    page_size = 10

    def paginate_queryset(self, queryset, request, view=None):
        if 'page' not in request.query_params:
            return None
        if not queryset.ordered:
            queryset = queryset.order_by('id')
        return super().paginate_queryset(queryset, request, view)


def filter_by_selected_user(queryset, request, field='user_id'):
    user = request.query_params.get('user')
    if not user:
        return queryset

    try:
        user = int(user)
        if user < 1 or user > 9223372036854775807:
            raise ValueError
    except ValueError:
        raise ValidationError({'user': 'Укажите корректный ID пользователя.'})
    return queryset.filter(**{field: user})


class UserViewSet(mixins.ListModelMixin, GenericViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = {'profile__role': ['exact']}

    def get_queryset(self):
        if self.request.user.is_superuser:
            return self.queryset.all()
        return self.queryset.filter(id=self.request.user.id)


class ProfileViewSet(viewsets.ModelViewSet):
    filterset_fields = {
        'user__id': ['exact'], 'name': ['icontains'], 'phone': ['icontains'], 'bonus_points': ['exact'],
    }
    pagination_class = ListPagination
    queryset = Profile.objects.select_related('user')
    serializer_class = ProfileSerializer
    permission_classes = [AdminWrites]

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if not user.is_superuser:
            return queryset.filter(user=user)

        return filter_by_selected_user(queryset, self.request)

    @action(detail=False, methods=['GET'])
    def stats(self, request):
        profiles = self.filter_queryset(self.get_queryset())
        stats = {
            'total': profiles.count(),
            'clients': profiles.filter(role=Profile.Role.client).count(),
            'couriers': profiles.filter(role=Profile.Role.courier).count(),
        }
        return Response(stats)


class CatalogViewSet(viewsets.ModelViewSet):
    permission_classes = [AdminWrites]



class CategoryViewSet(CatalogViewSet):
    filterset_fields = {'name': ['icontains'], 'description': ['icontains']}
    pagination_class = ListPagination
    queryset = Category.objects.all()
    serializer_class = CategorySerializer

    @action(detail=False, methods=['GET'])
    def stats(self, request):
        categories = self.filter_queryset(self.get_queryset())
        with_picture = categories.filter(picture__isnull=False).exclude(picture='')
        stats = {
            'total': categories.count(),
            'with_picture': with_picture.count(),
        }
        return Response(stats)


class ProductViewSet(CatalogViewSet):
    filterset_fields = {'name': ['icontains'], 'price': ['exact'], 'stock_quantity': ['exact'], 'category': ['exact']}
    pagination_class = ListPagination
    queryset = Product.objects.prefetch_related('pictures')
    serializer_class = ProductSerializer

    @action(detail=False, methods=['GET'])
    def stats(self, request):
        products = self.filter_queryset(self.get_queryset())
        stats = products.aggregate(total=Count('id'), average_price=Avg('price'))
        stats['out_of_stock'] = products.filter(stock_quantity__lte=0).count()
        pictures = ProductPicture.objects.filter(product__in=products)
        stats.update(pictures.aggregate(
            picture_count=Count('id'),
            products_with_pictures=Count('product', distinct=True),
        ))
        return Response(stats)


class ProductPictureViewSet(CatalogViewSet):
    queryset = ProductPicture.objects.all()
    serializer_class = ProductPictureSerializer

    @action(detail=False, methods=['GET'])
    def stats(self, request):
        pictures = self.get_queryset()
        stats = pictures.aggregate(
            total=Count('id'),
            products_with_pictures=Count('product', distinct=True),
        )
        return Response(stats)


class OrderViewSet(viewsets.ModelViewSet):
    filterset_fields = {
        'id': ['exact'], 'status': ['exact'], 'total_price': ['exact'],
        'client__username': ['icontains'], 'client__profile__phone': ['icontains'],
        'delivery_adress': ['icontains'], 'comment': ['icontains'],
    }
    pagination_class = ListPagination
    queryset = Order.objects.select_related('client__profile', 'delivery').prefetch_related('items__product')
    serializer_class = OrderSerializer
    permission_classes = [AdminWrites]

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if user.is_superuser:
            return filter_by_selected_user(queryset, self.request)
        if is_courier(user):
            return queryset.filter(delivery__courier=user)
        return queryset.filter(client=user).order_by('-id')

    @action(detail=False, methods=['POST'], permission_classes=[IsAuthenticated])
    def checkout(self, request):
        user = request.user
        if user.is_superuser or is_courier(user):
            raise PermissionDenied('Оформить заказ может только клиент.')

        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data.copy()
        quantities = {}
        for item in data.pop('items'):
            product_id = item['product']
            quantities[product_id] = quantities.get(product_id, 0) + item['quantity']

        with transaction.atomic():
            order = Order.objects.create(user=user, client=user, **data)
            total = 0
            for product_id, quantity in sorted(quantities.items()):
                product = Product.objects.select_for_update().filter(pk=product_id).first()
                if product is None:
                    raise ValidationError({'items': 'Один из товаров больше недоступен.'})
                if product.stock_quantity < quantity:
                    raise ValidationError({'items': f'Недостаточно товара: {product.name}.'})

                product.stock_quantity -= quantity
                product.save(update_fields=['stock_quantity'])
                OrderItem.objects.create(order=order, product=product, quantity=quantity, price_at_time=product.price)
                total += product.price * quantity

            order.total_price = OrderSerializer().fields['total_price'].run_validation(total)
            order.save(update_fields=['total_price'])
            Payment.objects.create(user=user, order=order, amount=order.total_price, payment_method=Payment.PaymentMethod.cash)

        return Response({'id': order.id}, status=201)

    @action(detail=False, methods=['GET'])
    def stats(self, request):
        orders = self.filter_queryset(self.get_queryset())
        stats = orders.aggregate(total=Count('id'), average_total=Avg('total_price'))
        stats['completed'] = orders.filter(status=Order.OrderStatus.COMPLETED).count()
        return Response(stats)

    @action(detail=False, methods=['GET'])
    def export(self, request):
        if not request.user.is_superuser:
            raise PermissionDenied()
        orders = self.filter_queryset(self.get_queryset()).order_by('id')
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = 'Заказы'
        sheet.append(['Номер заказа', 'Сумма, ₽', 'Статус', 'Клиент', 'Адрес', 'Телефон', 'Комментарий'])

        for order in orders:
            profile = getattr(order.client, 'profile', None)
            sheet.append([
                order.id,
                order.total_price,
                order.get_status_display(),
                order.client.username if order.client else '',
                order.delivery_adress,
                profile.phone if profile else '',
                order.comment,
            ])

        for row in sheet.iter_rows(min_row=2, min_col=4):
            for cell in row:
                cell.data_type = 's'

        buffer = BytesIO()
        workbook.save(buffer)
        buffer.seek(0)
        return FileResponse(buffer, as_attachment=True, filename='orders.xlsx')


class OrderItemViewSet(viewsets.ModelViewSet):
    filterset_fields = {
        'product__name': ['icontains'], 'quantity': ['exact'], 'price_at_time': ['exact'], 'order__id': ['exact'],
    }
    pagination_class = ListPagination
    queryset = OrderItem.objects.all()
    serializer_class = OrderItemSerializer
    permission_classes = [AdminWrites]

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if user.is_superuser:
            return filter_by_selected_user(queryset, self.request, 'order__user_id')
        if is_courier(user):
            return queryset.filter(order__delivery__courier=user)
        return queryset.filter(order__client=user)

    @action(detail=False, methods=['GET'])
    def stats(self, request):
        items = self.filter_queryset(self.get_queryset())
        stats = items.aggregate(total=Count('id'), total_quantity=Sum('quantity', default=0))
        return Response(stats)


class DeliveryViewSet(viewsets.ModelViewSet):
    filterset_fields = {
        'id': ['exact'], 'order__id': ['exact'], 'delivery_status': ['exact'], 'courier__username': ['icontains'],
    }
    pagination_class = ListPagination
    queryset = Delivery.objects.select_related('order__client__profile').prefetch_related('order__items__product')
    serializer_class = DeliverySerializer
    permission_classes = [AdminWrites]

    def get_permissions(self):
        if self.action in ('update', 'partial_update'):
            return [DeliveryEditor(), TotpRequired()]
        return super().get_permissions()

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if user.is_superuser:
            return filter_by_selected_user(queryset, self.request)
        if is_courier(user):
            return queryset.filter(courier=user)
        return queryset.filter(order__client=user)

    @action(detail=False, methods=['GET'])
    def stats(self, request):
        deliveries = self.filter_queryset(self.get_queryset())
        stats = {
            'total': deliveries.count(),
            'in_transit': deliveries.filter(delivery_status=Delivery.DeliveryStatus.in_transit).count(),
            'delivered': deliveries.filter(delivery_status=Delivery.DeliveryStatus.delivered).count(),
        }
        return Response(stats)


class PaymentViewSet(viewsets.ModelViewSet):
    filterset_fields = {
        'id': ['exact'], 'order__id': ['exact'], 'amount': ['exact'], 'payment_method': ['exact'],
        'status': ['exact'], 'payment_date': ['gte', 'lt'],
    }
    pagination_class = ListPagination
    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer
    permission_classes = [AdminWrites]

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if not user.is_superuser:
            if is_courier(user):
                return queryset.none()
            return queryset.filter(order__client=user)

        return filter_by_selected_user(queryset, self.request)

    @action(detail=False, methods=['GET'])
    def stats(self, request):
        payments = self.filter_queryset(self.get_queryset())
        paid = payments.filter(status=Payment.PaymentStatus.paid)
        stats = paid.aggregate(paid_amount=Sum('amount', default=0))
        stats['total'] = payments.count()
        return Response(stats)


class AuthProfileViewSet(GenericViewSet):
    queryset = User.objects.all()

    @action(detail=False, url_path="refresh-totp", methods=['POST'], permission_classes=[IsAuthenticated])
    def refresh_totp(self, request, *args, **kwargs):
        profile = request.user.profile
        random_str = pyotp.random_base32()
        profile.totp_key = random_str
        profile.save(update_fields=['totp_key'])
        request.session['totp_activated'] = False

        k = pyotp.TOTP(profile.totp_key)
        url = k.provisioning_uri(name=request.user.username, issuer_name="Служба доставки")
        return Response({
            "url": url
        })

    @action(detail=False, url_path="validate-totp", methods=['POST'], permission_classes=[IsAuthenticated])
    def validate_totp(self, request, *args, **kwargs):
        class InnerSerializer(serializers.Serializer):
            key = serializers.CharField()

        serializer = InnerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        key = request.user.profile.totp_key
        k = pyotp.TOTP(key) if key else None

        if k and k.verify(serializer.validated_data['key']):
            request.session['totp_activated'] = True
            request.session['totp_timeout'] = time() + 30
            return Response({'status': 'ok'})

        request.session['totp_activated'] = False
        return Response({'status': 'restricted'})

    @action(detail=False, url_path="me", methods=['GET'])
    def get_me(self, request, *args, **kwargs):
        user = request.user
        data = {'is_authenticated': user.is_authenticated}

        if user.is_authenticated:
            profile = getattr(user, 'profile', None)
            data.update({
                "username": user.username,
                "id": user.id,
                "role": profile.role if profile else Profile.Role.undefined,
                "is_superuser": user.is_superuser,
            })

        return Response(data)

    @action(detail=False, url_path="logout", methods=['POST'])
    def logout(self, *args, **kwargs):
        django_logout(self.request)

        return Response()

    @action(detail=False, url_path="login", methods=['POST'])
    def login(self, request, *args, **kwargs):
        username = request.data['username']
        password = request.data['password']
        user = authenticate(username=username, password=password)

        if user is None:
            return Response({'success': False}, status=403)

        django_login(request, user)
        return Response({'success': True})

    @action(detail=False, url_path="register", methods=['POST'])
    def register(self, request):
        class RegisterSerializer(serializers.Serializer):
            username = serializers.CharField(max_length=150, validators=[UnicodeUsernameValidator()])
            password = serializers.CharField(trim_whitespace=False, write_only=True)

        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        username = User.normalize_username(serializer.validated_data['username'])
        password = serializer.validated_data['password']

        try:
            validate_password(password, User(username=username))
        except DjangoValidationError as error:
            raise ValidationError({'password': error.messages}) from error

        try:
            with transaction.atomic():
                user = User.objects.create_user(username=username, password=password)
                user.profile.role = Profile.Role.client
                user.profile.save(update_fields=['role'])
        except IntegrityError:
            if User.objects.filter(username=username).exists():
                raise ValidationError({'username': ['Логин уже занят.']}) from None
            raise

        django_login(request, user)
        return Response({'success': True}, status=201)

    @action(detail=False, url_path="activate_user", methods=['POST'])
    def activate_user(self, *args, **kwargs):
        pass
