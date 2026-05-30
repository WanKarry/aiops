import paramiko
import MySQLdb
from contextlib import contextmanager
from sshtunnel import SSHTunnelForwarder

from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from apps.accounts.permissions import RBACPermission
from rest_framework.pagination import PageNumberPagination
from apps.common.mixins import CrudMixin


from .models import DatabaseInstance
from .serializers import DatabaseInstanceSerializer, DatabaseInstanceReadSerializer


class StandardPagination(PageNumberPagination):
    page_size = 20


# ────── SSH 辅助 ──────

def _ssh_exec(host, port, user, password, command, timeout=30):
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(hostname=host, port=port, username=user,
                       password=password, timeout=timeout)
        stdin, stdout, stderr = client.exec_command(command, timeout=timeout)
        exit_code = stdout.channel.recv_exit_status()
        out = stdout.read().decode('utf-8', errors='replace')
        err = stderr.read().decode('utf-8', errors='replace')
        return exit_code, out, err
    finally:
        client.close()


# ────── MySQL 辅助（支持 SSH 隧道） ──────

def _need_ssh_tunnel(instance):
    """判断是否需要通过 SSH 隧道连接（仅当填写了 SSH 密码时启用）"""
    return bool(instance.ssh_password)


@contextmanager
def _mysql_conn_ctx(instance, db_name=None):
    """上下文管理器：自动处理 SSH 隧道和 MySQL 连接的生命周期"""
    tunnel = None
    conn = None
    try:
        if _need_ssh_tunnel(instance):
            ssh_host = instance.effective_ssh_host
            tunnel = SSHTunnelForwarder(
                (ssh_host, instance.ssh_port),
                ssh_username=instance.ssh_user,
                ssh_password=instance.ssh_password,
                remote_bind_address=('127.0.0.1', instance.port),
            )
            tunnel.start()
            mysql_host = '127.0.0.1'
            mysql_port = tunnel.local_bind_port
        else:
            mysql_host = instance.host
            mysql_port = instance.port

        kwargs = {
            'host': mysql_host,
            'port': mysql_port,
            'user': instance.admin_user,
            'passwd': instance.admin_password,
            'charset': 'utf8mb4',
            'connect_timeout': 10,
        }
        if db_name:
            kwargs['db'] = db_name
        conn = MySQLdb.connect(**kwargs)
        yield conn
    finally:
        if conn:
            conn.close()
        if tunnel:
            tunnel.stop()


def _mysql_conn(instance, db_name=None):
    """向后兼容：返回连接对象（仅用于不需要隧道的场景）"""
    if _need_ssh_tunnel(instance):
        raise RuntimeError('请使用 _mysql_conn_ctx 上下文管理器')
    kwargs = {
        'host': instance.host,
        'port': instance.port,
        'user': instance.admin_user,
        'passwd': instance.admin_password,
        'charset': 'utf8mb4',
        'connect_timeout': 10,
    }
    if db_name:
        kwargs['db'] = db_name
    return MySQLdb.connect(**kwargs)


def _mysql_query(instance, sql, db_name=None, params=None, lowercase_cols=False):
    with _mysql_conn_ctx(instance, db_name) as conn:
        cur = conn.cursor()
        cur.execute(sql, params or ())
        if cur.description:
            cols = [c[0].lower() if lowercase_cols else c[0] for c in cur.description]
            rows = cur.fetchall()
            return [dict(zip(cols, row)) for row in rows]
        return []


def _mysql_execute(instance, sql, db_name=None, params=None):
    with _mysql_conn_ctx(instance, db_name) as conn:
        cur = conn.cursor()
        cur.execute(sql, params or ())
        conn.commit()
        return cur.rowcount


# ────── 实例管理 ──────

