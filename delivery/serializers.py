from rest_framework import serializers
from django.contrib.auth.models import User

from delivery.models import (
    Category,
    Delivery,
    Order,
    OrderItem,
    Payment,
    Product,
    ProductPicture,
    Profile,
)
from delivery.permissions import is_courier


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username']


def with_request_author(validated_data, context):
    request = context.get('request')
    if request is None:
        return validated_data
    return {**validated_data, 'user': request.user}


class ProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True, default=None)
    role_name = serializers.SerializerMethodField()
    email = serializers.EmailField(source='user.email', required=False, allow_blank=True, max_length=254)
    date_joined = serializers.DateTimeField(source='user.date_joined', read_only=True, default=None)

    def get_role_name(self, profile):
        if profile.user and profile.user.is_superuser:
            return 'Администратор'
        return profile.get_role_display()

    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get('request')
        if request and not request.user.is_superuser:
            fields['role'].read_only = True
            fields['bonus_points'].read_only = True
            if not is_courier(request.user):
                fields['is_available'].read_only = True
        return fields

    def create(self, validated_data):
        return super().create(with_request_author(validated_data, self.context))

    def update(self, instance, validated_data):
        instance.name = validated_data.get('name', instance.name)
        instance.phone = validated_data.get('phone', instance.phone)
        instance.role = validated_data.get('role', instance.role)
        instance.bonus_points = validated_data.get('bonus_points', instance.bonus_points)
        instance.is_available = validated_data.get('is_available', instance.is_available)
        instance.save()

        user_data = validated_data.get('user', {})
        if instance.user and 'email' in user_data:
            instance.user.email = user_data['email']
            instance.user.save(update_fields=['email'])

        return instance

    def validate(self, attrs):
        if self.instance is None and Profile.objects.filter(user=self.context['request'].user).exists():
            raise serializers.ValidationError('Профиль этого пользователя уже существует.')
        return attrs

    class Meta:
        model = Profile
        exclude = ['totp_key']
        read_only_fields = ['user']


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = "__all__"


class ProductPictureSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductPicture
        fields = "__all__"


class ProductSerializer(serializers.ModelSerializer):
    pictures = ProductPictureSerializer(many=True, read_only=True)

    class Meta:
        model = Product
        fields = "__all__"


class CheckoutItemSerializer(serializers.Serializer):
    product = serializers.IntegerField(min_value=1)
    quantity = serializers.IntegerField(min_value=1)


class CheckoutSerializer(serializers.Serializer):
    delivery_adress = serializers.CharField()
    comment = serializers.CharField(required=False, allow_blank=True, default='')
    items = CheckoutItemSerializer(many=True, allow_empty=False)


class OrderLineSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source='product.name', default='Товар удалён')

    class Meta:
        model = OrderItem
        fields = ['id', 'name', 'quantity', 'price_at_time']


class OrderSerializer(serializers.ModelSerializer):

    items = serializers.PrimaryKeyRelatedField(many=True, read_only=True)
    delivery = serializers.PrimaryKeyRelatedField(read_only=True)
    delivery_status = serializers.CharField(source='delivery.delivery_status', read_only=True, default=None)
    courier_username = serializers.CharField(source='delivery.courier.username', read_only=True, default=None)
    payment_status = serializers.CharField(read_only=True)
    order_lines = OrderLineSerializer(source='items', many=True, read_only=True)
    client_phone = serializers.CharField(source='client.profile.phone', read_only=True, default='')

    def create(self, validated_data):
        return super().create(with_request_author(validated_data, self.context))

    class Meta:
        model = Order
        fields = "__all__"
        read_only_fields = ['user']


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = "__all__"


class DeliverySerializer(serializers.ModelSerializer):
    courier_username = serializers.CharField(source='courier.username', read_only=True, default=None)
    delivery_adress = serializers.CharField(source='order.delivery_adress', read_only=True, default=None)
    comment = serializers.CharField(source='order.comment', read_only=True, default='')
    client_phone = serializers.CharField(source='order.client.profile.phone', read_only=True, default=None)
    order_lines = OrderLineSerializer(source='order.items', many=True, read_only=True, default=[])

    def validate(self, attrs):
        user = self.context['request'].user

        if not user.is_superuser:
            for field in self.initial_data:
                if field != 'delivery_status':
                    raise serializers.ValidationError(
                        'Курьер может изменить только статус доставки.'
                    )

        if self.instance:
            order = attrs.get('order', self.instance.order)
            courier = attrs.get('courier', self.instance.courier)
            if order == self.instance.order and courier == self.instance.courier:
                return attrs
        else:
            courier = attrs.get('courier')

        if courier:
            if not is_courier(courier):
                raise serializers.ValidationError({
                    'courier': 'Выберите пользователя с ролью курьера.'
                })
            if not courier.profile.is_available:
                raise serializers.ValidationError({'courier': 'Курьер сейчас недоступен.'})

        return attrs

    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get('request')

        if request and not request.user.is_superuser:
            fields['order'].read_only = True
            fields['courier'].read_only = True

        return fields

    def create(self, validated_data):
        return super().create(with_request_author(validated_data, self.context))

    class Meta:
        model = Delivery
        fields = "__all__"
        read_only_fields = ['user']


class PaymentSerializer(serializers.ModelSerializer):
    def create(self, validated_data):
        return super().create(with_request_author(validated_data, self.context))

    class Meta:
        model = Payment
        fields = "__all__"
        read_only_fields = ['user']
