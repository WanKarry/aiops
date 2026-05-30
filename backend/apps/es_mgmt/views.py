import requests as http_requests
import time

from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from apps.accounts.permissions import RBACPermission

from .models import ElasticsearchCluster
from .serializers import ESClusterSerializer, ESClusterReadSerializer


# ────── ES REST 辅助 ──────

def _get_cluster():
    return ElasticsearchCluster.objects.filter(is_active=True).first()


def _es_request(method, path, cluster=None, json_body=None, params=None, timeout=10):
    """向 ES 集群发起请求，依次尝试各节点直到成功"""
    cluster = cluster or _get_cluster()
    if not cluster:
        return None, '未配置 Elasticsearch 集群'
    hosts = cluster.host_list
    auth = (cluster.username, cluster.password) if cluster.username else None
    last_err = ''
    for host in hosts:
        url = f'{host.rstrip("/")}/{path.lstrip("/")}'
        try:
            resp = http_requests.request(
                method, url, json=json_body, params=params,
                auth=auth, timeout=timeout, verify=False
            )
            if resp.status_code < 500:
                return resp.json(), None
            last_err = f'{host}: HTTP {resp.status_code}'
        except Exception as e:
            last_err = f'{host}: {str(e)}'
    return None, last_err


# ────── ES 集群配置 CRUD ──────

class ESClusterViewSet(viewsets.ModelViewSet):
    queryset = ElasticsearchCluster.objects.all()
    permission_classes = [IsAuthenticated, RBACPermission]
    rbac_perms = {
        'list': 'es_view', 'retrieve': 'es_view',
        'create': 'es_edit', 'update': 'es_edit', 'partial_update': 'es_edit',
        'destroy': 'es_edit', 'test': 'es_view',
    }

    def get_serializer_class(self):
        if self.action in ('list', 'retrieve'):
            return ESClusterReadSerializer
        return ESClusterSerializer

    @action(detail=True, methods=['post'])
    def test(self, request, pk=None):
        """测试 ES 集群连接"""
        cluster = self.get_object()
        data, err = _es_request('GET', '/', cluster=cluster)
        if err:
            return Response({'status': 'error', 'message': err}, status=400)
        return Response({
            'status': 'ok',
            'cluster_name': data.get('cluster_name', ''),
            'version': data.get('version', {}).get('number', ''),
        })


# ────── ES 集群管理操作 ──────

class ESManageViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated, RBACPermission]
    rbac_perms = {
        'health': 'es_view',
        'nodes': 'es_view',
        'indices': 'es_view',
        'create_index': 'es_edit',
        'delete_index': 'es_edit',
        'close_index': 'es_edit',
        'open_index': 'es_edit',
        'index_settings': 'es_view',
        'index_mappings': 'es_view',
        'index_docs': 'es_view',
        'search_docs': 'es_view',
        'cluster_settings': 'es_view',
        'shards': 'es_view',
        'tasks': 'es_view',
        'stats': 'es_view',
    }

    @action(detail=False, methods=['get'])
    def health(self, request):
        """集群健康状态"""
        data, err = _es_request('GET', '_cluster/health')
        if err:
            return Response({'error': err}, status=400)
        return Response(data)

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """集群统计信息"""
        data, err = _es_request('GET', '_cluster/stats')
        if err:
            return Response({'error': err}, status=400)
        return Response(data)

    @action(detail=False, methods=['get'])
    def nodes(self, request):
        """节点列表"""
        data, err = _es_request('GET', '_cat/nodes', params={
            'format': 'json',
            'h': 'name,ip,heap.percent,ram.percent,cpu,load_1m,load_5m,load_15m,node.role,master,disk.used_percent,disk.total,disk.used',
        })
        if err:
            return Response({'error': err}, status=400)
        return Response({'results': data})

    @action(detail=False, methods=['get'])
    def indices(self, request):
        """索引列表"""
        show_system = request.query_params.get('system', '0')
        data, err = _es_request('GET', '_cat/indices', params={
            'format': 'json',
            'h': 'index,health,status,pri,rep,docs.count,store.size,uuid',
            's': 'index',
        })
        if err:
            return Response({'error': err}, status=400)
        results = data or []
        if show_system != '1':
            results = [i for i in results if not i.get('index', '').startswith('.')]
        # 搜索过滤
        search = request.query_params.get('search', '')
        if search:
            results = [i for i in results if search.lower() in i.get('index', '').lower()]
        return Response({'results': results, 'count': len(results)})

    @action(detail=False, methods=['post'], url_path='create-index')
    def create_index(self, request):
        """创建索引"""
        index_name = request.data.get('name', '')
        if not index_name:
            return Response({'error': '请提供索引名称'}, status=400)
        settings = request.data.get('settings', {})
        mappings = request.data.get('mappings', {})
        body = {}
        if settings:
            body['settings'] = settings
        if mappings:
            body['mappings'] = mappings
        data, err = _es_request('PUT', index_name, json_body=body if body else None)
        if err:
            return Response({'error': err}, status=400)
        if data and data.get('error'):
            reason = data['error'].get('reason', str(data['error']))
            return Response({'error': reason}, status=400)
        return Response({'detail': f'索引 {index_name} 创建成功'})

    @action(detail=False, methods=['post'], url_path='delete-index')
    def delete_index(self, request):
        """删除索引"""
        index_name = request.data.get('name', '')
        if not index_name:
            return Response({'error': '请提供索引名称'}, status=400)
        data, err = _es_request('DELETE', index_name)
        if err:
            return Response({'error': err}, status=400)
        if data and data.get('error'):
            reason = data['error'].get('reason', str(data['error']))
            return Response({'error': reason}, status=400)
        return Response({'detail': f'索引 {index_name} 已删除'})

    @action(detail=False, methods=['post'], url_path='close-index')
    def close_index(self, request):
        """关闭索引"""
        index_name = request.data.get('name', '')
        if not index_name:
            return Response({'error': '请提供索引名称'}, status=400)
        data, err = _es_request('POST', f'{index_name}/_close')
        if err:
            return Response({'error': err}, status=400)
        if data and data.get('error'):
            reason = data['error'].get('reason', str(data['error']))
            return Response({'error': reason}, status=400)
        return Response({'detail': f'索引 {index_name} 已关闭'})

    @action(detail=False, methods=['post'], url_path='open-index')
    def open_index(self, request):
        """打开索引"""
        index_name = request.data.get('name', '')
        if not index_name:
            return Response({'error': '请提供索引名称'}, status=400)
        data, err = _es_request('POST', f'{index_name}/_open')
        if err:
            return Response({'error': err}, status=400)
        if data and data.get('error'):
            reason = data['error'].get('reason', str(data['error']))
            return Response({'error': reason}, status=400)
        return Response({'detail': f'索引 {index_name} 已打开'})

    @action(detail=False, methods=['get'], url_path='index-settings')
    def index_settings(self, request):
        """获取索引设置"""
        index_name = request.query_params.get('name', '')
        if not index_name:
            return Response({'error': '请提供索引名称'}, status=400)
        data, err = _es_request('GET', f'{index_name}/_settings')
        if err:
            return Response({'error': err}, status=400)
        return Response(data)

    @action(detail=False, methods=['get'], url_path='index-mappings')
    def index_mappings(self, request):
        """获取索引 Mappings"""
        index_name = request.query_params.get('name', '')
        if not index_name:
            return Response({'error': '请提供索引名称'}, status=400)
        data, err = _es_request('GET', f'{index_name}/_mapping')
        if err:
            return Response({'error': err}, status=400)
        return Response(data)

    @action(detail=False, methods=['get'], url_path='index-docs')
    def index_docs(self, request):
        """浏览索引文档"""
        index_name = request.query_params.get('name', '')
        if not index_name:
            return Response({'error': '请提供索引名称'}, status=400)
        size = int(request.query_params.get('size', '20'))
        from_offset = int(request.query_params.get('from', '0'))
        body = {
            'query': {'match_all': {}},
            'size': size,
            'from': from_offset,
        }
        data, err = _es_request('POST', f'{index_name}/_search', json_body=body)
        if err:
            return Response({'error': err}, status=400)
        if data and data.get('error'):
            reason = data['error'].get('reason', str(data['error']))
            return Response({'error': reason}, status=400)
        hits = data.get('hits', {})
        return Response({
            'total': hits.get('total', {}).get('value', 0) if isinstance(hits.get('total'), dict) else hits.get('total', 0),
            'results': [{'_id': h['_id'], **h.get('_source', {})} for h in hits.get('hits', [])],
        })

    @action(detail=False, methods=['post'], url_path='search-docs')
    def search_docs(self, request):
        """搜索索引文档（支持 DSL）"""
        index_name = request.data.get('name', '')
        if not index_name:
            return Response({'error': '请提供索引名称'}, status=400)
        query_dsl = request.data.get('query', {'match_all': {}})
        size = int(request.data.get('size', 20))
        from_offset = int(request.data.get('from', 0))
        body = {
            'query': query_dsl,
            'size': size,
            'from': from_offset,
        }
        data, err = _es_request('POST', f'{index_name}/_search', json_body=body)
        if err:
            return Response({'error': err}, status=400)
        if data and data.get('error'):
            reason = data['error'].get('reason', str(data['error']))
            return Response({'error': reason}, status=400)
        hits = data.get('hits', {})
        return Response({
            'total': hits.get('total', {}).get('value', 0) if isinstance(hits.get('total'), dict) else hits.get('total', 0),
            'results': [{'_id': h['_id'], **h.get('_source', {})} for h in hits.get('hits', [])],
        })

    @action(detail=False, methods=['get'], url_path='cluster-settings')
    def cluster_settings(self, request):
        """集群设置"""
        data, err = _es_request('GET', '_cluster/settings', params={'include_defaults': 'true', 'flat_settings': 'true'})
        if err:
            return Response({'error': err}, status=400)
        return Response(data)

    @action(detail=False, methods=['get'])
    def shards(self, request):
        """分片分布"""
        index_name = request.query_params.get('name', '')
        path = f'_cat/shards/{index_name}' if index_name else '_cat/shards'
        data, err = _es_request('GET', path, params={
            'format': 'json',
            'h': 'index,shard,prirep,state,docs,store,node,unassigned.reason',
            's': 'index,shard',
        })
        if err:
            return Response({'error': err}, status=400)
        results = data or []
        if not index_name:
            results = [s for s in results if not s.get('index', '').startswith('.')]
        return Response({'results': results})

    @action(detail=False, methods=['get'])
    def tasks(self, request):
        """正在执行的任务"""
        data, err = _es_request('GET', '_tasks', params={'detailed': 'true', 'group_by': 'parents'})
        if err:
            return Response({'error': err}, status=400)
        return Response(data)


