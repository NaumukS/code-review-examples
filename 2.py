from decimal import Decimal

from django.conf import settings
from django.core.mail import send_mail
from django.db import models

from payments import PaymentGateway


class Order(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('shipped', 'Shipped'),
        ('cancelled', 'Cancelled'),
    )

    user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='orders')
    status = models.CharField(max_length=20, default='pending')
    total = models.DecimalField(max_digits=10, decimal_places=2)
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def calculate_total(self):
        total = Decimal('0')
        for item in self.items.all():
            total += item.price * item.quantity
        total -= self.discount
        self.total = total
        self.save()
        return total

    def apply_discount(self, amount):
        self.discount = amount
        self.save()
        self.calculate_total()

    def process_payment(self, payment_method):
        gateway = PaymentGateway(api_key=settings.PAYMENT_API_KEY)
        result = gateway.charge(self.total, payment_method)

        if result['success']:
            self.status = 'paid'
            self.save()

            send_mail(
                'Order Confirmation',
                f'Your order #{self.id} for {self.total} has been confirmed',
                'noreply@example.com',
                [self.user.email],
            )

            for item in self.items.all():
                product = item.product
                product.stock -= item.quantity
                product.save()

        return result

    def clone(self):
        new = self
        new.pk = None
        new.status = 'pending'
        new.save()
        for item in self.items.all():
            item.pk = None
            item.order = new
            item.save()
        return new

    def __str__(self):
        return f'Order #{self.id} ({self.status})'


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('Product', on_delete=models.SET_NULL, null=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.IntegerField()

    def get_subtotal(self):
        return self.price * self.quantity


def update_order_status(order_ids, new_status):
    for order_id in order_ids:
        order = Order.objects.get(id=order_id)
        order.status = new_status
        order.save()