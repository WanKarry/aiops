import io
import json
import threading
import tempfile
import os
from datetime import datetime, timezone

import paramiko
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import PageNumberPagination
from apps.accounts.permissions import RBACPermission

from .models import AnsibleHost, Credential, Inventory, Playbook, TaskExecution
from .serializers import (
    AnsibleHostSerializer, CredentialSerializer, InventorySerializer,
    PlaybookSerializer, TaskExecutionSerializer,
)


class StandardPagination(PageNumberPagination):
    page_size = 20


def _ssh_exec(host_ip, host_port, ssh_user, ssh_password, ssh_key, command, timeout=60):
    """SSH到远程主机执行命令"""
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        connect_kwargs = {
            'hostname': host_ip,
            'port': host_port,
            'username': ssh_user,
            'timeout': timeout,
        }
        if ssh_key:
            key_file = io.StringIO(ssh_key)
            pkey = paramiko.RSAKey.from_private_key(key_file)
            connect_kwargs['pkey'] = pkey
        elif ssh_password:
            connect_kwargs['password'] = ssh_password

        client.connect(**connect_kwargs)
        stdin, stdout, stderr = client.exec_command(command, timeout=timeout)
        exit_code = stdout.channel.recv_exit_status()
        out = stdout.read().decode('utf-8', errors='replace')
        err = stderr.read().decode('utf-8', errors='replace')
        return exit_code, out, err
    finally:
        client.close()


def _run_task_async(execution_id):
    """在后台线程中执行Ansible任务"""
    try:
        execution = TaskExecution.objects.get(id=execution_id)
        execution.status = 'running'
        execution.started_at = datetime.now(timezone.utc)
        execution.save()

        ah = execution.ansible_host
        cred = execution.credential
        inv = execution.inventory

        # 构建临时inventory文件的内容
        inv_content = inv.content if inv else ''

        # 构建凭据参数
        cred_args = ''
        tmp_key_path = ''
        if cred:
            cred_args += f' -u {cred.username}'
            if cred.credential_type == 'password' and cred.password:
                cred_args += f" --extra-vars 'ansible_password={cred.password}'"
            elif cred.credential_type == 'key' and cred.private_key:
                tmp_key = tempfile.NamedTemporaryFile(mode='w', suffix='.pem', delete=False)
                tmp_key.write(cred.private_key)
                tmp_key.close()
                tmp_key_path = tmp_key.name
                cred_args += f' --private-key={tmp_key_path}'

        # 写入临时inventory文件到远程
        rand_id = f'aiops_{execution.id}'
        remote_inv = f'/tmp/{rand_id}_inv'
        remote_pb = f'/tmp/{rand_id}_pb.yml'

        # 先把inventory写入远程
        upload_cmd = f"cat > {remote_inv} << 'AIOPS_INV_EOF'\n{inv_content}\nAIOPS_INV_EOF"
        _ssh_exec(ah.ip_address, ah.port, ah.ssh_user, ah.ssh_password, ah.ssh_key, upload_cmd)

        if execution.task_type == 'adhoc':
            module = execution.module or 'shell'
            args = execution.args or ''
            cmd = f"{ah.ansible_path} all -i {remote_inv} -m {module} -a '{args}'{cred_args}"
        else:
            # playbook
            pb_content = execution.playbook.content if execution.playbook else ''
            upload_pb_cmd = f"cat > {remote_pb} << 'AIOPS_PB_EOF'\n{pb_content}\nAIOPS_PB_EOF"
            _ssh_exec(ah.ip_address, ah.port, ah.ssh_user, ah.ssh_password, ah.ssh_key, upload_pb_cmd)
            cmd = f"{ah.playbook_path} -i {remote_inv} {remote_pb}{cred_args}"

        if execution.extra_vars:
            cmd += f" --extra-vars '{execution.extra_vars}'"

        exit_code, out, err = _ssh_exec(
            ah.ip_address, ah.port, ah.ssh_user, ah.ssh_password, ah.ssh_key,
            cmd, timeout=300
        )

        # 清理远程临时文件
        cleanup_cmd = f'rm -f {remote_inv} {remote_pb}'
        try:
            _ssh_exec(ah.ip_address, ah.port, ah.ssh_user, ah.ssh_password, ah.ssh_key, cleanup_cmd)
        except Exception:
            pass

        # 清理本地临时密钥
        if tmp_key_path and os.path.exists(tmp_key_path):
            os.unlink(tmp_key_path)

        execution.output = out + ('\n--- STDERR ---\n' + err if err.strip() else '')
        execution.status = 'success' if exit_code == 0 else 'failed'
        execution.finished_at = datetime.now(timezone.utc)
        execution.save()

    except Exception as e:
        try:
            execution = TaskExecution.objects.get(id=execution_id)
            execution.status = 'failed'
            execution.output = str(e)
            execution.finished_at = datetime.now(timezone.utc)
            execution.save()
        except Exception:
            pass


