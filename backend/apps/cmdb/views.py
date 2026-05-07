import io
from django.http import HttpResponse
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser
from apps.accounts.permissions import RBACPermission
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

from .models import Host, HostGroup
from .serializers import HostSerializer, HostGroupSerializer

TEMPLATE_COLUMNS = [
    ('hostname', '主机名', 20),
    ('ip_address', 'IP地址', 18),
    ('port', 'SSH端口', 10),
    ('ssh_user', 'SSH用户', 12),
    ('ssh_password', 'SSH密码', 18),
    ('os_type', '操作系统', 12),
    ('cpu', 'CPU', 15),
    ('memory', '内存', 10),
    ('disk', '磁盘', 15),
    ('status', '状态(online/offline/maintenance)', 30),
    ('groups', '主机组(逗号分隔)', 20),
    ('description', '描述', 25),
]


def _build_excel_response(wb, filename):
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    resp = HttpResponse(buf.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    resp['Content-Disposition'] = f'attachment; filename="{filename}"'
    return resp


class HostViewSet(viewsets.ModelViewSet):
    queryset = Host.objects.all()
    serializer_class = HostSerializer
    permission_classes = [IsAuthenticated, RBACPermission]
    rbac_perms = {
        'list': 'cmdb_view', 'retrieve': 'cmdb_view',
        'create': 'cmdb_edit', 'update': 'cmdb_edit', 'partial_update': 'cmdb_edit',
        'destroy': 'cmdb_delete', 'batch_delete': 'cmdb_delete',
        'import_hosts': 'cmdb_edit', 'export': 'cmdb_view',
    }

    def get_queryset(self):
        qs = Host.objects.all()
        search = self.request.query_params.get('search', '')
        if search:
            qs = qs.filter(hostname__icontains=search) | qs.filter(ip_address__icontains=search)
        group_id = self.request.query_params.get('group', '')
        if group_id:
            qs = qs.filter(groups__id=group_id)
        status_filter = self.request.query_params.get('status', '')
        if status_filter:
            qs = qs.filter(status=status_filter)
        return qs.distinct()

    @action(detail=False, methods=['get'])
    def all(self, request):
        hosts = Host.objects.all().values('id', 'hostname', 'ip_address')
        return Response(list(hosts))

    @action(detail=False, methods=['post'], url_path='batch-delete')
    def batch_delete(self, request):
        ids = request.data.get('ids', [])
        if not ids:
            return Response({'detail': '请选择要删除的项'}, status=status.HTTP_400_BAD_REQUEST)
        deleted, _ = Host.objects.filter(id__in=ids).delete()
        return Response({'deleted': deleted})

    @action(detail=False, methods=['post'], url_path='export')
    def export_hosts(self, request):
        ids = request.data.get('ids', [])
        if ids:
            hosts = Host.objects.filter(id__in=ids)
        else:
            hosts = Host.objects.all()

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = '主机列表'

        header_font = Font(bold=True, color='FFFFFF')
        header_fill = PatternFill(start_color='1a0c30', end_color='1a0c30', fill_type='solid')
        thin_border = Border(
            left=Side(style='thin'), right=Side(style='thin'),
            top=Side(style='thin'), bottom=Side(style='thin'),
        )

        headers = [col[1] for col in TEMPLATE_COLUMNS]
        for ci, h in enumerate(headers, 1):
            cell = ws.cell(row=1, column=ci, value=h)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal='center')
            cell.border = thin_border
            ws.column_dimensions[cell.column_letter].width = TEMPLATE_COLUMNS[ci - 1][2]

        for ri, host in enumerate(hosts, 2):
            group_names = ','.join(g.name for g in host.groups.all())
            row_data = [
                host.hostname, host.ip_address, host.port, host.ssh_user, '',
                host.os_type, host.cpu, host.memory, host.disk,
                host.status, group_names, host.description,
            ]
            for ci, val in enumerate(row_data, 1):
                cell = ws.cell(row=ri, column=ci, value=val)
                cell.border = thin_border

        return _build_excel_response(wb, 'hosts_export.xlsx')

    @action(detail=False, methods=['get'], url_path='template')
    def download_template(self, request):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = '主机导入模板'

        header_font = Font(bold=True, color='FFFFFF')
        header_fill = PatternFill(start_color='1a0c30', end_color='1a0c30', fill_type='solid')
        thin_border = Border(
            left=Side(style='thin'), right=Side(style='thin'),
            top=Side(style='thin'), bottom=Side(style='thin'),
        )

        for ci, (field, label, width) in enumerate(TEMPLATE_COLUMNS, 1):
            cell = ws.cell(row=1, column=ci, value=label)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal='center')
            cell.border = thin_border
            ws.column_dimensions[cell.column_letter].width = width

        example = ['web-server-01', '192.168.1.100', 22, 'root', 'password123',
                   'Linux', '4核', '8GB', '100GB', 'online', '生产组,Web组', '示例主机']
        for ci, val in enumerate(example, 1):
            cell = ws.cell(row=2, column=ci, value=val)
            cell.border = thin_border
            cell.font = Font(color='999999', italic=True)

        return _build_excel_response(wb, 'hosts_import_template.xlsx')

    @action(detail=False, methods=['post'], url_path='import', parser_classes=[MultiPartParser])
    def import_hosts(self, request):
        file = request.FILES.get('file')
        if not file:
            return Response({'detail': '请上传文件'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            wb = openpyxl.load_workbook(file)
            ws = wb.active
        except Exception:
            return Response({'detail': '文件格式错误，请使用xlsx格式'}, status=status.HTTP_400_BAD_REQUEST)

        field_keys = [col[0] for col in TEMPLATE_COLUMNS]
        created = 0
        errors = []

        for ri, row in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
            if not row or not row[0]:
                continue
            data = {}
            for ci, key in enumerate(field_keys):
                val = row[ci] if ci < len(row) else None
                if val is not None:
                    data[key] = val

            hostname = str(data.get('hostname', '')).strip()
            ip_address = str(data.get('ip_address', '')).strip()
            if not hostname or not ip_address:
                errors.append(f'第{ri}行: 主机名和IP地址为必填项')
                continue

            group_str = str(data.get('groups', '') or '').strip()
            group_names = [n.strip() for n in group_str.split(',') if n.strip()] if group_str else []

            try:
                host = Host.objects.create(
                    hostname=hostname,
                    ip_address=ip_address,
                    port=int(data.get('port', 22) or 22),
                    ssh_user=str(data.get('ssh_user', 'root') or 'root').strip(),
                    ssh_password=str(data.get('ssh_password', '') or '').strip(),
                    os_type=str(data.get('os_type', 'Linux') or 'Linux').strip(),
                    cpu=str(data.get('cpu', '') or '').strip(),
                    memory=str(data.get('memory', '') or '').strip(),
                    disk=str(data.get('disk', '') or '').strip(),
                    status=str(data.get('status', 'offline') or 'offline').strip(),
                    description=str(data.get('description', '') or '').strip(),
                )
                for gn in group_names:
                    grp, _ = HostGroup.objects.get_or_create(name=gn)
                    host.groups.add(grp)
                created += 1
            except Exception as e:
                errors.append(f'第{ri}行: {str(e)}')

        result = {'created': created}
        if errors:
            result['errors'] = errors
        return Response(result, status=status.HTTP_201_CREATED if created else status.HTTP_400_BAD_REQUEST)


class HostGroupViewSet(viewsets.ModelViewSet):
    queryset = HostGroup.objects.all()
    serializer_class = HostGroupSerializer
    permission_classes = [IsAuthenticated, RBACPermission]
    rbac_perms = {
        'list': 'cmdb_view', 'retrieve': 'cmdb_view',
        'create': 'cmdb_edit', 'update': 'cmdb_edit', 'partial_update': 'cmdb_edit',
        'destroy': 'cmdb_delete', 'batch_delete': 'cmdb_delete',
    }

    def get_queryset(self):
        qs = HostGroup.objects.all()
        search = self.request.query_params.get('search', '')
        if search:
            qs = qs.filter(name__icontains=search)
        return qs

    @action(detail=False, methods=['get'])
    def all(self, request):
        groups = HostGroup.objects.all().values('id', 'name')
        return Response(list(groups))

    @action(detail=False, methods=['post'], url_path='batch-delete')
    def batch_delete(self, request):
        ids = request.data.get('ids', [])
        if not ids:
            return Response({'detail': '请选择要删除的项'}, status=status.HTTP_400_BAD_REQUEST)
        deleted, _ = HostGroup.objects.filter(id__in=ids).delete()
        return Response({'deleted': deleted})
