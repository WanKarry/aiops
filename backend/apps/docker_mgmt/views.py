import json
import paramiko

from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from apps.accounts.permissions import RBACPermission

from .models import DockerHost
from .serializers import DockerHostSerializer, DockerHostReadSerializer


# ────── SSH 辅助 ──────

def _ssh_exec(host, command, timeout=15):
    """通过 SSH 在 Docker 主机上执行命令，返回 (stdout, stderr)"""
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(
            hostname=host.ip,
            port=host.ssh_port,
            username=host.ssh_user,
            password=host.ssh_password,
            timeout=timeout,
            allow_agent=False,
            look_for_keys=False,
        )
        stdin, stdout, stderr = client.exec_command(command, timeout=timeout)
        out = stdout.read().decode('utf-8', errors='replace')
        err = stderr.read().decode('utf-8', errors='replace')
        return out, err
    finally:
        client.close()


def _get_host(host_id):
    try:
        return DockerHost.objects.get(id=host_id, is_active=True)
    except DockerHost.DoesNotExist:
        return None


# ────── Docker 主机 CRUD ──────

class DockerHostViewSet(viewsets.ModelViewSet):
    queryset = DockerHost.objects.all()
    permission_classes = [IsAuthenticated, RBACPermission]
    rbac_perms = {
        'list': 'docker_view', 'retrieve': 'docker_view',
        'create': 'docker_edit', 'update': 'docker_edit', 'partial_update': 'docker_edit',
        'destroy': 'docker_edit', 'test': 'docker_view',
    }

    def get_serializer_class(self):
        if self.action in ('list', 'retrieve'):
            return DockerHostReadSerializer
        return DockerHostSerializer

    @action(detail=True, methods=['post'])
    def test(self, request, pk=None):
        """测试 SSH 连接"""
        host = self.get_object()
        try:
            out, err = _ssh_exec(host, "docker version --format '{{.Server.Version}}'")
            version = out.strip()
            if not version:
                return Response({'status': 'error', 'message': err.strip() or '无法获取 Docker 版本'}, status=400)
            return Response({'status': 'ok', 'docker_version': version, 'host': host.name})
        except Exception as e:
            return Response({'status': 'error', 'message': str(e)}, status=400)


# ────── 容器管理 ──────

class ContainerViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated, RBACPermission]
    rbac_perms = {
        'list': 'docker_view',
        'inspect': 'docker_view',
        'logs': 'docker_view',
        'stats': 'docker_view',
        'start': 'docker_edit',
        'stop': 'docker_edit',
        'restart': 'docker_edit',
        'remove': 'docker_edit',
        'overview': 'docker_view',
    }

    @action(detail=False, methods=['get'])
    def overview(self, request):
        """所有主机的容器概览"""
        hosts = DockerHost.objects.filter(is_active=True)
        result = []
        for host in hosts:
            host_info = {'id': host.id, 'name': host.name, 'ip': host.ip, 'status': 'online', 'containers': []}
            try:
                out, _ = _ssh_exec(host, "docker ps -a --format '{{json .}}'")
                for line in out.strip().split('\n'):
                    if line.strip():
                        try:
                            host_info['containers'].append(json.loads(line))
                        except json.JSONDecodeError:
                            pass
                # 获取系统信息
                info_out, _ = _ssh_exec(host, "docker info --format '{{json .}}'")
                if info_out.strip():
                    try:
                        info = json.loads(info_out.strip())
                        host_info['docker_version'] = info.get('ServerVersion', '')
                        host_info['containers_running'] = info.get('ContainersRunning', 0)
                        host_info['containers_stopped'] = info.get('ContainersStopped', 0)
                        host_info['containers_paused'] = info.get('ContainersPaused', 0)
                        host_info['images'] = info.get('Images', 0)
                    except json.JSONDecodeError:
                        pass
            except Exception as e:
                host_info['status'] = 'offline'
                host_info['error'] = str(e)
            result.append(host_info)
        return Response({'results': result})

    @action(detail=False, methods=['get'], url_path='list')
    def list_containers(self, request):
        """列出指定主机的容器"""
        host_id = request.query_params.get('host_id')
        show_all = request.query_params.get('all', '1')
        if not host_id:
            return Response({'error': '请提供 host_id'}, status=400)
        host = _get_host(host_id)
        if not host:
            return Response({'error': '主机不存在或未启用'}, status=404)
        flag = '-a' if show_all == '1' else ''
        try:
            out, _ = _ssh_exec(host, f"docker ps {flag} --format '{{{{json .}}}}'")
            containers = []
            for line in out.strip().split('\n'):
                if line.strip():
                    try:
                        containers.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
            return Response({'results': containers, 'host': host.name})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    @action(detail=False, methods=['get'])
    def inspect(self, request):
        """查看容器详情"""
        host_id = request.query_params.get('host_id')
        container_id = request.query_params.get('container_id')
        if not host_id or not container_id:
            return Response({'error': '请提供 host_id 和 container_id'}, status=400)
        host = _get_host(host_id)
        if not host:
            return Response({'error': '主机不存在'}, status=404)
        try:
            out, err = _ssh_exec(host, f"docker inspect {container_id}")
            data = json.loads(out)
            return Response({'result': data[0] if data else {}})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    @action(detail=False, methods=['get'])
    def logs(self, request):
        """查看容器日志"""
        host_id = request.query_params.get('host_id')
        container_id = request.query_params.get('container_id')
        tail = request.query_params.get('tail', '100')
        if not host_id or not container_id:
            return Response({'error': '请提供 host_id 和 container_id'}, status=400)
        host = _get_host(host_id)
        if not host:
            return Response({'error': '主机不存在'}, status=404)
        try:
            out, err = _ssh_exec(host, f"docker logs --tail {tail} {container_id} 2>&1")
            return Response({'logs': out, 'container_id': container_id})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """容器资源使用"""
        host_id = request.query_params.get('host_id')
        container_id = request.query_params.get('container_id', '')
        if not host_id:
            return Response({'error': '请提供 host_id'}, status=400)
        host = _get_host(host_id)
        if not host:
            return Response({'error': '主机不存在'}, status=404)
        try:
            target = container_id if container_id else ''
            out, _ = _ssh_exec(host, f"docker stats --no-stream --format '{{{{json .}}}}' {target}")
            stats_list = []
            for line in out.strip().split('\n'):
                if line.strip():
                    try:
                        stats_list.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
            return Response({'results': stats_list})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    @action(detail=False, methods=['post'])
    def start(self, request):
        """启动容器"""
        host_id = request.data.get('host_id')
        container_id = request.data.get('container_id')
        if not host_id or not container_id:
            return Response({'error': '请提供 host_id 和 container_id'}, status=400)
        host = _get_host(host_id)
        if not host:
            return Response({'error': '主机不存在'}, status=404)
        try:
            out, err = _ssh_exec(host, f"docker start {container_id}")
            if err.strip() and 'Error' in err:
                return Response({'error': err.strip()}, status=400)
            return Response({'detail': f'容器 {container_id} 已启动'})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    @action(detail=False, methods=['post'])
    def stop(self, request):
        """停止容器"""
        host_id = request.data.get('host_id')
        container_id = request.data.get('container_id')
        if not host_id or not container_id:
            return Response({'error': '请提供 host_id 和 container_id'}, status=400)
        host = _get_host(host_id)
        if not host:
            return Response({'error': '主机不存在'}, status=404)
        try:
            out, err = _ssh_exec(host, f"docker stop {container_id}")
            if err.strip() and 'Error' in err:
                return Response({'error': err.strip()}, status=400)
            return Response({'detail': f'容器 {container_id} 已停止'})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    @action(detail=False, methods=['post'])
    def restart(self, request):
        """重启容器"""
        host_id = request.data.get('host_id')
        container_id = request.data.get('container_id')
        if not host_id or not container_id:
            return Response({'error': '请提供 host_id 和 container_id'}, status=400)
        host = _get_host(host_id)
        if not host:
            return Response({'error': '主机不存在'}, status=404)
        try:
            out, err = _ssh_exec(host, f"docker restart {container_id}")
            if err.strip() and 'Error' in err:
                return Response({'error': err.strip()}, status=400)
            return Response({'detail': f'容器 {container_id} 已重启'})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    @action(detail=False, methods=['post'])
    def remove(self, request):
        """删除容器"""
        host_id = request.data.get('host_id')
        container_id = request.data.get('container_id')
        force = request.data.get('force', False)
        if not host_id or not container_id:
            return Response({'error': '请提供 host_id 和 container_id'}, status=400)
        host = _get_host(host_id)
        if not host:
            return Response({'error': '主机不存在'}, status=404)
        try:
            flag = '-f' if force else ''
            out, err = _ssh_exec(host, f"docker rm {flag} {container_id}")
            if err.strip() and 'Error' in err:
                return Response({'error': err.strip()}, status=400)
            return Response({'detail': f'容器 {container_id} 已删除'})
        except Exception as e:
            return Response({'error': str(e)}, status=400)


