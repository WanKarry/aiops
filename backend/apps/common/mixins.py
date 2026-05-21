from django.db.models import Q
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response


class SearchMixin:
    """
    通过 search_fields 类属性自动处理搜索过滤。
    用法: search_fields = ['name', 'ip_address']
    """
    search_fields = []

    def get_queryset(self):
        qs = super().get_queryset()
        search = self.request.query_params.get('search', '')
        if search and self.search_fields:
            q = Q()
            for field in self.search_fields:
                q |= Q(**{f'{field}__icontains': search})
            qs = qs.filter(q)
        return qs


class AllListMixin:
    """
    提供 /all/ 端点，返回不分页的精简列表。
    用法: all_values = ['id', 'name']
    """
    all_values = ['id', 'name']

    @action(detail=False, methods=['get'])
    def all(self, request):
        items = self.queryset.model.objects.all().values(*self.all_values)
        return Response(list(items))


class BatchDeleteMixin:
    """
    提供 /batch-delete/ 端点，支持批量删除。
    """
    @action(detail=False, methods=['post'], url_path='batch-delete')
    def batch_delete(self, request):
        ids = request.data.get('ids', [])
        if not ids:
            return Response({'detail': '请选择要删除的项'}, status=status.HTTP_400_BAD_REQUEST)
        deleted, _ = self.queryset.model.objects.filter(id__in=ids).delete()
        return Response({'deleted': deleted})


class CrudMixin(SearchMixin, AllListMixin, BatchDeleteMixin):
    """组合 Search + AllList + BatchDelete 的便捷 Mixin"""
    pass