class AnsibleHostViewSet(viewsets.ModelViewSet):
    queryset = AnsibleHost.objects.all()
    serializer_class = AnsibleHostSerializer
    permission_classes = [IsAuthenticated, RBACPermission]
    rbac_perms = {
        'list': 'ansible_view', 'retrieve': 'ansible_view',
        'create': 'ansible_edit', 'update': 'ansible_edit', 'partial_update': 'ansible_edit',
        'destroy': 'ansible_delete', 'batch_delete': 'ansible_delete',
        'test': 'ansible_execute',
    }
    pagination_class = StandardPagination

    def get_queryset(self):
        qs = AnsibleHost.objects.all()
        search = self.request.query_params.get('search', '')
        if search:
            qs = qs.filter(name__icontains=search) | qs.filter(ip_address__icontains=search)
        return qs.distinct()

    @action(detail=False, methods=['get'])
    def all(self, request):
        hosts = AnsibleHost.objects.all().values('id', 'name', 'ip_address')
        return Response(list(hosts))

    @action(detail=True, methods=['post'])
    def test(self, request, pk=None):
        host = self.get_object()
        try:
            exit_code, out, err = _ssh_exec(
                host.ip_address, host.port, host.ssh_user,
                host.ssh_password, host.ssh_key, 'echo ok', timeout=10
            )
            if exit_code == 0:
                host.status = 'online'
                host.save()
                return Response({'status': 'ok', 'message': '连接成功'})
            else:
                return Response({'status': 'error', 'message': err}, status=400)
        except Exception as e:
            return Response({'status': 'error', 'message': str(e)}, status=400)

    @action(detail=False, methods=['post'], url_path='batch-delete')
    def batch_delete(self, request):
        ids = request.data.get('ids', [])
        if not ids:
            return Response({'error': '未提供ID'}, status=400)
        AnsibleHost.objects.filter(id__in=ids).delete()
        return Response({'message': f'已删除 {len(ids)} 条'})


class CredentialViewSet(viewsets.ModelViewSet):
    queryset = Credential.objects.all()
    serializer_class = CredentialSerializer
    permission_classes = [IsAuthenticated, RBACPermission]
    rbac_perms = {
        'list': 'ansible_view', 'retrieve': 'ansible_view',
        'create': 'ansible_edit', 'update': 'ansible_edit', 'partial_update': 'ansible_edit',
        'destroy': 'ansible_delete', 'batch_delete': 'ansible_delete',
    }
    pagination_class = StandardPagination

    def get_queryset(self):
        qs = Credential.objects.all()
        search = self.request.query_params.get('search', '')
        if search:
            qs = qs.filter(name__icontains=search)
        return qs

    @action(detail=False, methods=['get'])
    def all(self, request):
        creds = Credential.objects.all().values('id', 'name', 'credential_type', 'username')
        return Response(list(creds))

    @action(detail=False, methods=['post'], url_path='batch-delete')
    def batch_delete(self, request):
        ids = request.data.get('ids', [])
        if not ids:
            return Response({'error': '未提供ID'}, status=400)
        Credential.objects.filter(id__in=ids).delete()
        return Response({'message': f'已删除 {len(ids)} 条'})


