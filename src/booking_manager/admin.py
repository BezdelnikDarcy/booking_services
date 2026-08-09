from django import forms
from django.contrib import admin, messages
from booking_manager.models import Services, Categories, Bookings, Reviews, EmployeeService, PromoCodes, PromoUsage, Notification, EmployeeDayOff, EmployeeSchedule, SalonSchedule
from booking_manager.services.booking_service import BookingService
from django.shortcuts import redirect
from django.urls import path, reverse
from django.http import Http404
from django.template.response import TemplateResponse
from django.core.exceptions import ValidationError

class BookingCancelAdminForm(forms.Form):
    reason = forms.CharField(
        label="Причина отмены",
        widget=forms.Textarea,
    )

class BookingRescheduleAdminForm(forms.Form):
    new_start_at = forms.DateTimeField(
        label="Новое время",
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local'}),
    )

class BookingAdminForm(forms.ModelForm):
    class Meta:
        model = Bookings
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["employee_service"].queryset = (
            EmployeeService.objects.filter(
                employee__is_verified=True
            )
        )

@admin.register(Services)
class ServiceAdmin(admin.ModelAdmin):
    fields = (
        ("name", "category", "status"),
        "description",
        "image",
    )
    list_display = (
        "name",
        "category",
        "status",
    )
    list_filter = (
        "category",
        "status",
    )
    search_fields = (
        "name",
        "description",
    )
    list_editable = ("status",)
    list_per_page = 20

    ordering = ("name",)

@admin.register(Bookings)
class BookingAdmin(admin.ModelAdmin):
    form = BookingAdminForm

    fieldsets = [
        (
            None,
            {
                "fields": ["employee_service", "client", "status", "start_at", "end_at","promo_code", "total_price", "discount_amount", "final_price", "client_notes"],
            },
        ),
        (
            "Дополнительная информация",
            {
                "classes": ["collapse"],
                "fields": ["cancellation_reason", "cancelled_at", "rescheduled_from", "reminder_sent", "reminder_sent_at"],
            },
        ),
    ]
    list_display = (
        "employee_service",
        "client",
        "status",
        "start_at",
        "final_price"
    )
    list_filter = ("start_at",
                   "status"
                   )
    search_fields = (
        "employee_service",
        "client",
    )
    list_editable = ("status",)
    list_per_page = 20
    readonly_fields = ("discount_amount", "final_price", "total_price", "end_at", "rescheduled_from" )
    ordering = ("start_at",)

    def save_model(self, request, obj, form, change):
        if not change and "_create_booking" in request.POST:
            try:
                booking = BookingService.create_booking(
                    client=obj.client,
                    employee_service=obj.employee_service,
                    start_at=obj.start_at,
                    client_notes=obj.client_notes,
                    promo_code=getattr(obj, "promo_code", None),
                )

                obj.pk = booking.pk

            except ValidationError:
                raise

            return

        super().save_model(request, obj, form, change)



    def cancel_view(self, request, object_id):
        booking = self.get_object(request, object_id)

        if not booking:
            raise Http404

        if request.method == "POST":
            form = BookingCancelAdminForm(request.POST)

            if form.is_valid():
                try:
                    BookingService.cancel_booking(
                        booking,
                        reason=form.cleaned_data["reason"],
                    )
                    messages.success(request, "Запись успешно отменена.")
                    return redirect(
                        "admin:booking_manager_bookings_change",
                        booking.pk,
                    )
                except ValidationError as e:
                    form.add_error(None, e)

        else:
            form = BookingCancelAdminForm()

        context = {
            **self.admin_site.each_context(request),
            "opts": self.model._meta,
            "original": booking,
            "form": form,
            "title": "Отмена записи",
        }

        return TemplateResponse(
            request,
            "admin/booking_manager/bookings/cancel.html",
            context,
        )

    def reschedule_view(self, request, object_id):
        booking = self.get_object(request, object_id)

        if not booking:
            raise Http404

        if request.method == "POST":
            form = BookingRescheduleAdminForm(request.POST)

            if form.is_valid():
                try:
                    BookingService.reschedule_booking(
                        booking,
                        new_start_at=form.cleaned_data["new_start_at"],
                    )
                    messages.success(request, "Запись успешно перенесена.")
                    return redirect(
                        "admin:booking_manager_bookings_change",
                        booking.pk,
                    )
                except ValidationError as e:
                    form.add_error(None, e)

        else:
            form = BookingRescheduleAdminForm()

        context = {
            **self.admin_site.each_context(request),
            "opts": self.model._meta,
            "original": booking,
            "form": form,
            "title": "Перенос записи",
        }

        return TemplateResponse(
            request,
            "admin/booking_manager/bookings/reschedule.html",
            context,
        )

    def get_urls(self):
        urls = super().get_urls()

        custom_urls = [
            path(
                "<path:object_id>/cancel/",
                self.admin_site.admin_view(self.cancel_view),
                name="booking_manager_bookings_cancel",
            ),
            path(
                "<path:object_id>/reschedule/",
                self.admin_site.admin_view(self.reschedule_view),
                name="booking_manager_bookings_reschedule",
            ),

        ]

        return custom_urls + urls


    def response_change(self, request, obj):
        if "_cancel" in request.POST:
            return redirect(
                reverse(
                    "admin:booking_manager_bookings_cancel",
                    args=[obj.pk],
                )
            )

        if "_reschedule" in request.POST:
            return redirect(
                reverse(
                    "admin:booking_manager_bookings_reschedule",
                    args=[obj.pk],
                )
            )

        if "_complete" in request.POST:
            try:
                BookingService.complete_booking(obj)
                messages.success(request, "Запись успешно завершена.")
            except ValidationError as e:
                messages.error(request, str(e))
            return redirect(
                reverse(
                    "admin:booking_manager_bookings_change",
                    args=[obj.pk],
                )
            )

        if "_no_show" in request.POST:
            try:
                BookingService.mark_no_show(obj)
                messages.success(request, "Неявка отмечена.")
            except ValidationError as e:
                messages.error(request, str(e))
            return redirect(
                reverse(
                    "admin:booking_manager_bookings_change",
                    args=[obj.pk],
                )
            )




        return super().response_change(request, obj)





class DayOffForm(forms.ModelForm):
    class Meta:
        model = EmployeeDayOff
        fields = '__all__'
        widgets = {
            'start_date': forms.TimeInput(attrs={'type': 'date',}),
            'end_date': forms.TimeInput(attrs={'type': 'date',}),
        }

@admin.register(EmployeeDayOff)
class DayOffAdmin(admin.ModelAdmin):
    form = DayOffForm
    list_display = ('id', 'employee', 'start_date', 'end_date', 'reason')
    list_filter = ('employee',)
    search_fields = ('employee__user__email',)
    ordering = ('employee', 'start_date', 'end_date')



admin.site.register(Categories)
admin.site.register(Reviews)
admin.site.register(EmployeeService)
admin.site.register(PromoCodes)
admin.site.register(PromoUsage)
admin.site.register(Notification)
admin.site.register(EmployeeSchedule)
admin.site.register(SalonSchedule)


# Register your models here.







