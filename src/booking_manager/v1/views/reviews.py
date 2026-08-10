from booking_manager.models import Reviews
from booking_manager.v1.serializers.reviews import ReviewsSerializer, ReviewModerateSerializer
from rest_framework.exceptions import PermissionDenied, NotAuthenticated
from rest_framework import status
from rest_framework.response import Response
from django.http import Http404
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny, IsAdminUser
from account.models.users import UserType
from booking_manager.services.reviews_service import ReviewsService


class ReviewActionBaseView(APIView):
    def get_object(self,request, pk):
        try:
            review = Reviews.objects.get(pk=pk)
        except Reviews.DoesNotExist:
            raise Http404
        return review

@extend_schema(tags=["Reviews"])
class ReviewListApiView(APIView):
    serializer_class = ReviewsSerializer
    permission_classes = (AllowAny,)

    @extend_schema(
        summary="Получить список отзывов",
        description="Возвращает список всех отзывов",
        responses={200: ReviewsSerializer(many=True)},
    )
    def get(self, request):
        if request.user.is_authenticated and request.user.user_type != UserType.CLIENT:
            reviews = Reviews.objects.all()
        else:
            reviews = Reviews.objects.filter(
                is_moderated=True,
                is_deleted=False,
            )
        serializer = ReviewsSerializer(reviews, many=True)
        return Response(serializer.data)

    @extend_schema(
        summary="Создать отзыв",
        description="Создаёт отзыв",
        request=ReviewsSerializer,
        responses={201: ReviewsSerializer},
    )
    def post(self, request):
        if not request.user.is_authenticated:
            raise NotAuthenticated("Необходимо авторизоваться.")
        if request.user.user_type != UserType.CLIENT :
            raise PermissionDenied("Отзывы могут оставлять только клиенты.")
        serializer = ReviewsSerializer(data=request.data, context={"request": request})
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(tags=["Reviews"])
class ReviewDetailApiView(APIView):
    serializer_class = ReviewsSerializer
    permission_classes = (AllowAny,)

    def get_object(self, pk):
        try:
            return Reviews.objects.get(pk=pk)
        except Reviews.DoesNotExist:
            raise Http404

    @extend_schema(
        summary="Получить отзыв",
        description="Возвращает отзыв по идентификатору",
        responses={200: ReviewsSerializer},
    )
    def get(self, request, pk):
        review = self.get_object(pk)
        if not review.is_moderated or review.is_deleted:
            if not request.user.is_authenticated:
                raise Http404
            if request.user.user_type == UserType.CLIENT:
                raise Http404
        serializer = ReviewsSerializer(review)
        return Response(serializer.data)

    @extend_schema(
        summary="Изменить отзыв",
        description="Изменяет отзыв по идентификатору",
        request=ReviewsSerializer,
        responses={200: ReviewsSerializer},
    )
    def put(self, request, pk):
        if not request.user.is_authenticated:
            raise NotAuthenticated("Необходимо авторизоваться.")
        review = self.get_object(pk)
        self.check_can_edit_review(request, review)

        serializer = ReviewsSerializer(review, data=request.data, context={"request": request})
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


    def check_can_edit_review(self, request, review):
        if request.user.user_type != UserType.CLIENT:
            raise PermissionDenied("Изменять отзыв может только клиент")
        if review.client != request.user.client_profile:
            raise PermissionDenied("Изменять можно только свой отзыв")
        if review.is_moderated:
            raise PermissionDenied("Нельзя изменять модерированный отзыв")

@extend_schema(tags=["Reviews"])
class ReviewModerateApiView(ReviewActionBaseView):
    serializer_class = ReviewsSerializer
    permission_classes = (IsAdminUser,)


    @extend_schema(
        summary="Модерация отзыва",
        description="Модерирует отзыв по идентификатору",
        request=ReviewModerateSerializer,
        responses={200: ReviewsSerializer},
    )
    def post(self, request, pk):
        review = self.get_object(request, pk)
        serializer = ReviewModerateSerializer(data=request.data)
        if serializer.is_valid():
            review = ReviewsService.moderate_review(review, comment=serializer.validated_data.get("comment"))
            serializer = ReviewsSerializer(review)
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@extend_schema(tags=["Reviews"])
class ReviewDeleteApiView(ReviewActionBaseView):
    serializer_class = ReviewsSerializer
    permission_classes = (IsAdminUser,)

    @extend_schema(
        summary="Удалить отзыв",
        description="Удалить отзыв по идентификатору",
        request=ReviewModerateSerializer,
        responses={200: ReviewsSerializer},
    )
    def post(self, request, pk):
        review = self.get_object(request, pk)
        serializer = ReviewModerateSerializer(data=request.data)
        if serializer.is_valid():
            review = ReviewsService.delete_review(review, comment=serializer.validated_data.get("comment"))
            serializer = ReviewsSerializer(review)
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)




