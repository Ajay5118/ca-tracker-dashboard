from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.filters import SearchFilter
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend

from apps.accounts.permissions import IsAdminUser, IsInternOrAdmin
from .models import Client
from .serializers import ClientSerializer, ClientDropdownSerializer


class ClientViewSet(viewsets.ModelViewSet):
    serializer_class = ClientSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter]
    search_fields = ['name', 'pan', 'gstin']
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']

    def get_permissions(self):
        if self.action in ['list', 'retrieve', 'tasks', 'dropdown']:
            return [IsInternOrAdmin()]
        return [IsAdminUser()]

    def get_queryset(self):
        return Client.objects.filter(is_active=True)

    def destroy(self, request, *args, **kwargs):
        client = self.get_object()
        client.is_active = False
        client.save(update_fields=['is_active'])
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['get'])
    def tasks(self, request, pk=None):
        from apps.tasks.models import Task
        from apps.tasks.serializers import TaskSerializer

        client = self.get_object()
        qs = Task.objects.filter(client=client).select_related(
            'client', 'assigned_to'
        ).prefetch_related('daily_logs')
        serializer = TaskSerializer(qs, many=True, context={'request': request})
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def dropdown(self, request):
        clients = Client.objects.filter(is_active=True).only('id', 'name')
        serializer = ClientDropdownSerializer(clients, many=True)
        return Response(serializer.data)
