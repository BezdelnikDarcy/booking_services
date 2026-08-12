from decimal import Decimal
from rest_framework.test import APITestCase, APIClient
from django.urls import reverse
from booking_manager.models.employee_service import EmployeeService
from rest_framework import status
from tests.factories.services import ServicesFactory, TEST_SERVICE_PRICE, TEST_SERVICE_DURATION, \
    EmployeeServicesFactory
from tests.factories.users import AdminFactory, TEST_PASSWORD, EmployeeFactory, ClientFactory


class TestAdminEmployeeServiceAPI(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin_user = AdminFactory()
        token_url = reverse('token_obtain_pair')
        response = self.client.post(token_url, data={
            'email': self.admin_user.email,
            'password': TEST_PASSWORD,
        })
        self.access_token = response.data['access']
        self.client.credentials(HTTP_AUTHORIZATION=f"JWT {self.access_token}")



    #Тест создание услуги мастера, я опустил момент создания категории и самой услуги
    def test_create_employee_service_success(self):
        employee = EmployeeFactory()
        service = ServicesFactory()


        employee_service_create_url = reverse('employee-services')
        data = {
            'employee': employee.employee_profile.id,
            'service': service.id,
            'price': TEST_SERVICE_PRICE,
            'duration': TEST_SERVICE_DURATION,
        }
        response = self.client.post(employee_service_create_url, data=data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(EmployeeService.objects.count(), 1)

    #Тест изменение услуги мастера
    def test_update_employee_service_success(self):
        employee = EmployeeFactory()
        service = ServicesFactory()


        employee_service = EmployeeServicesFactory(employee=employee.employee_profile, service=service)
        employee_service_update_url = reverse('employee-service', args=[employee_service.id])
        data = {
            'employee': employee.employee_profile.id,
            'service': service.id,
            'price': 70,
            'duration': 35,
        }

        response = self.client.put(employee_service_update_url, data=data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        employee_service.refresh_from_db()
        self.assertEqual(EmployeeService.objects.count(), 1)
        self.assertEqual(employee_service.price, Decimal("70.00"))
        self.assertEqual(employee_service.duration, 35)


    #Тест на фильтрацию по мастеру или услуге
    def test_filter_employee_service(self):
        service = ServicesFactory()
        for num in range(15):
            employee = EmployeeFactory()
            EmployeeServicesFactory(employee=employee.employee_profile, service=service, price=TEST_SERVICE_PRICE+10*num, duration=TEST_SERVICE_DURATION+5*num)

        employee_service_filter_url = reverse('employee-services')
        data = {
            'price__min': 80,
            'price__max': 120,
            'duration__min': 40,
            'duration__max': 65,
        }
        #всего лишь 3 пересечения данного фильтра, проверим статус код и кол-во пересечений
        response = self.client.get(employee_service_filter_url, data=data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data.get('results', response.data)
        self.assertEqual(len(results), 3)

    #Тест поиска в услугах мастерах
    def test_search_employee_service(self):
        service = ServicesFactory()
        for num in range(15):
            employee = EmployeeFactory(
                first_name=f"Employee_{num}",
            )
            EmployeeServicesFactory(service=service, employee=employee.employee_profile)


        employee_service_filter_url = reverse('employee-services')
        data = {"search": "oyee_1"}
        response = self.client.get(employee_service_filter_url, data=data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data.get('results', response.data)
        self.assertEqual(len(results), 6)


    #Проверка пагинации
    def test_paginate_employee_service(self):
        service = ServicesFactory()
        for num in range(15):
            employee = EmployeeFactory()
            EmployeeServicesFactory(employee=employee.employee_profile, service=service, price=TEST_SERVICE_PRICE+10*num, duration=TEST_SERVICE_DURATION+5*num)

        employee_service_filter_url = reverse('employee-services')
        #Первая страница(по дефолту 10 записей)
        response = self.client.get(employee_service_filter_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Проверка кол-во записей на стринице
        self.assertEqual(len(response.data['results']), 10)
        #Проверка общего кол-во записей
        self.assertEqual(response.data['count'], 15)
        #Проверка, что страница "next" существует
        self.assertIsNotNone(response.data['next'])
        #Проверка, что преведущей записи нет
        self.assertIsNone(response.data['previous'])


        #Проверка второй страницы (offset = 10
        response = self.client.get(employee_service_filter_url, {"offset": 10})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Проверка кол-во записей на стринице
        self.assertEqual(len(response.data['results']), 5)
        #Проверка, что следующей записи нет
        self.assertIsNone(response.data['next'])
        # Проверка, что страница "previous" существует
        self.assertIsNotNone(response.data['previous'])

    #Тест на ввод не корректной цены
    def test_not_valid_price(self):
        service = ServicesFactory()
        employee = EmployeeFactory()
        employee_service_create_url = reverse('employee-services')
        data = {
            'employee': employee.employee_profile.id,
            'service': service.id,
            'price': -10,
            'duration': TEST_SERVICE_DURATION,
        }

        response = self.client.post(employee_service_create_url, data=data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(EmployeeService.objects.count(), 0)


    #Тест ввода не корректной длительности
    def test_not_valid_duration(self):
        service = ServicesFactory()
        employee = EmployeeFactory()
        employee_service_create_url = reverse('employee-services')
        data = {
            'employee': employee.employee_profile.id,
            'service': service.id,
            'price': TEST_SERVICE_PRICE,
            'duration': 3,
        }

        response = self.client.post(employee_service_create_url, data=data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(EmployeeService.objects.count(), 0)


    #Тест ввода не корретного индетификационного номера сервиса
    def test_not_valid_id_service(self):
        employee = EmployeeFactory()
        employee_service_create_url = reverse('employee-services')
        data = {
            'employee': employee.employee_profile.id,
            'service': 777,
            'price': TEST_SERVICE_PRICE,
            'duration': TEST_SERVICE_DURATION,
        }

        response = self.client.post(employee_service_create_url, data=data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(EmployeeService.objects.count(), 0)


class TestClientEmployeeServiceAPI(APITestCase):
    def setUp(self):
         self.client = APIClient()

         self.client_user = ClientFactory()
         token_url = reverse('token_obtain_pair')
         response = self.client.post(token_url, data={
             'email': self.client_user.email,
             'password': TEST_PASSWORD,
         })
         self.access_token = response.data['access']

         self.client.credentials(HTTP_AUTHORIZATION=f"JWT {self.access_token}")

         self.name_service = "test_name_service"

         self.service = ServicesFactory()
         self.employee_user = EmployeeFactory()

         self.employee_service = EmployeeServicesFactory(service=self.service, employee=self.employee_user.employee_profile)


    #Тест создания услуги мастера без прав доступа
    def test_user_create_employee_service(self):
        employee_service_create_url = reverse('employee-services')
        data = {
            'employee': self.employee_user.employee_profile.id,
            'service': self.service.id,
            'price': TEST_SERVICE_PRICE,
            'duration': TEST_SERVICE_DURATION,
        }
        response = self.client.post(employee_service_create_url, data=data)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        #Проверяем, что не добавилось услуг, помимо услуги созданой в setUp
        self.assertEqual(EmployeeService.objects.count(), 1)


    #Тест создание услуги мастера неавторизованым пользователем
    def test_unauthorized_create_employee_service(self):
        self.client.credentials(user=None)
        employee_service_create_url = reverse('employee-services')
        data = {
            'employee': self.employee_user.employee_profile.id,
            'service': self.service.id,
            'price': TEST_SERVICE_PRICE,
            'duration': TEST_SERVICE_DURATION,
        }
        response = self.client.post(employee_service_create_url, data=data)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        #Проверяем, что не добавилось услуг, помимо услуги созданой в setUp
        self.assertEqual(EmployeeService.objects.count(), 1)

    #Тест получения несуществующей записи
    def test_get_employee_service_not_found(self):
        employee_service_get_detail_url = reverse('employee-service', args=[888])
        response = self.client.get(employee_service_get_detail_url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


    #Тест получения информации об услугах мастеров неавторизованым пользователем
    def test_unauthorized_get_all_employee_services(self):
        self.client.credentials(user=None)
        employee_service_get_url = reverse('employee-services')
        response = self.client.get(employee_service_get_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    #Тест получения существующей услуги неавторизованым пользователем
    def test_unauthorized_get_employee_service_detail(self):
        self.client.credentials(user=None)
        employee_service_detail_get_url = reverse('employee-service', args=[self.employee_service.id])
        response = self.client.get(employee_service_detail_get_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], self.employee_service.id)

    #Тест на создание услуги неавотризованым пользователем
    def test_unauthorized_put_employee_service(self):

        self.client.credentials(user=None)
        employee_service_detail_put_url = reverse('employee-service', args=[self.employee_service.id])
        data = {
            'employee': self.employee_user.employee_profile.id,
            'service': self.service.id,
            'price': 70,
            'duration': 35,
        }
        response = self.client.post(employee_service_detail_put_url, data=data)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.employee_service.refresh_from_db()
        self.assertEqual(self.employee_service.price, Decimal(TEST_SERVICE_PRICE))
        self.assertEqual(self.employee_service.duration, TEST_SERVICE_DURATION)

    #Тест создания услуги клиентом
    def test_client_put_employee_service(self):

        employee_service_detail_put_url = reverse('employee-service', args=[self.employee_service.id])
        data = {
            'employee': self.employee_user.employee_profile.id,
            'service': self.service.id,
            'price': 70,
            'duration': 35,
        }
        response = self.client.post(employee_service_detail_put_url, data=data)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.employee_service.refresh_from_db()
        self.assertEqual(self.employee_service.price, Decimal(TEST_SERVICE_PRICE))
        self.assertEqual(self.employee_service.duration, TEST_SERVICE_DURATION)
