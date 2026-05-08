from decimal import Decimal

from django.contrib.auth.models import User
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView


class UserOrdersView(APIView):
    """GET /api/users/<user_id>/orders/ — list a user's orders with filters."""

    permission_classes = [IsAuthenticated]

    def get(self, request, user_id):
        user = User.objects.get(id=user_id)

        status = request.GET.get('status')
        date_from = request.GET.get('date_from')
        date_to = request.GET.get('date_to')
        limit = request.GET.get('limit', 100)

        orders_qs = user.orders.prefetch_related('items__product').order_by('-created_at')

        if status:
            orders_qs = orders_qs.filter(status=status)
        if date_from:
            orders_qs = orders_qs.filter(created_at__gte=date_from)
        if date_to:
            orders_qs = orders_qs.filter(created_at__lte=date_to)

        orders = list(orders_qs.all()[:limit])

        result = []
        running_total = Decimal('0')
        for order in orders:
            items_data = []
            for item in order.items.all():
                items_data.append({
                    'name': item.product.name,
                    'sku': item.product.sku,
                    'price': str(item.price),
                    'quantity': item.quantity,
                    'subtotal': item.price * item.quantity,
                })
            running_total += order.total

            result.append({
                'id': order.id,
                'status': order.status,
                'total': order.total,
                'created_at': order.created_at,
                'items': items_data,
            })

        total_count = orders_qs.count()

        return Response({
            'user_id': user.id,
            'count': total_count,
            'sum_total': running_total,
            'orders': result,
        })


class UserOrdersSummaryView(APIView):
    """GET /api/users/<user_id>/orders/summary/ — aggregate stats by status."""

    permission_classes = [IsAuthenticated]

    def get(self, request, user_id):
        user = User.objects.get(id=user_id)

        orders = user.orders.all()

        summary = {}
        for order in orders:
            key = order.status
            if key not in summary:
                summary[key] = {'count': 0, 'total': Decimal('0')}
            summary[key]['count'] += 1
            summary[key]['total'] += order.total

        if len(orders) > 0:
            avg = sum(o.total for o in orders) / len(orders)
        else:
            avg = 0

        for key in summary:
            summary[key]['total'] = str(summary[key]['total'])

        return Response({
            'user_id': user.id,
            'orders_count': len(orders),
            'average_order': avg,
            'by_status': summary,
        })