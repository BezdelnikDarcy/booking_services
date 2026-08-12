from django.core.exceptions import ValidationError
from booking_manager.models.reviews import Reviews
from booking_manager.constants import BookingStatus
from django.utils import timezone

class ReviewsService:

    @staticmethod
    def _validate_client_get_service(booking, client):
        if booking.client != client:
            raise ValidationError(
                "Отзыв может оставить на свою запись"
            )

    @staticmethod
    def _validate_review_on_employee_service(booking, employee):
        if booking.employee != employee:
            raise ValidationError(
                "Отзыв должен быть на мастера из записи"
            )


    @staticmethod
    def _validate_can_add_reviews_completed_booking(booking):
        if booking.status != BookingStatus.COMPLETED:
            raise ValidationError(
                "Можно оставить отзыв только после завершения записи"
            )

    @staticmethod
    def _validate_cannot_add_repeat_reviews(booking, client, employee):
        if Reviews.objects.filter(
                booking=booking,
                client=client,
                employee=employee,
        ).exists():
            raise ValidationError(
                "Вы уже оставляли отзыв на эту услугу"
            )

    @staticmethod
    def _validate_cannot_create_review_with_other_service(booking, service):
        if booking.employee_service.service != service:
            raise ValidationError(
                "Нельзя оставить отзыв на услугу, не соответсвующую записи"
            )


    @staticmethod
    def create_reviews(client, employee, service, booking, rating, **kwargs):
        #Проверка отзыва клиента на свою запись
        ReviewsService._validate_client_get_service(booking, client)
        #Проверка отзыва клиента на мастера выполнявшего запись
        ReviewsService._validate_review_on_employee_service(booking, employee)
        #Проверка отзыва, что услуга завершена
        ReviewsService._validate_can_add_reviews_completed_booking(booking)
        #Проверка на повторный отзыв
        ReviewsService._validate_cannot_add_repeat_reviews(booking, client, employee)
        #Проверка невозможности создания отзыва не на свой сервис
        ReviewsService._validate_cannot_create_review_with_other_service(booking, service)

        review = Reviews.objects.create(
            client=client,
            employee=employee,
            service=service,
            booking=booking,
            rating=rating,
            **kwargs
        )
        review.save()
        return review


    @staticmethod
    def moderate_review(review, comment=None):
        if review.is_deleted:
            raise ValidationError(
                "Нельзя модерировать удалённый отзыв"
            )

        review.is_moderated = True
        review.moderated_at = timezone.now()

        if comment:
            review.moderation_comment = comment

        review.save(update_fields=['moderation_comment', 'is_moderated', 'moderated_at'])

        review.employee.update_rating()
        review.employee.update_reviews_count()
        return review


    @staticmethod
    def delete_review(review, comment=None):
        review.is_deleted = True
        review.is_moderated = True
        review.moderated_at = timezone.now()
        if comment:
            review.moderation_comment = comment
        review.save(update_fields=['moderation_comment', 'is_deleted', 'moderated_at', 'is_moderated'])

        review.employee.update_rating()
        review.employee.update_reviews_count()