# ────── 镜像管理 ──────

class ImageViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated, RBACPermission]
    rbac_perms = {
        'list': 'docker_view',
        'inspect': 'docker_view',
        'pull': 'docker_edit',
        'remove': 'docker_edit',
    }

    @action(detail=False, methods=['get'], url_path='list')
    def list_images(self, request):
        """列出指定主机的镜像"""
        host_id = request.query_params.get('host_id')
        if not host_id:
            return Response({'error': '请提供 host_id'}, status=400)
        host = _get_host(host_id)
        if not host:
            return Response({'error': '主机不存在'}, status=404)
        try:
            out, _ = _ssh_exec(host, "docker images --format '{{json .}}'")
            images = []
            for line in out.strip().split('\n'):
                if line.strip():
                    try:
                        images.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
            return Response({'results': images, 'host': host.name})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    @action(detail=False, methods=['get'])
    def inspect(self, request):
        """查看镜像详情"""
        host_id = request.query_params.get('host_id')
        image_id = request.query_params.get('image_id')
        if not host_id or not image_id:
            return Response({'error': '请提供 host_id 和 image_id'}, status=400)
        host = _get_host(host_id)
        if not host:
            return Response({'error': '主机不存在'}, status=404)
        try:
            out, err = _ssh_exec(host, f"docker inspect {image_id}")
            data = json.loads(out)
            return Response({'result': data[0] if data else {}})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    @action(detail=False, methods=['post'])
    def pull(self, request):
        """拉取镜像"""
        host_id = request.data.get('host_id')
        image_name = request.data.get('image')
        if not host_id or not image_name:
            return Response({'error': '请提供 host_id 和 image'}, status=400)
        host = _get_host(host_id)
        if not host:
            return Response({'error': '主机不存在'}, status=404)
        try:
            out, err = _ssh_exec(host, f"docker pull {image_name}", timeout=120)
            combined = out + err
            if 'Error' in combined and 'pull access denied' in combined.lower():
                return Response({'error': combined.strip()}, status=400)
            return Response({'detail': f'镜像 {image_name} 拉取完成', 'output': out.strip()})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    @action(detail=False, methods=['post'])
    def remove(self, request):
        """删除镜像"""
        host_id = request.data.get('host_id')
        image_id = request.data.get('image_id')
        force = request.data.get('force', False)
        if not host_id or not image_id:
            return Response({'error': '请提供 host_id 和 image_id'}, status=400)
        host = _get_host(host_id)
        if not host:
            return Response({'error': '主机不存在'}, status=404)
        try:
            flag = '-f' if force else ''
            out, err = _ssh_exec(host, f"docker rmi {flag} {image_id}")
            if err.strip() and 'Error' in err:
                return Response({'error': err.strip()}, status=400)
            return Response({'detail': f'镜像已删除'})
        except Exception as e:
            return Response({'error': str(e)}, status=400)
