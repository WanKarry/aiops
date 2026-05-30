import requests as http_requests
from io import BytesIO
import base64
import time

from django.http import HttpResponse
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from apps.accounts.permissions import RBACPermission

from .models import ZabbixInstance
from .serializers import ZabbixInstanceSerializer, ZabbixInstanceReadSerializer


# ────── Zabbix JSON-RPC 辅助 ──────

def _get_instance():
    return ZabbixInstance.objects.filter(is_active=True).first()


def _zabbix_login(inst):
    """获取 Zabbix auth token"""
    payload = {
        'jsonrpc': '2.0',
        'method': 'user.login',
        'params': {'username': inst.username, 'password': inst.password},
        'id': 1,
    }
    try:
        resp = http_requests.post(inst.api_url, json=payload, timeout=10, verify=False)
        data = resp.json()
        if 'result' in data:
            return data['result'], None
        # Zabbix < 6.4 uses 'user'/'password' param names
        payload['params'] = {'user': inst.username, 'password': inst.password}
        resp = http_requests.post(inst.api_url, json=payload, timeout=10, verify=False)
        data = resp.json()
        if 'result' in data:
            return data['result'], None
        return None, data.get('error', {}).get('data', '登录失败')
    except Exception as e:
        return None, str(e)


_NO_AUTH = object()


def _zabbix_call(method, params=None, auth_token=None):
    """调用 Zabbix JSON-RPC。auth_token=_NO_AUTH 表示不需要认证。"""
    inst = _get_instance()
    if not inst:
        return None, '未配置Zabbix实例'
    need_auth = auth_token is not _NO_AUTH
    if need_auth and not auth_token:
        auth_token, err = _zabbix_login(inst)
        if err:
            return None, err
    payload = {
        'jsonrpc': '2.0',
        'method': method,
        'params': params or {},
        'id': 1,
    }
    if need_auth and auth_token:
        payload['auth'] = auth_token
    try:
        resp = http_requests.post(inst.api_url, json=payload, timeout=15, verify=False)
        data = resp.json()
        if 'error' in data:
            return None, data['error'].get('data', data['error'].get('message', '未知错误'))
        return data.get('result'), None
    except Exception as e:
        return None, str(e)


# ────── Zabbix 实例配置 ──────

class ZabbixInstanceViewSet(viewsets.ModelViewSet):
    queryset = ZabbixInstance.objects.all()
    permission_classes = [IsAuthenticated, RBACPermission]
    rbac_perms = {
        'list': 'zabbix_view', 'retrieve': 'zabbix_view',
        'create': 'zabbix_edit', 'update': 'zabbix_edit', 'partial_update': 'zabbix_edit',
        'destroy': 'zabbix_edit', 'test': 'zabbix_view',
    }

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return ZabbixInstanceSerializer
        return ZabbixInstanceReadSerializer

    @action(detail=True, methods=['post'])
    def test(self, request, pk=None):
        inst = self.get_object()
        token, err = _zabbix_login(inst)
        if err:
            return Response({'status': 'error', 'message': err}, status=400)
        # 获取 Zabbix 版本
        result, err = _zabbix_call('apiinfo.version', auth_token=_NO_AUTH)
        version = result if not err else '未知'
        return Response({'status': 'ok', 'version': version})


# ────── Zabbix 主机管理 ──────

class ZabbixHostViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated, RBACPermission]
    rbac_perms = {
        'list': 'zabbix_view',
        'retrieve': 'zabbix_view',
        'search': 'zabbix_view',
        'graphs': 'zabbix_view',
        'graph_image': 'zabbix_view',
        'link_host': 'zabbix_edit',
        'unlink_host': 'zabbix_edit',
        'items': 'zabbix_view',
        'history': 'zabbix_view',
        'hostgroups': 'zabbix_view',
        'create_host': 'zabbix_edit',
        'delete_hosts': 'zabbix_edit',
        'sync_to_zabbix': 'zabbix_edit',
        'sync_from_zabbix': 'zabbix_edit',
        'problems': 'zabbix_view',
        'latest_data': 'zabbix_view',
        'toggle_status': 'zabbix_edit',
    }

    def list(self, request):
        """获取 Zabbix 所有主机"""
        params = {
            'output': ['hostid', 'host', 'name', 'status', 'available',
                       'description', 'snmp_available'],
            'selectInterfaces': ['ip', 'port', 'type'],
            'selectGroups': ['groupid', 'name'],
            'sortfield': 'host',
        }
        search_name = request.query_params.get('search', '')
        if search_name:
            params['search'] = {'host': search_name, 'name': search_name}
            params['searchByAny'] = True
        result, err = _zabbix_call('host.get', params)
        if err:
            return Response({'error': err}, status=400)
        return Response({'results': result, 'count': len(result)})

    def retrieve(self, request, pk=None):
        """获取单个 Zabbix 主机详情"""
        params = {
            'output': 'extend',
            'hostids': [pk],
            'selectInterfaces': 'extend',
            'selectGroups': ['groupid', 'name'],
            'selectParentTemplates': ['templateid', 'name'],
        }
        result, err = _zabbix_call('host.get', params)
        if err:
            return Response({'error': err}, status=400)
        if not result:
            return Response({'error': '主机不存在'}, status=404)
        return Response(result[0])

    @action(detail=False, methods=['get'])
    def search(self, request):
        """根据 IP 搜索 Zabbix 主机"""
        ip = request.query_params.get('ip', '')
        if not ip:
            return Response({'error': '请提供ip参数'}, status=400)
        params = {
            'output': ['hostid', 'host', 'name', 'status'],
            'filter': {'ip': ip},
            'selectInterfaces': ['ip', 'port'],
        }
        # 通过 interface 搜索
        params_by_iface = {
            'output': ['hostid', 'host', 'name', 'status'],
            'selectInterfaces': ['ip', 'port'],
        }
        result, err = _zabbix_call('host.get', params_by_iface)
        if err:
            return Response({'error': err}, status=400)
        # 过滤出含此 IP 的主机
        matched = []
        for h in result:
            for iface in h.get('interfaces', []):
                if iface.get('ip') == ip:
                    matched.append(h)
                    break
        return Response({'results': matched})

    @action(detail=True, methods=['get'])
    def graphs(self, request, pk=None):
        """获取主机的图形列表"""
        params = {
            'output': ['graphid', 'name', 'width', 'height', 'graphtype'],
            'hostids': [pk],
            'sortfield': 'name',
        }
        result, err = _zabbix_call('graph.get', params)
        if err:
            return Response({'error': err}, status=400)
        return Response({'results': result})

    @action(detail=False, methods=['get'], url_path='graph-image/(?P<graph_id>[^/.]+)')
    def graph_image(self, request, graph_id=None):
        """获取 Zabbix 图形图片（通过 chart2.php）"""
        inst = _get_instance()
        if not inst:
            return Response({'error': '未配置Zabbix实例'}, status=400)
        base_url = inst.url.rstrip('/')
        period = request.query_params.get('period', '3600')  # 默认1小时
        width = request.query_params.get('width', '900')
        height = request.query_params.get('height', '200')

        try:
            # 先登录获取 session cookie
            session = http_requests.Session()
            login_url = f'{base_url}/index.php'
            login_data = {
                'name': inst.username,
                'password': inst.password,
                'enter': 'Sign in',
                'autologin': '1',
            }
            session.post(login_url, data=login_data, timeout=10, verify=False)

            # 请求图形
            graph_url = f'{base_url}/chart2.php'
            params = {
                'graphid': graph_id,
                'period': period,
                'width': width,
                'height': height,
            }
            resp = session.get(graph_url, params=params, timeout=15, verify=False)
            if resp.status_code == 200 and 'image' in resp.headers.get('Content-Type', ''):
                # 返回 base64 编码图片
                img_b64 = base64.b64encode(resp.content).decode()
                return Response({
                    'image': f'data:image/png;base64,{img_b64}',
                    'graph_id': graph_id,
                })
            return Response({'error': f'获取图形失败: {resp.status_code}'}, status=400)
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    @action(detail=True, methods=['get'])
    def items(self, request, pk=None):
        """获取主机的监控项"""
        params = {
            'output': ['itemid', 'name', 'key_', 'lastvalue', 'units', 'lastclock', 'value_type'],
            'hostids': [pk],
            'sortfield': 'name',
            'limit': 200,
        }
        search_key = request.query_params.get('search', '')
        if search_key:
            params['search'] = {'name': search_key, 'key_': search_key}
            params['searchByAny'] = True
        result, err = _zabbix_call('item.get', params)
        if err:
            return Response({'error': err}, status=400)
        return Response({'results': result})

    @action(detail=True, methods=['get'])
    def history(self, request, pk=None):
        """获取监控项历史数据"""
        item_id = request.query_params.get('item_id', '')
        if not item_id:
            return Response({'error': '请提供 item_id 参数'}, status=400)
        history_type = request.query_params.get('history', '0')
        time_from = request.query_params.get('time_from', str(int(time.time()) - 3600))
        limit = request.query_params.get('limit', '500')
        params = {
            'output': 'extend',
            'itemids': [item_id],
            'history': int(history_type),
            'time_from': int(time_from),
            'sortfield': 'clock',
            'sortorder': 'ASC',
            'limit': int(limit),
        }
        result, err = _zabbix_call('history.get', params)
        if err:
            return Response({'error': err}, status=400)
        return Response({'results': result})

    @action(detail=False, methods=['post'], url_path='link-host')
    def link_host(self, request):
        """关联 CMDB 主机到 Zabbix 主机"""
        from apps.cmdb.models import Host
        cmdb_host_id = request.data.get('cmdb_host_id')
        zabbix_host_id = request.data.get('zabbix_host_id')
        if not cmdb_host_id or not zabbix_host_id:
            return Response({'error': '请提供 cmdb_host_id 和 zabbix_host_id'}, status=400)
        try:
            host = Host.objects.get(pk=cmdb_host_id)
            host.zabbix_host_id = str(zabbix_host_id)
            host.save(update_fields=['zabbix_host_id'])
            return Response({'detail': '关联成功', 'zabbix_host_id': zabbix_host_id})
        except Host.DoesNotExist:
            return Response({'error': 'CMDB主机不存在'}, status=404)

    @action(detail=False, methods=['post'], url_path='unlink-host')
    def unlink_host(self, request):
        """取消 CMDB 主机与 Zabbix 的关联"""
        from apps.cmdb.models import Host
        cmdb_host_id = request.data.get('cmdb_host_id')
        if not cmdb_host_id:
            return Response({'error': '请提供 cmdb_host_id'}, status=400)
        try:
            host = Host.objects.get(pk=cmdb_host_id)
            host.zabbix_host_id = ''
            host.save(update_fields=['zabbix_host_id'])
            return Response({'detail': '已取消关联'})
        except Host.DoesNotExist:
            return Response({'error': 'CMDB主机不存在'}, status=404)

    @action(detail=False, methods=['get'])
    def hostgroups(self, request):
        """获取 Zabbix 主机组列表"""
        params = {
            'output': ['groupid', 'name'],
            'sortfield': 'name',
        }
        result, err = _zabbix_call('hostgroup.get', params)
        if err:
            return Response({'error': err}, status=400)
        return Response({'results': result})

    @action(detail=False, methods=['post'], url_path='create-host')
    def create_host(self, request):
        """在 Zabbix 中创建主机"""
        host = request.data.get('host', '')
        name = request.data.get('name', '') or host
        ip = request.data.get('ip', '')
        groups = request.data.get('groups', [])
        if not host or not ip or not groups:
            return Response({'error': '请提供 host、ip 和 groups'}, status=400)
        params = {
            'host': host,
            'name': name,
            'interfaces': [{
                'type': 1,
                'main': 1,
                'useip': 1,
                'ip': ip,
                'dns': '',
                'port': '10050',
            }],
            'groups': [{'groupid': str(gid)} for gid in groups],
        }
        result, err = _zabbix_call('host.create', params)
        if err:
            return Response({'error': err}, status=400)
        hostids = result.get('hostids', [])
        return Response({'detail': '创建成功', 'hostids': hostids})

    @action(detail=False, methods=['post'], url_path='sync-to-zabbix')
    def sync_to_zabbix(self, request):
        """将 CMDB 主机同步到 Zabbix（未在 Zabbix 中的主机会被创建）"""
        from apps.cmdb.models import Host
        group_id = request.data.get('group_id')
        if not group_id:
            return Response({'error': '请选择要加入的 Zabbix 主机组'}, status=400)
        cmdb_host_ids = request.data.get('host_ids', [])
        if cmdb_host_ids:
            cmdb_hosts = Host.objects.filter(pk__in=cmdb_host_ids)
        else:
            cmdb_hosts = Host.objects.all()
        created = []
        skipped = []
        errors = []
        for h in cmdb_hosts:
            if h.zabbix_host_id:
                skipped.append(h.hostname)
                continue
            params = {
                'host': h.hostname,
                'name': f'{h.hostname}({h.ip_address})',
                'interfaces': [{
                    'type': 1, 'main': 1, 'useip': 1,
                    'ip': str(h.ip_address), 'dns': '', 'port': '10050',
                }],
                'groups': [{'groupid': str(group_id)}],
            }
            result, err = _zabbix_call('host.create', params)
            if err:
                errors.append(f'{h.hostname}: {err}')
            else:
                hostids = result.get('hostids', [])
                if hostids:
                    h.zabbix_host_id = hostids[0]
                    h.save(update_fields=['zabbix_host_id'])
                    created.append(h.hostname)
        return Response({
            'detail': f'同步完成: 创建 {len(created)} 台, 跳过 {len(skipped)} 台, 失败 {len(errors)} 台',
            'created': created, 'skipped': skipped, 'errors': errors,
        })

    @action(detail=False, methods=['post'], url_path='sync-from-zabbix')
    def sync_from_zabbix(self, request):
        """将 Zabbix 主机同步到 CMDB（未在 CMDB 中的主机会被创建）"""
        from apps.cmdb.models import Host
        params = {
            'output': ['hostid', 'host', 'name', 'status'],
            'selectInterfaces': ['ip', 'port', 'type'],
        }
        result, err = _zabbix_call('host.get', params)
        if err:
            return Response({'error': err}, status=400)
        created = []
        skipped = []
        for zbx_host in result:
            ip = ''
            for iface in zbx_host.get('interfaces', []):
                if iface.get('ip') and iface['ip'] != '127.0.0.1':
                    ip = iface['ip']
                    break
            if not ip:
                for iface in zbx_host.get('interfaces', []):
                    if iface.get('ip'):
                        ip = iface['ip']
                        break
            if not ip:
                skipped.append(zbx_host['host'])
                continue
            existing = Host.objects.filter(ip_address=ip).first()
            if existing:
                if not existing.zabbix_host_id:
                    existing.zabbix_host_id = zbx_host['hostid']
                    existing.save(update_fields=['zabbix_host_id'])
                skipped.append(zbx_host['host'])
                continue
            Host.objects.create(
                hostname=zbx_host.get('name') or zbx_host['host'],
                ip_address=ip,
                status='online' if zbx_host.get('status') == '0' else 'offline',
                zabbix_host_id=zbx_host['hostid'],
            )
            created.append(zbx_host['host'])
        return Response({
            'detail': f'同步完成: 导入 {len(created)} 台, 跳过 {len(skipped)} 台',
            'created': created, 'skipped': skipped,
        })

    @action(detail=False, methods=['post'], url_path='delete-hosts')
    def delete_hosts(self, request):
        """从 Zabbix 中删除主机"""
        from apps.cmdb.models import Host as CmdbHost
        hostids = request.data.get('hostids', [])
        if not hostids:
            return Response({'error': '请提供要删除的主机ID列表'}, status=400)
        result, err = _zabbix_call('host.delete', hostids)
        if err:
            return Response({'error': err}, status=400)
        CmdbHost.objects.filter(zabbix_host_id__in=[str(h) for h in hostids]).update(zabbix_host_id='')
        deleted = result.get('hostids', [])
        return Response({'detail': f'已删除 {len(deleted)} 台主机', 'hostids': deleted})

    @action(detail=True, methods=['get'])
    def problems(self, request, pk=None):
        """获取主机的当前告警/问题"""
        params = {
            'output': ['eventid', 'objectid', 'name', 'severity', 'clock', 'r_clock',
                        'acknowledged', 'suppressed'],
            'hostids': [pk],
            'recent': True,
            'sortfield': ['eventid'],
            'sortorder': 'DESC',
            'limit': int(request.query_params.get('limit', '50')),
        }
        only_unresolved = request.query_params.get('unresolved', '1')
        if only_unresolved == '1':
            params['suppressed'] = False
        result, err = _zabbix_call('problem.get', params)
        if err:
            return Response({'error': err}, status=400)
        severity_map = {
            '0': '未分类', '1': '信息', '2': '警告',
            '3': '一般严重', '4': '严重', '5': '灾难',
        }
        for p in result:
            p['severity_label'] = severity_map.get(p.get('severity', '0'), '未知')
            p['time'] = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(int(p.get('clock', 0))))
            r_clock = int(p.get('r_clock', 0))
            p['resolved_time'] = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(r_clock)) if r_clock else ''
        return Response({'results': result})

    @action(detail=True, methods=['get'], url_path='latest-data')
    def latest_data(self, request, pk=None):
        """获取主机的最新监控数据"""
        params = {
            'output': ['itemid', 'name', 'key_', 'lastvalue', 'lastclock',
                        'units', 'value_type', 'state', 'status'],
            'hostids': [pk],
            'sortfield': 'name',
            'limit': int(request.query_params.get('limit', '200')),
            'filter': {'status': '0', 'state': '0'},
        }
        search_key = request.query_params.get('search', '')
        if search_key:
            params['search'] = {'name': search_key, 'key_': search_key}
            params['searchByAny'] = True
        result, err = _zabbix_call('item.get', params)
        if err:
            return Response({'error': err}, status=400)
        for item in result:
            clock = int(item.get('lastclock', 0))
            item['lastclock_fmt'] = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(clock)) if clock else ''
        return Response({'results': result})

    @action(detail=True, methods=['post'], url_path='toggle-status')
    def toggle_status(self, request, pk=None):
        """启用/禁用 Zabbix 主机（status: 0=启用, 1=禁用）"""
        new_status = request.data.get('status')
        if new_status not in (0, 1, '0', '1'):
            return Response({'error': '请提供 status (0=启用, 1=禁用)'}, status=400)
        params = {
            'hostid': pk,
            'status': int(new_status),
        }
        result, err = _zabbix_call('host.update', params)
        if err:
            return Response({'error': err}, status=400)
        label = '已启用' if int(new_status) == 0 else '已禁用'
        return Response({'detail': label})
