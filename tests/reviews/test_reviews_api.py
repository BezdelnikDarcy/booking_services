from datetime import  datetime
from django.utils import timezone
from rest_framework.test import APITestCase, APIClient
from account.models.users import Users
from django.urls import reverse
from booking_manager.models.bookings import Bookings
from booking_manager.models.categories import Categories
from booking_manager.models.services import Services
from booking_manager.models.employee_service import EmployeeService
from booking_manager.models.salon_schedule import SalonSchedule
from booking_manager.models.employee_schedule import EmployeeSchedule
from booking_manager.models import EmployeeDayOff
from booking_manager.services.booking_service import BookingService
from booking_manager.services.employee_schedule_service import EmployeeScheduleService
from booking_manager.services.employee_day_off_service import EmployeeDayOffService

from account.models.users import UserType
from rest_framework import status

from booking_manager.constants import ServiceStatus

from booking_manager.models import Reviews
from tests.factories.services import  EmployeeServicesFactory
from tests.factories.users import  TEST_PASSWORD, EmployeeFactory, ClientFactory


class TestClientReviewsAPI(APITestCase):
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
        self.employee_user = EmployeeFactory()
        self.employee_service = EmployeeServicesFactory(employee=self.employee_user.employee_profile)
        self.start_at = timezone.make_aware(
            datetime(2026, 7, 14, 12, 0)
        )
        self.booking = Bookings.objects.create(client=self.client_user.client_profile, employee_service=self.employee_service, start_at=self.start_at)
        BookingService.complete_booking(booking=self.booking)



    #Тест создание отзыва
    def test_create_reviews_success(self):
        text = "test review text"
        rating = 3

        review_create_url = reverse('reviews')
        data = {
            'employee': self.employee_user.employee_profile.id,
            'service': self.employee_service.service.id,
            'booking': self.booking.id,
            'text': text,
            'rating': rating,
        }
        response = self.client.post(review_create_url, data=data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Reviews.objects.count(), 1)
        review = Reviews.objects.first()
        self.assertEqual(review.client, self.client_user.client_profile)
        self.assertEqual(review.employee, self.employee_user.employee_profile)
        self.assertEqual(review.service, self.employee_service.service)
        self.assertEqual(review.booking, self.booking)
        self.assertEqual(review.text, text)
        self.assertEqual(review.rating, rating)


    #Тест невозможности создать отзыв не на свою запись
    def test_cannot_create_reviews_other_client(self):
        client_user_2 = ClientFactory()
        booking_2 = Bookings.objects.create(
            client=client_user_2.client_profile,
            employee_service=self.employee_service,
            start_at=self.start_at
        )
        BookingService.complete_booking(booking=booking_2)


        text = "test review text"
        rating = 3

        review_create_url = reverse('reviews')
        data = {
            'employee': self.employee_user.employee_profile.id,
            'service': self.employee_service.service.id,
            'booking': booking_2.id,
            'text': text,
            'rating': rating,
        }
        response = self.client.post(review_create_url, data=data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Reviews.objects.count(), 0)

    #Тест невозможности создать отзыв другому мастеру
    def test_cannot_create_reviews_other_employee(self):
        employee_user_2 = EmployeeFactory()


        text = "test review text"
        rating = 3

        review_create_url = reverse('reviews')
        data = {
            'employee': employee_user_2.employee_profile.id,
            'service': self.employee_service.service.id,
            'booking': self.booking.id,
            'text': text,
            'rating': rating,
        }
        response = self.client.post(review_create_url, data=data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Reviews.objects.count(), 0)

    # Тест невозможности создать отзыв другой записи
    def test_cannot_create_reviews_other_booking(self):
        employee_service_2 = EmployeeServicesFactory(employee=self.employee_user.employee_profile)
        booking_2 = Bookings.objects.create(
            client=self.client_user.client_profile,
            employee_service=employee_service_2,
            start_at=self.start_at
        )
        BookingService.complete_booking(booking=booking_2)
        text = "test review text"
        rating = 3
        review_create_url = reverse('reviews')
        data = {
            'employee': self.employee_user.employee_profile.id,
            'service': self.employee_service.service.id,
            'booking': booking_2.id,
            'text': text,
            'rating': rating,
        }
        response = self.client.post(review_create_url, data=data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Reviews.objects.count(), 0)

    #Тест невозможности создать отзыв на не завершённую запись
    def test_cannot_create_reviews_not_complete_booking(self):
        booking_2 = Bookings.objects.create(
            client=self.client_user.client_profile,
            employee_service=self.employee_service,
            start_at=self.start_at
        )


        text = "test review text"
        rating = 3

        review_create_url = reverse('reviews')
        data = {
            'employee': self.employee_user.employee_profile.id,
            'service': self.employee_service.service.id,
            'booking': booking_2.id,
            'text': text,
            'rating': rating,
        }
        response = self.client.post(review_create_url, data=data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Reviews.objects.count(), 0)


    #Тест невозможности создать повторый отзыв
    def test_cannot_create_repeat_reviews(self):
        text = "test review text"
        rating = 3
        Reviews.objects.create(
            client=self.client_user.client_profile,
            employee=self.employee_user.employee_profile,
            service=self.employee_service.service,
            booking=self.booking,
            rating=rating,
        )

        review_create_url = reverse('reviews')
        data = {
            'employee': self.employee_user.employee_profile.id,
            'service': self.employee_service.service.id,
            'booking': self.booking.id,
            'text': text,
            'rating': rating,
        }
        response = self.client.post(review_create_url, data=data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Reviews.objects.count(), 1)