from rest_framework import serializers
from .models import AnsibleHost, Credential, Inventory, Playbook, TaskExecution


class AnsibleHostSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = AnsibleHost
        fields = '__all__'
        extra_kwargs = {
            'ssh_password': {'write_only': True},
            'ssh_key': {'write_only': True},
        }


class CredentialSerializer(serializers.ModelSerializer):
    type_display = serializers.CharField(source='get_credential_type_display', read_only=True)

    class Meta:
        model = Credential
        fields = '__all__'
        extra_kwargs = {
            'password': {'write_only': True},
            'private_key': {'write_only': True},
        }


class InventorySerializer(serializers.ModelSerializer):
    source_type_display = serializers.CharField(source='get_source_type_display', read_only=True)
    ansible_host_name = serializers.CharField(source='ansible_host.name', read_only=True, default='')

    class Meta:
        model = Inventory
        fields = '__all__'


class PlaybookSerializer(serializers.ModelSerializer):
    type_display = serializers.CharField(source='get_playbook_type_display', read_only=True)

    class Meta:
        model = Playbook
        fields = '__all__'


class TaskExecutionSerializer(serializers.ModelSerializer):
    task_type_display = serializers.CharField(source='get_task_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    ansible_host_name = serializers.CharField(source='ansible_host.name', read_only=True, default='')
    credential_name = serializers.CharField(source='credential.name', read_only=True, default='')
    inventory_name = serializers.CharField(source='inventory.name', read_only=True, default='')
    playbook_name = serializers.CharField(source='playbook.name', read_only=True, default='')

    class Meta:
        model = TaskExecution
        fields = '__all__'
