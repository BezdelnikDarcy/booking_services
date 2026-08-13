from rest_framework import filters
from rest_framework import generics
from booking_manager.models import EmployeeService
from booking_manager.v1.serializers.employee_service import EmployeeServiceSerializer
from booking_manager.v1.filters.employee_service import EmployeeServiceQueryFilter
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import status
from rest_framework.response import Response
from django.http import Http404
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny
from account.models.users import UserType

from booking_manager.v1.permissions import IsAdmin


@extend_schema(tags=["EmployeeService"])
class EmployeeServiceListApiView(generics.ListCreateAPIView):
    filter_backends = [DjangoFilterBackend,
                       filters.OrderingFilter,
                       filters.SearchFilter,]
    filterset_class = EmployeeServiceQueryFilter
    serializer_class = EmployeeServiceSerializer

    search_fields = [
        "service__name",
        "employee__user__first_name",
    ]
    ordering_fields = [
        "price",
        "duration",
    ]
    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAdmin()]
        return [AllowAny()]

    queryset = EmployeeService.objects.filter(is_active=True).select_related('service__category')

    @extend_schema(
        summary="Создать услугу мастера",
        description="Создаёт услугу мастера",
        request=EmployeeServiceSerializer,
        responses={201: EmployeeServiceSerializer},
    )
    def post(self, request):
        serializer = EmployeeServiceSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)



@extend_schema(tags=["EmployeeService"])
class EmployeeServiceDetailApiView(APIView):
    serializer_class = EmployeeServiceSerializer

    def get_permissions(self):
        if self.request.method == "PUT":
            return [IsAdmin()]
        return [AllowAny()]

    def get_object(self, pk):
        try:
            return EmployeeService.objects.get(pk=pk)
        except EmployeeService.DoesNotExist:
            raise Http404

    @extend_schema(
        summary="Получить услугу мастера",
        description="Возвращает услугу мастера по идентификатору",
        responses={200: EmployeeServiceSerializer},
    )
    def get(self, request, pk):
        employee_service = self.get_object(pk)
        if not employee_service.is_active:
            if not request.user.is_authenticated or request.user.user_type == UserType.CLIENT:
                raise Http404
        serializer = EmployeeServiceSerializer(employee_service)
        return Response(serializer.data)

    @extend_schema(
        summary="Изменить услугу мастера",
        description="Изменяет услугу мастера по идентификатору",
        request=EmployeeServiceSerializer,
        responses={200: EmployeeServiceSerializer},
    )
    def put(self, request, pk):
        employee_service = self.get_object(pk)
        serializer = EmployeeServiceSerializer(employee_service, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
