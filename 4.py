from django.db.models import Q
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from rest_framework.response import Response


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def list(self, request):
        products = Product.objects.all()

        category = request.GET.get('category')
        if category:
            products = products.filter(category=category)

        search = request.GET.get('search')
        if search:
            products = products.filter(
                Q(name__contains=search) |
                Q(description__contains=search) |
                Q(category__name__contains=search)
            )

        min_price = request.GET.get('min_price')
        if min_price:
            products = products.filter(price__gte=min_price)
        max_price = request.GET.get('max_price')
        if max_price:
            products = products.filter(price__lte=max_price)

        sort = request.GET.get('sort')
        if sort:
            products = products.order_by(sort)

        serializer = self.get_serializer(products, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def update_stock(self, request, pk=None):
        product = self.get_object()
        new_stock = request.data.get('stock')
        product.stock = new_stock
        product.save()
        return Response({'status': 'stock updated', 'stock': product.stock})

    @action(detail=True, methods=['post'])
    def increment_views(self, request, pk=None):
        product = self.get_object()
        product.views += 1
        product.save()
        return Response({'views': product.views})

    @action(detail=False, methods=['get'])
    def featured(self, request):
        products = Product.objects.filter(is_featured=True).all()
        data = []
        for p in products:
            data.append({
                'id': p.id,
                'name': p.name,
                'price': p.price,
                'category': p.category.name,
                'stock': p.stock,
            })
        return Response(data)

    @action(detail=True, methods=['post'])
    def apply_discount(self, request, pk=None):
        product = self.get_object()
        percent = request.data.get('percent', 0)
        product.price = product.price * (1 - percent / 100)
        product.save()
        return Response({'new_price': product.price})