# ────── Kibana 辅助 ──────

def _kibana_request(method, path, params=None, json_body=None, timeout=10):
    """向 Kibana 发起 API 请求"""
    cluster = _get_cluster()
    if not cluster or not cluster.kibana_url:
        return None, '未配置 Kibana 地址'
    base = cluster.kibana_url.rstrip('/')
    url = f'{base}/{path.lstrip("/")}'
    headers = {'kbn-xsrf': 'true'}
    auth = (cluster.username, cluster.password) if cluster.username else None
    try:
        resp = http_requests.request(
            method, url, json=json_body, params=params,
            headers=headers, auth=auth, timeout=timeout, verify=False
        )
        if resp.status_code < 400:
            return resp.json(), None
        return None, f'Kibana HTTP {resp.status_code}: {resp.text[:200]}'
    except Exception as e:
        return None, str(e)


class KibanaViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated, RBACPermission]
    rbac_perms = {
        'info': 'es_view',
        'dashboards': 'es_view',
        'visualizations': 'es_view',
        'index_patterns': 'es_view',
        'searches': 'es_view',
        'all_objects': 'es_view',
    }

    @action(detail=False, methods=['get'])
    def info(self, request):
        """获取 Kibana 连接信息和状态"""
        cluster = _get_cluster()
        if not cluster or not cluster.kibana_url:
            return Response({'error': '未配置 Kibana 地址'}, status=400)
        kibana_url = cluster.kibana_url.rstrip('/')
        try:
            headers = {'kbn-xsrf': 'true'}
            auth = (cluster.username, cluster.password) if cluster.username else None
            resp = http_requests.get(f'{kibana_url}/api/status',
                                      headers=headers, auth=auth, timeout=5, verify=False)
            data = resp.json()
            return Response({
                'url': kibana_url,
                'name': data.get('name', ''),
                'version': data.get('version', {}).get('number', ''),
                'status': data.get('status', {}).get('overall', {}).get('state', 'unknown'),
            })
        except Exception as e:
            return Response({'url': kibana_url, 'error': str(e)}, status=400)

    @action(detail=False, methods=['get'])
    def dashboards(self, request):
        """列出 Kibana 仪表盘"""
        per_page = request.query_params.get('per_page', '100')
        search = request.query_params.get('search', '')
        params = {'type': 'dashboard', 'per_page': per_page}
        if search:
            params['search'] = search
        data, err = _kibana_request('GET', 'api/saved_objects/_find', params=params)
        if err:
            return Response({'error': err}, status=400)
        results = []
        for obj in data.get('saved_objects', []):
            attrs = obj.get('attributes', {})
            results.append({
                'id': obj['id'],
                'title': attrs.get('title', ''),
                'description': attrs.get('description', ''),
                'updated_at': obj.get('updated_at', ''),
                'type': 'dashboard',
            })
        return Response({'results': results, 'total': data.get('total', 0)})

    @action(detail=False, methods=['get'])
    def visualizations(self, request):
        """列出 Kibana 可视化"""
        per_page = request.query_params.get('per_page', '100')
        search = request.query_params.get('search', '')
        params = {'type': 'visualization', 'per_page': per_page}
        if search:
            params['search'] = search
        data, err = _kibana_request('GET', 'api/saved_objects/_find', params=params)
        if err:
            return Response({'error': err}, status=400)
        results = []
        for obj in data.get('saved_objects', []):
            attrs = obj.get('attributes', {})
            results.append({
                'id': obj['id'],
                'title': attrs.get('title', ''),
                'description': attrs.get('description', ''),
                'type': attrs.get('visState', ''),
                'updated_at': obj.get('updated_at', ''),
            })
        return Response({'results': results, 'total': data.get('total', 0)})

    @action(detail=False, methods=['get'], url_path='index-patterns')
    def index_patterns(self, request):
        """列出 Kibana 索引模式"""
        data, err = _kibana_request('GET', 'api/saved_objects/_find',
                                     params={'type': 'index-pattern', 'per_page': '100'})
        if err:
            return Response({'error': err}, status=400)
        results = []
        for obj in data.get('saved_objects', []):
            attrs = obj.get('attributes', {})
            results.append({
                'id': obj['id'],
                'title': attrs.get('title', ''),
                'time_field': attrs.get('timeFieldName', ''),
            })
        return Response({'results': results, 'total': data.get('total', 0)})

    @action(detail=False, methods=['get'])
    def searches(self, request):
        """列出 Kibana 已保存的搜索"""
        data, err = _kibana_request('GET', 'api/saved_objects/_find',
                                     params={'type': 'search', 'per_page': '100'})
        if err:
            return Response({'error': err}, status=400)
        results = []
        for obj in data.get('saved_objects', []):
            attrs = obj.get('attributes', {})
            results.append({
                'id': obj['id'],
                'title': attrs.get('title', ''),
                'description': attrs.get('description', ''),
            })
        return Response({'results': results, 'total': data.get('total', 0)})

    @action(detail=False, methods=['get'], url_path='all-objects')
    def all_objects(self, request):
        """聚合所有 Kibana 对象（仪表盘+可视化+搜索）"""
        cluster = _get_cluster()
        if not cluster or not cluster.kibana_url:
            return Response({'error': '未配置 Kibana 地址'}, status=400)
        all_results = []
        for obj_type, label in [('dashboard', '仪表盘'), ('visualization', '可视化'), ('search', '已保存搜索')]:
            data, err = _kibana_request('GET', 'api/saved_objects/_find',
                                         params={'type': obj_type, 'per_page': '200'})
            if data:
                for obj in data.get('saved_objects', []):
                    attrs = obj.get('attributes', {})
                    all_results.append({
                        'id': obj['id'],
                        'title': attrs.get('title', ''),
                        'description': attrs.get('description', ''),
                        'obj_type': obj_type,
                        'type_label': label,
                        'updated_at': obj.get('updated_at', ''),
                    })
        return Response({
            'results': all_results,
            'total': len(all_results),
            'kibana_url': cluster.kibana_url.rstrip('/'),
        })