class InventoryViewSet(viewsets.ModelViewSet):
    queryset = Inventory.objects.all()
    serializer_class = InventorySerializer
    permission_classes = [IsAuthenticated, RBACPermission]
    rbac_perms = {
        'list': 'ansible_view', 'retrieve': 'ansible_view',
        'create': 'ansible_edit', 'update': 'ansible_edit', 'partial_update': 'ansible_edit',
        'destroy': 'ansible_delete', 'batch_delete': 'ansible_delete',
        'sync': 'ansible_execute', 'generate_from_cmdb': 'ansible_edit',
    }
    pagination_class = StandardPagination

    def get_queryset(self):
        qs = Inventory.objects.all()
        search = self.request.query_params.get('search', '')
        if search:
            qs = qs.filter(name__icontains=search)
        return qs

    @action(detail=False, methods=['get'])
    def all(self, request):
        invs = Inventory.objects.all().values('id', 'name', 'source_type')
        return Response(list(invs))

    @action(detail=True, methods=['post'])
    def sync(self, request, pk=None):
        """从远程Ansible主机同步 /etc/ansible/hosts"""
        inventory = self.get_object()
        ansible_host_id = request.data.get('ansible_host_id') or (inventory.ansible_host_id if inventory.ansible_host else None)
        if not ansible_host_id:
            return Response({'error': '请指定Ansible节点'}, status=400)
        try:
            ah = AnsibleHost.objects.get(id=ansible_host_id)
            exit_code, out, err = _ssh_exec(
                ah.ip_address, ah.port, ah.ssh_user,
                ah.ssh_password, ah.ssh_key,
                'cat /etc/ansible/hosts', timeout=15
            )
            if exit_code == 0:
                inventory.content = out
                inventory.source_type = 'sync'
                inventory.ansible_host = ah
                inventory.save()
                return Response({'message': '同步成功', 'content': out})
            else:
                return Response({'error': err or '同步失败'}, status=400)
        except AnsibleHost.DoesNotExist:
            return Response({'error': '节点不存在'}, status=404)
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    @action(detail=False, methods=['post'], url_path='generate-from-cmdb')
    def generate_from_cmdb(self, request):
        """从CMDB主机组生成INI格式主机清单"""
        from apps.cmdb.models import HostGroup
        group_ids = request.data.get('group_ids', [])
        name = request.data.get('name', '从CMDB生成')

        lines = []
        if group_ids:
            groups = HostGroup.objects.filter(id__in=group_ids).prefetch_related('hosts')
        else:
            groups = HostGroup.objects.all().prefetch_related('hosts')

        for group in groups:
            lines.append(f'[{group.name}]')
            for host in group.hosts.all():
                entry = f'{host.ip_address} ansible_port={host.port}'
                if host.ssh_user:
                    entry += f' ansible_user={host.ssh_user}'
                lines.append(entry)
            lines.append('')

        content = '\n'.join(lines)
        inv = Inventory.objects.create(
            name=name,
            source_type='cmdb',
            content=content,
        )
        return Response(InventorySerializer(inv).data)

    @action(detail=False, methods=['post'], url_path='batch-delete')
    def batch_delete(self, request):
        ids = request.data.get('ids', [])
        if not ids:
            return Response({'error': '未提供ID'}, status=400)
        Inventory.objects.filter(id__in=ids).delete()
        return Response({'message': f'已删除 {len(ids)} 条'})


