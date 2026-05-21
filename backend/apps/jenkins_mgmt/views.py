import requests as http_requests
from requests.auth import HTTPBasicAuth

from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from apps.accounts.permissions import RBACPermission

from .models import JenkinsInstance
from .serializers import JenkinsInstanceSerializer, JenkinsInstanceReadSerializer


# ────── Jenkins HTTP 辅助 ──────

def _get_instance():
    return JenkinsInstance.objects.filter(is_active=True).first()


def _auth(inst):
    return HTTPBasicAuth(inst.username, inst.password)


def _jenkins_get(path, params=None, timeout=15, raw=False):
    inst = _get_instance()
    if not inst:
        return None, '未配置Jenkins实例'
    try:
        resp = http_requests.get(
            f'{inst.base_url}{path}',
            auth=_auth(inst), params=params, timeout=timeout, verify=False,
        )
        if resp.status_code >= 400:
            return None, f'Jenkins返回 {resp.status_code}: {resp.text[:500]}'
        if raw:
            return resp.text, None
        return resp.json(), None
    except Exception as e:
        return None, str(e)


def _jenkins_post(path, data=None, params=None, timeout=30):
    inst = _get_instance()
    if not inst:
        return None, '未配置Jenkins实例'
    try:
        session = http_requests.Session()
        session.auth = _auth(inst)
        session.verify = False
        # 获取 crumb（必须同一 session 才能通过 CSRF 校验）
        try:
            crumb_resp = session.get(
                f'{inst.base_url}/crumbIssuer/api/json', timeout=10,
            )
            if crumb_resp.status_code == 200:
                crumb = crumb_resp.json()
                session.headers[crumb['crumbRequestField']] = crumb['crumb']
        except:
            pass
        resp = session.post(
            f'{inst.base_url}{path}',
            data=data, params=params, timeout=timeout,
        )
        if resp.status_code >= 400:
            return None, f'Jenkins返回 {resp.status_code}: {resp.text[:500]}'
        return {'status': resp.status_code}, None
    except Exception as e:
        return None, str(e)


# ────── Jenkins 实例配置 ──────

class JenkinsInstanceViewSet(viewsets.ModelViewSet):
    queryset = JenkinsInstance.objects.all()
    permission_classes = [IsAuthenticated, RBACPermission]
    rbac_perms = {
        'list': 'jenkins_view', 'retrieve': 'jenkins_view',
        'create': 'jenkins_edit', 'update': 'jenkins_edit', 'partial_update': 'jenkins_edit',
        'destroy': 'jenkins_edit', 'test': 'jenkins_view',
    }

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return JenkinsInstanceSerializer
        return JenkinsInstanceReadSerializer

    @action(detail=True, methods=['post'])
    def test(self, request, pk=None):
        inst = self.get_object()
        try:
            resp = http_requests.get(
                f'{inst.base_url}/api/json',
                auth=_auth(inst), timeout=10, verify=False,
            )
            if resp.status_code == 200:
                data = resp.json()
                return Response({
                    'status': 'ok',
                    'mode': data.get('mode', ''),
                    'description': data.get('description', ''),
                    'num_executors': data.get('numExecutors', 0),
                })
            return Response({'status': 'error', 'message': resp.text[:500]}, status=400)
        except Exception as e:
            return Response({'status': 'error', 'message': str(e)}, status=400)


# ────── Job 管理 ──────

class JenkinsJobViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated, RBACPermission]
    rbac_perms = {
        'list': 'jenkins_view',
        'retrieve': 'jenkins_view',
        'build': 'jenkins_execute',
        'build_with_params': 'jenkins_execute',
        'stop_build': 'jenkins_execute',
        'build_info': 'jenkins_view',
        'console_output': 'jenkins_view',
        'enable': 'jenkins_edit',
        'disable': 'jenkins_edit',
        'delete_job': 'jenkins_edit',
        'config_xml': 'jenkins_view',
    }

    def list(self, request):
        """获取所有 Job 列表"""
        data, err = _jenkins_get('/api/json', params={
            'tree': 'jobs[name,url,color,description,buildable,inQueue,'
                    'lastBuild[number,result,timestamp,duration],'
                    'lastSuccessfulBuild[number,timestamp],'
                    'lastFailedBuild[number,timestamp],'
                    'healthReport[description,score]]'
        })
        if err:
            return Response({'error': err}, status=400)
        jobs = data.get('jobs', [])
        # 搜索过滤
        search = request.query_params.get('search', '')
        if search:
            search_lower = search.lower()
            jobs = [j for j in jobs if search_lower in j.get('name', '').lower()]
        return Response({'results': jobs, 'count': len(jobs)})

    def retrieve(self, request, pk=None):
        """获取单个 Job 详情"""
        data, err = _jenkins_get(f'/job/{pk}/api/json', params={
            'tree': 'name,url,color,description,buildable,inQueue,'
                    'healthReport[description,score,iconClassName],'
                    'property[parameterDefinitions[name,type,defaultParameterValue[value],choices,description]],'
                    'builds[number,result,timestamp,duration,displayName]{0,20},'
                    'lastBuild[number,result,timestamp,duration],'
                    'lastSuccessfulBuild[number,timestamp],'
                    'lastFailedBuild[number,timestamp],'
                    'nextBuildNumber,concurrentBuild'
        })
        if err:
            return Response({'error': err}, status=400)
        return Response(data)

    @action(detail=True, methods=['post'])
    def build(self, request, pk=None):
        """触发构建（无参数）"""
        _, err = _jenkins_post(f'/job/{pk}/build')
        if err:
            return Response({'error': err}, status=400)
        return Response({'detail': f'已触发构建: {pk}'})

    @action(detail=True, methods=['post'], url_path='build-with-params')
    def build_with_params(self, request, pk=None):
        """触发参数化构建"""
        params = request.data.get('parameters', {})
        _, err = _jenkins_post(f'/job/{pk}/buildWithParameters', params=params)
        if err:
            return Response({'error': err}, status=400)
        return Response({'detail': f'已触发参数化构建: {pk}'})

    @action(detail=True, methods=['get'], url_path='builds/(?P<build_number>[^/.]+)')
    def build_info(self, request, pk=None, build_number=None):
        """获取某次构建详情"""
        data, err = _jenkins_get(f'/job/{pk}/{build_number}/api/json')
        if err:
            return Response({'error': err}, status=400)
        return Response(data)

    @action(detail=True, methods=['get'], url_path='builds/(?P<build_number>[^/.]+)/console')
    def console_output(self, request, pk=None, build_number=None):
        """获取构建控制台日志"""
        text, err = _jenkins_get(f'/job/{pk}/{build_number}/consoleText', raw=True)
        if err:
            return Response({'error': err}, status=400)
        return Response({'output': text})

    @action(detail=True, methods=['post'], url_path='builds/(?P<build_number>[^/.]+)/stop')
    def stop_build(self, request, pk=None, build_number=None):
        """停止构建"""
        _, err = _jenkins_post(f'/job/{pk}/{build_number}/stop')
        if err:
            return Response({'error': err}, status=400)
        return Response({'detail': '已停止构建'})

    @action(detail=True, methods=['post'])
    def enable(self, request, pk=None):
        _, err = _jenkins_post(f'/job/{pk}/enable')
        if err:
            return Response({'error': err}, status=400)
        return Response({'detail': f'{pk} 已启用'})

    @action(detail=True, methods=['post'])
    def disable(self, request, pk=None):
        _, err = _jenkins_post(f'/job/{pk}/disable')
        if err:
            return Response({'error': err}, status=400)
        return Response({'detail': f'{pk} 已禁用'})

    @action(detail=True, methods=['post'], url_path='delete')
    def delete_job(self, request, pk=None):
        _, err = _jenkins_post(f'/job/{pk}/doDelete')
        if err:
            return Response({'error': err}, status=400)
        return Response({'detail': f'{pk} 已删除'})

    @action(detail=True, methods=['get'], url_path='config')
    def config_xml(self, request, pk=None):
        """获取 Job 的 config.xml"""
        text, err = _jenkins_get(f'/job/{pk}/config.xml', raw=True)
        if err:
            return Response({'error': err}, status=400)
        return Response({'config': text})
