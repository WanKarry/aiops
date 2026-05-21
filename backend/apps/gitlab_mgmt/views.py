import requests as http_requests
from urllib.parse import quote

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from apps.accounts.permissions import RBACPermission

from .models import GitLabInstance
from .serializers import GitLabInstanceSerializer, GitLabInstanceReadSerializer


def _get_instance():
    """获取当前启用的 GitLab 实例"""
    return GitLabInstance.objects.filter(is_active=True).first()


def _gitlab_get(path, params=None, timeout=15):
    """向 GitLab API 发起 GET 请求"""
    inst = _get_instance()
    if not inst:
        return None, '未配置GitLab实例'
    headers = {'PRIVATE-TOKEN': inst.private_token}
    try:
        resp = http_requests.get(
            f'{inst.api_url}{path}',
            headers=headers, params=params, timeout=timeout, verify=False,
        )
        if resp.status_code >= 400:
            return None, resp.json().get('message', resp.text)
        total = resp.headers.get('X-Total')
        return {'data': resp.json(), 'total': int(total) if total else None}, None
    except Exception as e:
        return None, str(e)


def _gitlab_post(path, data=None, timeout=15):
    inst = _get_instance()
    if not inst:
        return None, '未配置GitLab实例'
    headers = {'PRIVATE-TOKEN': inst.private_token}
    try:
        resp = http_requests.post(
            f'{inst.api_url}{path}',
            headers=headers, json=data, timeout=timeout, verify=False,
        )
        if resp.status_code >= 400:
            return None, resp.json().get('message', resp.text)
        return resp.json(), None
    except Exception as e:
        return None, str(e)


def _gitlab_delete(path, timeout=15):
    inst = _get_instance()
    if not inst:
        return None, '未配置GitLab实例'
    headers = {'PRIVATE-TOKEN': inst.private_token}
    try:
        resp = http_requests.delete(
            f'{inst.api_url}{path}',
            headers=headers, timeout=timeout, verify=False,
        )
        if resp.status_code >= 400:
            return None, resp.json().get('message', resp.text)
        return True, None
    except Exception as e:
        return None, str(e)


def _gitlab_put(path, data=None, timeout=15):
    inst = _get_instance()
    if not inst:
        return None, '未配置GitLab实例'
    headers = {'PRIVATE-TOKEN': inst.private_token}
    try:
        resp = http_requests.put(
            f'{inst.api_url}{path}',
            headers=headers, json=data, timeout=timeout, verify=False,
        )
        if resp.status_code >= 400:
            return None, resp.json().get('message', resp.text)
        return resp.json(), None
    except Exception as e:
        return None, str(e)


# ────── GitLab 实例配置 ──────

class GitLabInstanceViewSet(viewsets.ModelViewSet):
    queryset = GitLabInstance.objects.all()
    permission_classes = [IsAuthenticated, RBACPermission]
    rbac_perms = {
        'list': 'gitlab_view', 'retrieve': 'gitlab_view',
        'create': 'gitlab_edit', 'update': 'gitlab_edit', 'partial_update': 'gitlab_edit',
        'destroy': 'gitlab_edit', 'test': 'gitlab_view',
    }

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return GitLabInstanceSerializer
        return GitLabInstanceReadSerializer

    @action(detail=True, methods=['post'])
    def test(self, request, pk=None):
        inst = self.get_object()
        headers = {'PRIVATE-TOKEN': inst.private_token}
        try:
            resp = http_requests.get(
                f'{inst.api_url}/version',
                headers=headers, timeout=10, verify=False,
            )
            if resp.status_code == 200:
                return Response({'status': 'ok', 'version': resp.json()})
            return Response({'status': 'error', 'message': resp.text}, status=400)
        except Exception as e:
            return Response({'status': 'error', 'message': str(e)}, status=400)


# ────── 项目 ──────

class GitLabProjectViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated, RBACPermission]
    rbac_perms = {
        'list': 'gitlab_view', 'retrieve': 'gitlab_view',
        'create': 'gitlab_edit', 'destroy': 'gitlab_edit',
    }

    def list(self, request):
        page = request.query_params.get('page', 1)
        per_page = request.query_params.get('per_page', 20)
        search = request.query_params.get('search', '')
        params = {
            'page': page, 'per_page': per_page,
            'order_by': 'updated_at', 'sort': 'desc',
        }
        if search:
            params['search'] = search
        result, err = _gitlab_get('/projects', params=params)
        if err:
            return Response({'error': err}, status=400)
        return Response({'results': result['data'], 'count': result['total']})

    def retrieve(self, request, pk=None):
        result, err = _gitlab_get(f'/projects/{pk}')
        if err:
            return Response({'error': err}, status=400)
        return Response(result['data'])

    def create(self, request):
        data = {
            'name': request.data.get('name'),
            'description': request.data.get('description', ''),
            'visibility': request.data.get('visibility', 'private'),
            'initialize_with_readme': request.data.get('initialize_with_readme', True),
        }
        namespace_id = request.data.get('namespace_id')
        if namespace_id:
            data['namespace_id'] = namespace_id
        result, err = _gitlab_post('/projects', data=data)
        if err:
            return Response({'error': err}, status=400)
        return Response(result, status=201)

    def destroy(self, request, pk=None):
        _, err = _gitlab_delete(f'/projects/{pk}')
        if err:
            return Response({'error': err}, status=400)
        return Response({'message': '项目已删除'})

    @action(detail=True, methods=['get'])
    def branches(self, request, pk=None):
        page = request.query_params.get('page', 1)
        search = request.query_params.get('search', '')
        params = {'page': page, 'per_page': 20}
        if search:
            params['search'] = search
        result, err = _gitlab_get(f'/projects/{pk}/repository/branches', params=params)
        if err:
            return Response({'error': err}, status=400)
        return Response({'results': result['data'], 'count': result['total']})

    @action(detail=True, methods=['post'], url_path='branches/create')
    def create_branch(self, request, pk=None):
        data = {
            'branch': request.data.get('branch'),
            'ref': request.data.get('ref', 'main'),
        }
        result, err = _gitlab_post(f'/projects/{pk}/repository/branches', data=data)
        if err:
            return Response({'error': err}, status=400)
        return Response(result, status=201)

    @action(detail=True, methods=['delete'], url_path='branches/(?P<branch_name>.+)/delete')
    def delete_branch(self, request, pk=None, branch_name=None):
        encoded = quote(branch_name, safe='')
        _, err = _gitlab_delete(f'/projects/{pk}/repository/branches/{encoded}')
        if err:
            return Response({'error': err}, status=400)
        return Response({'message': '分支已删除'})

    @action(detail=True, methods=['get'])
    def commits(self, request, pk=None):
        page = request.query_params.get('page', 1)
        ref = request.query_params.get('ref', '')
        params = {'page': page, 'per_page': 20}
        if ref:
            params['ref_name'] = ref
        result, err = _gitlab_get(f'/projects/{pk}/repository/commits', params=params)
        if err:
            return Response({'error': err}, status=400)
        return Response({'results': result['data'], 'count': result['total']})

    @action(detail=True, methods=['get'], url_path='merge-requests')
    def merge_requests(self, request, pk=None):
        page = request.query_params.get('page', 1)
        state = request.query_params.get('state', 'opened')
        params = {'page': page, 'per_page': 20, 'state': state}
        result, err = _gitlab_get(f'/projects/{pk}/merge_requests', params=params)
        if err:
            return Response({'error': err}, status=400)
        return Response({'results': result['data'], 'count': result['total']})

    @action(detail=True, methods=['post'], url_path='merge-requests/create')
    def create_merge_request(self, request, pk=None):
        data = {
            'title': request.data.get('title'),
            'source_branch': request.data.get('source_branch'),
            'target_branch': request.data.get('target_branch', 'main'),
            'description': request.data.get('description', ''),
        }
        result, err = _gitlab_post(f'/projects/{pk}/merge_requests', data=data)
        if err:
            return Response({'error': err}, status=400)
        return Response(result, status=201)

    @action(detail=True, methods=['get'])
    def pipelines(self, request, pk=None):
        page = request.query_params.get('page', 1)
        params = {'page': page, 'per_page': 20}
        ref = request.query_params.get('ref', '')
        if ref:
            params['ref'] = ref
        result, err = _gitlab_get(f'/projects/{pk}/pipelines', params=params)
        if err:
            return Response({'error': err}, status=400)
        return Response({'results': result['data'], 'count': result['total']})

    @action(detail=True, methods=['get'], url_path='repo-tree')
    def repo_tree(self, request, pk=None):
        path = request.query_params.get('path', '')
        ref = request.query_params.get('ref', 'main')
        page = request.query_params.get('page', 1)
        params = {'path': path, 'ref': ref, 'page': page, 'per_page': 100}
        result, err = _gitlab_get(f'/projects/{pk}/repository/tree', params=params)
        if err:
            return Response({'error': err}, status=400)
        return Response({'results': result['data']})

    @action(detail=True, methods=['get'], url_path='file-content')
    def file_content(self, request, pk=None):
        file_path = request.query_params.get('path', '')
        ref = request.query_params.get('ref', 'main')
        if not file_path:
            return Response({'error': '请指定文件路径'}, status=400)
        encoded = quote(file_path, safe='')
        result, err = _gitlab_get(f'/projects/{pk}/repository/files/{encoded}', params={'ref': ref})
        if err:
            return Response({'error': err}, status=400)
        return Response(result['data'])

    @action(detail=True, methods=['get'])
    def members(self, request, pk=None):
        result, err = _gitlab_get(f'/projects/{pk}/members/all', params={'per_page': 100})
        if err:
            return Response({'error': err}, status=400)
        return Response({'results': result['data']})

    @action(detail=True, methods=['get'])
    def tags(self, request, pk=None):
        page = request.query_params.get('page', 1)
        result, err = _gitlab_get(f'/projects/{pk}/repository/tags', params={'page': page, 'per_page': 20})
        if err:
            return Response({'error': err}, status=400)
        return Response({'results': result['data'], 'count': result['total']})
