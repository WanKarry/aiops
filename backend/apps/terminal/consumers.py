import json
import threading
import paramiko
from channels.generic.websocket import WebsocketConsumer
from apps.cmdb.models import Host


class SSHConsumer(WebsocketConsumer):
    def connect(self):
        self.host_id = self.scope['url_route']['kwargs']['host_id']
        self.ssh_client = None
        self.ssh_channel = None
        self.accept()

    def disconnect(self, close_code):
        if self.ssh_channel:
            self.ssh_channel.close()
        if self.ssh_client:
            self.ssh_client.close()

    def receive(self, text_data=None, bytes_data=None):
        if bytes_data:
            if self.ssh_channel:
                self.ssh_channel.sendall(bytes_data)
            return

        if text_data:
            data = json.loads(text_data)
            msg_type = data.get('type', 'input')

            if msg_type == 'init':
                self._init_ssh(data)
            elif msg_type == 'input':
                if self.ssh_channel:
                    self.ssh_channel.send(data.get('data', ''))
            elif msg_type == 'resize':
                if self.ssh_channel:
                    cols = data.get('cols', 80)
                    rows = data.get('rows', 24)
                    self.ssh_channel.resize_pty(width=cols, height=rows)
            elif msg_type == 'zmodem_binary':
                if self.ssh_channel:
                    import base64
                    raw = base64.b64decode(data.get('data', ''))
                    self.ssh_channel.sendall(raw)

    def _init_ssh(self, data):
        try:
            host = Host.objects.get(id=self.host_id)
            self.ssh_client = paramiko.SSHClient()
            self.ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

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

            self.ssh_client.connect(**connect_kwargs)

            cols = data.get('cols', 80)
            rows = data.get('rows', 24)
            self.ssh_channel = self.ssh_client.invoke_shell(
                term='xterm-256color', width=cols, height=rows
            )

            t = threading.Thread(target=self._read_ssh_output)
            t.daemon = True
            t.start()

            self.send(text_data=json.dumps({
                'type': 'connected',
                'message': f'已连接到 {host.hostname}({host.ip_address})'
            }))

        except Host.DoesNotExist:
            self.send(text_data=json.dumps({
                'type': 'error',
                'message': '主机不存在'
            }))
            self.close()
        except Exception as e:
            self.send(text_data=json.dumps({
                'type': 'error',
                'message': f'SSH连接失败: {str(e)}'
            }))
            self.close()

    def _read_ssh_output(self):
        try:
            while not self.ssh_channel.closed:
                data = self.ssh_channel.recv(4096)
                if not data:
                    break
                self.send(bytes_data=data)
        except Exception:
            pass
        finally:
            self.close()