class PlaybookViewSet(viewsets.ModelViewSet):
    queryset = Playbook.objects.all()
    serializer_class = PlaybookSerializer
    permission_classes = [IsAuthenticated, RBACPermission]
    rbac_perms = {
        'list': 'ansible_view', 'retrieve': 'ansible_view',
        'create': 'ansible_edit', 'update': 'ansible_edit', 'partial_update': 'ansible_edit',
        'destroy': 'ansible_delete', 'batch_delete': 'ansible_delete',
    }
    pagination_class = StandardPagination

    def get_queryset(self):
        qs = Playbook.objects.all()
        search = self.request.query_params.get('search', '')
        if search:
            qs = qs.filter(name__icontains=search)
        tp = self.request.query_params.get('type', '')
        if tp:
            qs = qs.filter(playbook_type=tp)
        return qs

    @action(detail=False, methods=['get'])
    def all(self, request):
        pbs = Playbook.objects.all().values('id', 'name', 'playbook_type')
        return Response(list(pbs))

    @action(detail=False, methods=['post'], url_path='batch-delete')
    def batch_delete(self, request):
        ids = request.data.get('ids', [])
        if not ids:
            return Response({'error': '未提供ID'}, status=400)
        Playbook.objects.filter(id__in=ids).delete()
        return Response({'message': f'已删除 {len(ids)} 条'})


class TaskExecutionViewSet(viewsets.ModelViewSet):
    queryset = TaskExecution.objects.all()
    serializer_class = TaskExecutionSerializer
    permission_classes = [IsAuthenticated, RBACPermission]
    rbac_perms = {
        'list': 'ansible_view', 'retrieve': 'ansible_view',
        'run_adhoc': 'ansible_execute', 'run_playbook': 'ansible_execute',
        'destroy': 'ansible_delete', 'batch_delete': 'ansible_delete',
    }
    pagination_class = StandardPagination

    def get_queryset(self):
        qs = TaskExecution.objects.all()
        task_type = self.request.query_params.get('task_type', '')
        if task_type:
            qs = qs.filter(task_type=task_type)
        stt = self.request.query_params.get('status', '')
        if stt:
            qs = qs.filter(status=stt)
        return qs

    @action(detail=False, methods=['post'], url_path='run-adhoc')
    def run_adhoc(self, request):
        """执行Ad-Hoc命令"""
        ansible_host_id = request.data.get('ansible_host_id')
        credential_id = request.data.get('credential_id')
        inventory_id = request.data.get('inventory_id')
        module = request.data.get('module', 'shell')
        args = request.data.get('args', '')
        extra_vars = request.data.get('extra_vars', '')

        if not all([ansible_host_id, credential_id, inventory_id]):
            return Response({'error': '请选择Ansible节点、凭据和主机清单'}, status=400)

        execution = TaskExecution.objects.create(
            task_type='adhoc',
            ansible_host_id=ansible_host_id,
            credential_id=credential_id,
            inventory_id=inventory_id,
            module=module,
            args=args,
            extra_vars=extra_vars,
            status='pending',
        )
        thread = threading.Thread(target=_run_task_async, args=(execution.id,))
        thread.daemon = True
        thread.start()
        return Response(TaskExecutionSerializer(execution).data, status=201)

    @action(detail=False, methods=['post'], url_path='run-playbook')
    def run_playbook(self, request):
        """执行Playbook"""
        ansible_host_id = request.data.get('ansible_host_id')
        credential_id = request.data.get('credential_id')
        inventory_id = request.data.get('inventory_id')
        playbook_id = request.data.get('playbook_id')
        extra_vars = request.data.get('extra_vars', '')

        if not all([ansible_host_id, credential_id, inventory_id, playbook_id]):
            return Response({'error': '请选择Ansible节点、凭据、主机清单和Playbook'}, status=400)

        execution = TaskExecution.objects.create(
            task_type='playbook',
            ansible_host_id=ansible_host_id,
            credential_id=credential_id,
            inventory_id=inventory_id,
            playbook_id=playbook_id,
            extra_vars=extra_vars,
            status='pending',
        )
        thread = threading.Thread(target=_run_task_async, args=(execution.id,))
        thread.daemon = True
        thread.start()
        return Response(TaskExecutionSerializer(execution).data, status=201)

    @action(detail=False, methods=['post'], url_path='batch-delete')
    def batch_delete(self, request):
        ids = request.data.get('ids', [])
        if not ids:
            return Response({'error': '未提供ID'}, status=400)
        TaskExecution.objects.filter(id__in=ids).delete()
        return Response({'message': f'已删除 {len(ids)} 条'})