class DatabaseInstanceViewSet(CrudMixin, viewsets.ModelViewSet):
    queryset = DatabaseInstance.objects.all()
    permission_classes = [IsAuthenticated, RBACPermission]
    search_fields = ['name', 'host']
    all_values = ['id', 'name', 'db_type', 'host', 'port']
    rbac_perms = {
        'list': 'db_view', 'retrieve': 'db_view', 'all': 'db_view', 'search': 'db_view',
        'create': 'db_edit', 'update': 'db_edit', 'partial_update': 'db_edit',
        'destroy': 'db_edit', 'batch_delete': 'db_edit',
        'test_connection': 'db_view',
        'status': 'db_view',
        'start': 'db_admin', 'stop': 'db_admin', 'restart': 'db_admin',
        'databases': 'db_view',
        'create_database': 'db_edit',
        'drop_database': 'db_edit',
        'tables': 'db_view',
        'table_structure': 'db_view',
        'table_data': 'db_view',
        'table_indexes': 'db_view',
        'create_table': 'db_edit',
        'drop_table': 'db_edit',
        'truncate_table': 'db_edit',
        'execute_sql': 'db_edit',
        'processlist': 'db_view',
        'variables': 'db_view',
        'instance_status': 'db_view',
        'binlogs': 'db_view',
        'binlog_status': 'db_view',
        'binlog_events': 'db_view',
        'binlog_config': 'db_view',
        'flush_binlogs': 'db_admin',
        'purge_binlogs': 'db_admin',
        'slow_query_config': 'db_view',
        'slow_query_toggle': 'db_admin',
        'slow_query_set_time': 'db_admin',
        'slow_queries': 'db_view',
        'slow_query_log_file': 'db_view',
    }
    pagination_class = StandardPagination

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return DatabaseInstanceSerializer
        return DatabaseInstanceReadSerializer

    # ── 连接测试 ──
    @action(detail=True, methods=['post'], url_path='test-connection')
    def test_connection(self, request, pk=None):
        inst = self.get_object()
        try:
            with _mysql_conn_ctx(inst) as conn:
                cur = conn.cursor()
                cur.execute('SELECT VERSION()')
                version = cur.fetchone()[0]
            return Response({'status': 'ok', 'version': version})
        except Exception as e:
            return Response({'status': 'error', 'message': str(e)}, status=400)

    # ── 服务状态 ──
    @action(detail=True, methods=['get'])
    def status(self, request, pk=None):
        inst = self.get_object()
        try:
            with _mysql_conn_ctx(inst) as conn:
                cur = conn.cursor()
                cur.execute('SELECT VERSION()')
                version = cur.fetchone()[0]
                cur.execute("SHOW GLOBAL STATUS WHERE Variable_name IN "
                            "('Uptime','Threads_connected','Questions','Slow_queries',"
                            "'Bytes_received','Bytes_sent','Connections')")
                status_rows = cur.fetchall()
                status_dict = {r[0]: r[1] for r in status_rows}
                cur.execute("SHOW GLOBAL VARIABLES WHERE Variable_name IN "
                            "('max_connections','innodb_buffer_pool_size')")
                var_rows = cur.fetchall()
                var_dict = {r[0]: r[1] for r in var_rows}
            return Response({
                'running': True,
                'version': version,
                'uptime': int(status_dict.get('Uptime', 0)),
                'threads_connected': int(status_dict.get('Threads_connected', 0)),
                'max_connections': int(var_dict.get('max_connections', 0)),
                'questions': int(status_dict.get('Questions', 0)),
                'slow_queries': int(status_dict.get('Slow_queries', 0)),
                'connections': int(status_dict.get('Connections', 0)),
                'bytes_received': int(status_dict.get('Bytes_received', 0)),
                'bytes_sent': int(status_dict.get('Bytes_sent', 0)),
                'buffer_pool_size': int(var_dict.get('innodb_buffer_pool_size', 0)),
            })
        except Exception:
            return Response({'running': False})

    # ── 启停控制 ──
    def _service_cmd(self, inst, action_name):
        if inst.db_type == 'mysql':
            cmd = f'systemctl {action_name} mysql || systemctl {action_name} mysqld || service mysql {action_name} || service mysqld {action_name}'
        else:
            cmd = f'systemctl {action_name} postgresql'
        try:
            exit_code, out, err = _ssh_exec(
                inst.effective_ssh_host, inst.ssh_port,
                inst.ssh_user, inst.ssh_password, cmd,
            )
            if exit_code == 0:
                return Response({'status': 'ok', 'message': f'{action_name} 成功', 'output': out})
            return Response({'status': 'error', 'message': err or out}, status=400)
        except Exception as e:
            return Response({'status': 'error', 'message': str(e)}, status=400)

    @action(detail=True, methods=['post'])
    def start(self, request, pk=None):
        return self._service_cmd(self.get_object(), 'start')

    @action(detail=True, methods=['post'])
    def stop(self, request, pk=None):
        return self._service_cmd(self.get_object(), 'stop')

    @action(detail=True, methods=['post'])
    def restart(self, request, pk=None):
        return self._service_cmd(self.get_object(), 'restart')

    # ── 数据库列表 ──
    @action(detail=True, methods=['get'])
    def databases(self, request, pk=None):
        inst = self.get_object()
        try:
            rows = _mysql_query(inst, 'SHOW DATABASES')
            dbs = [r['Database'] for r in rows
                   if r['Database'] not in ('information_schema', 'performance_schema', 'sys')]
            result = []
            for db_name in dbs:
                try:
                    size_rows = _mysql_query(
                        inst,
                        "SELECT COUNT(*) as table_count, "
                        "IFNULL(SUM(data_length + index_length), 0) as size_bytes "
                        "FROM information_schema.tables WHERE table_schema = %s",
                        params=(db_name,), lowercase_cols=True
                    )
                    info = size_rows[0] if size_rows else {}
                    result.append({
                        'name': db_name,
                        'table_count': info.get('table_count', 0),
                        'size_bytes': int(info.get('size_bytes', 0)),
                    })
                except Exception:
                    result.append({'name': db_name, 'table_count': 0, 'size_bytes': 0})
            return Response({'results': result})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    @action(detail=True, methods=['post'], url_path='create-database')
    def create_database(self, request, pk=None):
        inst = self.get_object()
        db_name = request.data.get('name', '').strip()
        charset = request.data.get('charset', 'utf8mb4')
        collation = request.data.get('collation', 'utf8mb4_general_ci')
        if not db_name:
            return Response({'error': '请输入数据库名'}, status=400)
        try:
            _mysql_execute(inst, f'CREATE DATABASE `{db_name}` CHARACTER SET {charset} COLLATE {collation}')
            return Response({'message': f'数据库 {db_name} 创建成功'})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    @action(detail=True, methods=['post'], url_path='drop-database')
    def drop_database(self, request, pk=None):
        inst = self.get_object()
        db_name = request.data.get('name', '').strip()
        if not db_name:
            return Response({'error': '请输入数据库名'}, status=400)
        if db_name in ('mysql', 'information_schema', 'performance_schema', 'sys'):
            return Response({'error': '不能删除系统数据库'}, status=400)
        try:
            _mysql_execute(inst, f'DROP DATABASE `{db_name}`')
            return Response({'message': f'数据库 {db_name} 已删除'})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    # ── 表管理 ──
    @action(detail=True, methods=['get'], url_path='databases/(?P<db_name>[^/]+)/tables')
    def tables(self, request, pk=None, db_name=None):
        inst = self.get_object()
        try:
            rows = _mysql_query(
                inst,
                "SELECT table_name, engine, table_rows, "
                "data_length, index_length, auto_increment, "
                "table_collation, table_comment, create_time, update_time "
                "FROM information_schema.tables "
                "WHERE table_schema = %s AND table_type = 'BASE TABLE' "
                "ORDER BY table_name",
                params=(db_name,), lowercase_cols=True
            )
            result = []
            for r in rows:
                result.append({
                    'name': r['table_name'],
                    'engine': r.get('engine', ''),
                    'rows': r.get('table_rows', 0),
                    'data_size': int(r.get('data_length', 0) or 0),
                    'index_size': int(r.get('index_length', 0) or 0),
                    'auto_increment': r.get('auto_increment'),
                    'collation': r.get('table_collation', ''),
                    'comment': r.get('table_comment', ''),
                    'created_at': str(r.get('create_time', '')),
                    'updated_at': str(r.get('update_time', '')),
                })
            return Response({'results': result})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    @action(detail=True, methods=['get'],
            url_path='databases/(?P<db_name>[^/]+)/tables/(?P<table_name>[^/]+)/structure')
    def table_structure(self, request, pk=None, db_name=None, table_name=None):
        inst = self.get_object()
        try:
            columns = _mysql_query(
                inst,
                "SELECT column_name, column_type, is_nullable, column_key, "
                "column_default, extra, column_comment "
                "FROM information_schema.columns "
                "WHERE table_schema = %s AND table_name = %s "
                "ORDER BY ordinal_position",
                params=(db_name, table_name), lowercase_cols=True
            )
            result = [{
                'name': c['column_name'],
                'type': c['column_type'],
                'nullable': c['is_nullable'] == 'YES',
                'key': c['column_key'],
                'default': c.get('column_default'),
                'extra': c.get('extra', ''),
                'comment': c.get('column_comment', ''),
            } for c in columns]
            return Response({'results': result})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    @action(detail=True, methods=['get'],
            url_path='databases/(?P<db_name>[^/]+)/tables/(?P<table_name>[^/]+)/indexes')
    def table_indexes(self, request, pk=None, db_name=None, table_name=None):
        inst = self.get_object()
        try:
            rows = _mysql_query(inst, f'SHOW INDEX FROM `{table_name}`', db_name=db_name)
            return Response({'results': rows})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    @action(detail=True, methods=['get'],
            url_path='databases/(?P<db_name>[^/]+)/tables/(?P<table_name>[^/]+)/data')
    def table_data(self, request, pk=None, db_name=None, table_name=None):
        inst = self.get_object()
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 50))
        offset = (page - 1) * page_size
        try:
            count_rows = _mysql_query(inst, f'SELECT COUNT(*) as cnt FROM `{table_name}`', db_name=db_name)
            total = count_rows[0]['cnt'] if count_rows else 0
            rows = _mysql_query(
                inst, f'SELECT * FROM `{table_name}` LIMIT %s OFFSET %s',
                db_name=db_name, params=(page_size, offset)
            )
            # 将非序列化类型转为字符串
            for row in rows:
                for k, v in row.items():
                    if isinstance(v, (bytes, bytearray)):
                        row[k] = v.hex()
                    elif v is not None and not isinstance(v, (str, int, float, bool)):
                        row[k] = str(v)
            return Response({'results': rows, 'count': total})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    @action(detail=True, methods=['post'], url_path='databases/(?P<db_name>[^/]+)/create-table')
    def create_table(self, request, pk=None, db_name=None):
        inst = self.get_object()
        table_name = request.data.get('name', '').strip()
        columns = request.data.get('columns', [])
        engine = request.data.get('engine', 'InnoDB')
        charset = request.data.get('charset', 'utf8mb4')
        comment = request.data.get('comment', '')

        if not table_name or not columns:
            return Response({'error': '请输入表名和至少一个字段'}, status=400)

        col_defs = []
        pk_cols = []
        for col in columns:
            c_name = col.get('name', '').strip()
            c_type = col.get('type', 'VARCHAR(255)')
            nullable = col.get('nullable', True)
            default = col.get('default')
            auto_inc = col.get('auto_increment', False)
            c_comment = col.get('comment', '')
            is_pk = col.get('primary_key', False)

            parts = [f'`{c_name}` {c_type}']
            if not nullable:
                parts.append('NOT NULL')
            if auto_inc:
                parts.append('AUTO_INCREMENT')
            if default is not None and default != '':
                parts.append(f"DEFAULT '{default}'")
            if c_comment:
                parts.append(f"COMMENT '{c_comment}'")
            col_defs.append(' '.join(parts))

            if is_pk:
                pk_cols.append(f'`{c_name}`')

        if pk_cols:
            col_defs.append(f'PRIMARY KEY ({", ".join(pk_cols)})')

        sql = (f'CREATE TABLE `{table_name}` (\n  {",\n  ".join(col_defs)}\n) '
               f'ENGINE={engine} DEFAULT CHARSET={charset}')
        if comment:
            sql += f" COMMENT='{comment}'"
        try:
            _mysql_execute(inst, sql, db_name=db_name)
            return Response({'message': f'表 {table_name} 创建成功'})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    @action(detail=True, methods=['post'],
            url_path='databases/(?P<db_name>[^/]+)/tables/(?P<table_name>[^/]+)/drop')
    def drop_table(self, request, pk=None, db_name=None, table_name=None):
        inst = self.get_object()
        try:
            _mysql_execute(inst, f'DROP TABLE `{table_name}`', db_name=db_name)
            return Response({'message': f'表 {table_name} 已删除'})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    @action(detail=True, methods=['post'],
            url_path='databases/(?P<db_name>[^/]+)/tables/(?P<table_name>[^/]+)/truncate')
    def truncate_table(self, request, pk=None, db_name=None, table_name=None):
        inst = self.get_object()
        try:
            _mysql_execute(inst, f'TRUNCATE TABLE `{table_name}`', db_name=db_name)
            return Response({'message': f'表 {table_name} 已清空'})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    # ── SQL 执行 ──
    @action(detail=True, methods=['post'], url_path='databases/(?P<db_name>[^/]+)/execute-sql')
    def execute_sql(self, request, pk=None, db_name=None):
        inst = self.get_object()
        sql = request.data.get('sql', '').strip()
        if not sql:
            return Response({'error': '请输入SQL语句'}, status=400)

        sql_upper = sql.upper().lstrip()
        is_query = sql_upper.startswith(('SELECT', 'SHOW', 'DESCRIBE', 'DESC', 'EXPLAIN'))

        try:
            if is_query:
                rows = _mysql_query(inst, sql, db_name=db_name)
                for row in rows:
                    for k, v in row.items():
                        if isinstance(v, (bytes, bytearray)):
                            row[k] = v.hex()
                        elif v is not None and not isinstance(v, (str, int, float, bool)):
                            row[k] = str(v)
                columns = list(rows[0].keys()) if rows else []
                return Response({'type': 'query', 'columns': columns, 'rows': rows, 'count': len(rows)})
            else:
                affected = _mysql_execute(inst, sql, db_name=db_name)
                return Response({'type': 'execute', 'affected_rows': affected})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    # ── 进程列表 ──
    @action(detail=True, methods=['get'])
    def processlist(self, request, pk=None):
        inst = self.get_object()
        try:
            rows = _mysql_query(inst, 'SHOW FULL PROCESSLIST')
            return Response({'results': rows})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    # ── 变量查看 ──
    @action(detail=True, methods=['get'])
    def variables(self, request, pk=None):
        inst = self.get_object()
        search = request.query_params.get('search', '')
        try:
            if search:
                rows = _mysql_query(inst, f"SHOW GLOBAL VARIABLES LIKE '%%{search}%%'")
            else:
                rows = _mysql_query(inst, 'SHOW GLOBAL VARIABLES')
            return Response({'results': rows})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    # ── 实例详细状态 ──
    @action(detail=True, methods=['get'], url_path='instance-status')
    def instance_status(self, request, pk=None):
        inst = self.get_object()
        try:
            rows = _mysql_query(inst, 'SHOW GLOBAL STATUS')
            return Response({'results': rows})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    # ══════════════════════════════════════════
    #  Binlog 管理
    # ══════════════════════════════════════════

    @action(detail=True, methods=['get'])
    def binlogs(self, request, pk=None):
        """列出所有 binlog 文件"""
        inst = self.get_object()
        try:
            rows = _mysql_query(inst, 'SHOW BINARY LOGS')
            result = []
            for r in rows:
                result.append({
                    'log_name': r.get('Log_name', ''),
                    'file_size': int(r.get('File_size', 0)),
                    'encrypted': r.get('Encrypted', 'No'),
                })
            return Response({'results': result})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    @action(detail=True, methods=['get'], url_path='binlog-status')
    def binlog_status(self, request, pk=None):
        """当前 binlog 写入位置 (SHOW MASTER STATUS)"""
        inst = self.get_object()
        try:
            rows = _mysql_query(inst, 'SHOW MASTER STATUS')
            if rows:
                r = rows[0]
                return Response({
                    'file': r.get('File', ''),
                    'position': r.get('Position', 0),
                    'binlog_do_db': r.get('Binlog_Do_DB', ''),
                    'binlog_ignore_db': r.get('Binlog_Ignore_DB', ''),
                    'executed_gtid_set': r.get('Executed_Gtid_Set', ''),
                })
            return Response({'file': '', 'position': 0})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    @action(detail=True, methods=['get'], url_path='binlog-events')
    def binlog_events(self, request, pk=None):
        """查看指定 binlog 文件的事件"""
        inst = self.get_object()
        log_name = request.query_params.get('log_name', '')
        offset = int(request.query_params.get('offset', 0))
        limit = int(request.query_params.get('limit', 100))
        if not log_name:
            return Response({'error': '请指定 binlog 文件名'}, status=400)
        try:
            sql = f"SHOW BINLOG EVENTS IN %s LIMIT %s OFFSET %s"
            rows = _mysql_query(inst, sql, params=(log_name, limit, offset))
            result = []
            for r in rows:
                result.append({
                    'log_name': r.get('Log_name', ''),
                    'pos': r.get('Pos', 0),
                    'event_type': r.get('Event_type', ''),
                    'server_id': r.get('Server_id', 0),
                    'end_log_pos': r.get('End_log_pos', 0),
                    'info': str(r.get('Info', ''))[:500],
                })
            return Response({'results': result})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    @action(detail=True, methods=['get'], url_path='binlog-config')
    def binlog_config(self, request, pk=None):
        """Binlog 相关配置变量"""
        inst = self.get_object()
        try:
            rows = _mysql_query(
                inst,
                "SHOW GLOBAL VARIABLES WHERE Variable_name IN "
                "('log_bin','binlog_format','binlog_row_image','expire_logs_days',"
                "'binlog_expire_logs_seconds','max_binlog_size','sync_binlog',"
                "'binlog_cache_size','gtid_mode','enforce_gtid_consistency')"
            )
            config = {r['Variable_name']: r['Value'] for r in rows}
            return Response(config)
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    @action(detail=True, methods=['post'], url_path='flush-binlogs')
    def flush_binlogs(self, request, pk=None):
        """刷新 binlog，创建新的 binlog 文件"""
        inst = self.get_object()
        try:
            _mysql_execute(inst, 'FLUSH BINARY LOGS')
            return Response({'message': 'Binlog 已刷新'})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    @action(detail=True, methods=['post'], url_path='purge-binlogs')
    def purge_binlogs(self, request, pk=None):
        """清理旧的 binlog"""
        inst = self.get_object()
        purge_to = request.data.get('purge_to', '').strip()
        purge_before = request.data.get('purge_before', '').strip()
        if not purge_to and not purge_before:
            return Response({'error': '请指定清理目标 (purge_to 或 purge_before)'}, status=400)
        try:
            if purge_to:
                _mysql_execute(inst, f"PURGE BINARY LOGS TO '{purge_to}'")
                return Response({'message': f'已清理至 {purge_to}'})
            else:
                _mysql_execute(inst, f"PURGE BINARY LOGS BEFORE '{purge_before}'")
                return Response({'message': f'已清理 {purge_before} 之前的 binlog'})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    # ══════════════════════════════════════════
    #  慢查询管理
    # ══════════════════════════════════════════

    @action(detail=True, methods=['get'], url_path='slow-query-config')
    def slow_query_config(self, request, pk=None):
        """慢查询相关配置"""
        inst = self.get_object()
        try:
            rows = _mysql_query(
                inst,
                "SHOW GLOBAL VARIABLES WHERE Variable_name IN "
                "('slow_query_log','slow_query_log_file','long_query_time',"
                "'log_queries_not_using_indexes','log_slow_admin_statements',"
                "'log_output','min_examined_row_limit')"
            )
            config = {r['Variable_name']: r['Value'] for r in rows}
            # 获取慢查询计数
            status_rows = _mysql_query(
                inst,
                "SHOW GLOBAL STATUS WHERE Variable_name = 'Slow_queries'"
            )
            config['slow_query_count'] = int(status_rows[0]['Value']) if status_rows else 0
            return Response(config)
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    @action(detail=True, methods=['post'], url_path='slow-query-toggle')
    def slow_query_toggle(self, request, pk=None):
        """启用/禁用慢查询日志"""
        inst = self.get_object()
        enable = request.data.get('enable', True)
        try:
            val = 'ON' if enable else 'OFF'
            _mysql_execute(inst, f"SET GLOBAL slow_query_log = '{val}'")
            return Response({'message': f'慢查询日志已{"开启" if enable else "关闭"}'})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    @action(detail=True, methods=['post'], url_path='slow-query-set-time')
    def slow_query_set_time(self, request, pk=None):
        """设置慢查询阈值"""
        inst = self.get_object()
        seconds = request.data.get('long_query_time')
        if seconds is None:
            return Response({'error': '请指定 long_query_time'}, status=400)
        try:
            _mysql_execute(inst, f"SET GLOBAL long_query_time = {float(seconds)}")
            return Response({'message': f'慢查询阈值已设为 {seconds}s'})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    @action(detail=True, methods=['get'], url_path='slow-queries')
    def slow_queries(self, request, pk=None):
        """获取慢查询记录 (从 mysql.slow_log 表或 performance_schema)"""
        inst = self.get_object()
        limit = int(request.query_params.get('limit', 50))
        source = request.query_params.get('source', 'auto')
        try:
            # 先尝试从 mysql.slow_log 读取
            if source in ('auto', 'table'):
                try:
                    rows = _mysql_query(
                        inst,
                        "SELECT start_time, user_host, query_time, lock_time, "
                        "rows_sent, rows_examined, db, sql_text "
                        "FROM mysql.slow_log ORDER BY start_time DESC LIMIT %s",
                        params=(limit,)
                    )
                    result = []
                    for r in rows:
                        result.append({
                            'start_time': str(r.get('start_time', '')),
                            'user_host': str(r.get('user_host', '')),
                            'query_time': str(r.get('query_time', '')),
                            'lock_time': str(r.get('lock_time', '')),
                            'rows_sent': r.get('rows_sent', 0),
                            'rows_examined': r.get('rows_examined', 0),
                            'db': str(r.get('db', '')),
                            'sql_text': str(r.get('sql_text', ''))[:2000],
                        })
                    return Response({'source': 'table', 'results': result})
                except Exception:
                    if source == 'table':
                        raise

            # 退而求其次：从 performance_schema 读取摘要
            rows = _mysql_query(
                inst,
                "SELECT schema_name, digest_text, count_star, "
                "ROUND(avg_timer_wait/1000000000, 3) as avg_time_ms, "
                "ROUND(sum_timer_wait/1000000000, 3) as total_time_ms, "
                "sum_rows_sent, sum_rows_examined, first_seen, last_seen "
                "FROM performance_schema.events_statements_summary_by_digest "
                "WHERE digest_text IS NOT NULL "
                "ORDER BY avg_timer_wait DESC LIMIT %s",
                params=(limit,)
            )
            result = []
            for r in rows:
                result.append({
                    'schema': str(r.get('schema_name', '')),
                    'digest_text': str(r.get('digest_text', ''))[:500],
                    'exec_count': r.get('count_star', 0),
                    'avg_time_ms': float(r.get('avg_time_ms', 0)),
                    'total_time_ms': float(r.get('total_time_ms', 0)),
                    'rows_sent': r.get('sum_rows_sent', 0),
                    'rows_examined': r.get('sum_rows_examined', 0),
                    'first_seen': str(r.get('first_seen', '')),
                    'last_seen': str(r.get('last_seen', '')),
                })
            return Response({'source': 'performance_schema', 'results': result})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    @action(detail=True, methods=['get'], url_path='slow-query-log-file')
    def slow_query_log_file(self, request, pk=None):
        """通过 SSH 读取慢查询日志文件尾部"""
        inst = self.get_object()
        lines = int(request.query_params.get('lines', 200))
        try:
            # 先获取日志文件路径
            rows = _mysql_query(
                inst,
                "SHOW GLOBAL VARIABLES WHERE Variable_name = 'slow_query_log_file'"
            )
            if not rows:
                return Response({'error': '未找到慢查询日志文件路径'}, status=400)
            log_file = rows[0]['Value']
            # 通过 SSH 读取文件尾部
            exit_code, out, err = _ssh_exec(
                inst.effective_ssh_host, inst.ssh_port,
                inst.ssh_user, inst.ssh_password,
                f'tail -n {lines} {log_file}',
            )
            if exit_code != 0:
                return Response({'error': err or '读取日志失败'}, status=400)
            return Response({'log_file': log_file, 'content': out})
        except Exception as e:
            return Response({'error': str(e)}, status=400)


