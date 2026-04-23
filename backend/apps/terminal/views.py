from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from apps.cmdb.models import Host
import paramiko


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def test_ssh_connection(request, host_id):
    try:
        host = Host.objects.get(id=host_id)
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        connect_kwargs = {
            'hostname': host.ip_address,
            'port': host.port,
            'username': host.ssh_user,
            'timeout': 10,
        }
        if host.ssh_key:
            import io
            pkey = paramiko.RSAKey.from_private_key(io.StringIO(host.ssh_key))
            connect_kwargs['pkey'] = pkey
        elif host.ssh_password:
            connect_kwargs['password'] = host.ssh_password

        client.connect(**connect_kwargs)
        client.close()
        return Response({'status': 'success', 'message': 'SSH连接测试成功'})
    except Host.DoesNotExist:
        return Response({'status': 'error', 'message': '主机不存在'}, status=404)
    except Exception as e:
        return Response({'status': 'error', 'message': f'连接失败: {str(e)}'}, status=400)