# ────── SQL审核工单 ──────

from django.utils import timezone
from .models import SQLAuditOrder
from .serializers import SQLAuditOrderSerializer, SQLAuditOrderCreateSerializer


class SQLAuditOrderViewSet(CrudMixin, viewsets.ModelViewSet):
    queryset = SQLAuditOrder.objects.select_related('submitter', 'reviewer', 'instance').all()
    serializer_class = SQLAuditOrderSerializer
    permission_classes = [IsAuthenticated, RBACPermission]
    search_fields = ['title', 'sql_content', 'database']
    rbac_perms = {
        'list': 'sql_audit_view', 'retrieve': 'sql_audit_view',
        'create': 'sql_audit_submit',
        'update': 'sql_audit_submit', 'partial_update': 'sql_audit_submit',
        'destroy': 'sql_audit_submit',
        'approve': 'sql_audit_review',
        'reject': 'sql_audit_review',
        'execute': 'sql_audit_execute',
    }
    pagination_class = StandardPagination

    def get_serializer_class(self):
        if self.action == 'create':
            return SQLAuditOrderCreateSerializer
        return SQLAuditOrderSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        # 筛选状态
        status_filter = self.request.query_params.get('status')
        if status_filter:
            qs = qs.filter(status=status_filter)
        # 筛选我提交的
        mine = self.request.query_params.get('mine')
        if mine == '1':
            qs = qs.filter(submitter=self.request.user)
        return qs

    def perform_create(self, serializer):
        serializer.save(submitter=self.request.user)

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        order = self.get_object()
        if order.status != 'pending':
            return Response({'error': '只能审核待审核状态的工单'}, status=400)
        comment = request.data.get('comment', '')
        order.status = 'approved'
        order.reviewer = request.user
        order.review_comment = comment
        order.review_time = timezone.now()
        order.save()
        return Response({'detail': '已通过', 'status': order.status})

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        order = self.get_object()
        if order.status != 'pending':
            return Response({'error': '只能审核待审核状态的工单'}, status=400)
        comment = request.data.get('comment', '')
        if not comment:
            return Response({'error': '驳回必须填写审核意见'}, status=400)
        order.status = 'rejected'
        order.reviewer = request.user
        order.review_comment = comment
        order.review_time = timezone.now()
        order.save()
        return Response({'detail': '已驳回', 'status': order.status})

    @action(detail=True, methods=['post'])
    def execute(self, request, pk=None):
        order = self.get_object()
        if order.status != 'approved':
            return Response({'error': '只能执行已通过的工单'}, status=400)
        instance = order.instance
        try:
            with _mysql_conn_ctx(instance, order.database) as conn:
                cur = conn.cursor()
                statements = [s.strip() for s in order.sql_content.split(';') if s.strip()]
                results = []
                for stmt in statements:
                    cur.execute(stmt)
                    if cur.description:
                        cols = [c[0] for c in cur.description]
                        rows = cur.fetchall()
                        results.append(f"-- {stmt}\n=> {len(rows)} rows returned")
                    else:
                        results.append(f"-- {stmt}\n=> {cur.rowcount} rows affected")
                conn.commit()
            order.status = 'executed'
            order.execute_time = timezone.now()
            order.execute_result = '\n'.join(results)
            order.save()
            return Response({'detail': '执行成功', 'result': order.execute_result})
        except Exception as e:
            order.status = 'failed'
            order.execute_time = timezone.now()
            order.execute_result = str(e)
            order.save()
            return Response({'error': f'执行失败: {e}', 'result': str(e)}, status=400)
