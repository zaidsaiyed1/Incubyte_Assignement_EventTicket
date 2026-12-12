from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime
from django.views.decorators.http import require_safe
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Booking, Category, Event
from .permissions import IsAdminRole
from .serializers import (
    BookingSerializer,
    CategorySerializer,
    EventSerializer,
    parse_positive_whole_int,
)


@require_safe
def home(request):
    """Return the starter welcome response for safe HTTP requests."""
    return HttpResponse('Hello, welcome to the Event Ticketing System!')


def _parse_decimal_param(raw_value, param_name):
    try:
        return Decimal(raw_value)
    except (InvalidOperation, TypeError):
        raise ValidationError({param_name: f'Invalid decimal value for {param_name}.'})


def _apply_date_filter(queryset, raw_value, param_name, op):
    if 'T' in raw_value or ' ' in raw_value:
        parsed_dt = parse_datetime(raw_value)
        if parsed_dt is None:
            raise ValidationError({param_name: f'Invalid datetime for {param_name}.'})
        if timezone.is_naive(parsed_dt):
            parsed_dt = timezone.make_aware(parsed_dt, timezone.get_current_timezone())
        return queryset.filter(**{f'event_startdate__{op}': parsed_dt})

    parsed_d = parse_date(raw_value)
    if parsed_d is None:
        raise ValidationError({param_name: f'Invalid date for {param_name}.'})
    return queryset.filter(**{f'event_startdate__date__{op}': parsed_d})


def _filter_upcoming_or_today(queryset):
    """Include upcoming events, ongoing events, and today's already-started events."""
    now = timezone.now()
    today = timezone.localdate()
    return queryset.filter(Q(event_enddate__gte=now) | Q(event_startdate__date=today))


class CategoryListCreateView(APIView):
    """List active categories or create a new category (Admin only)."""

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated(), IsAdminRole()]
        return [IsAuthenticated()]

    def get(self, request):
        categories = Category.objects.filter(is_deleted=False).order_by('category_name')
        return Response(
            CategorySerializer(categories, many=True).data,
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = CategorySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        category = serializer.save()
        return Response(
            CategorySerializer(category).data,
            status=status.HTTP_201_CREATED,
        )


class CategoryDetailView(APIView):
    """Update or soft-delete an active category (Admin only)."""

    permission_classes = [IsAuthenticated, IsAdminRole]

    def put(self, request, category_id):
        category = get_object_or_404(Category, pk=category_id, is_deleted=False)
        serializer = CategorySerializer(category, data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()
        return Response(CategorySerializer(updated).data, status=status.HTTP_200_OK)

    def delete(self, request, category_id):
        category = get_object_or_404(Category, pk=category_id, is_deleted=False)
        category.is_deleted = True
        category.save(update_fields=['is_deleted', 'updated_at'])
        return Response(
            {'detail': f'Category "{category.category_name}" deleted.'},
            status=status.HTTP_200_OK,
        )


class EventListCreateView(APIView):
    """List upcoming active events or create a new event (Admin only)."""

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated(), IsAdminRole()]
        return [IsAuthenticated()]

    def get(self, request):
        events = _filter_upcoming_or_today(
            Event.objects.select_related('category_id').filter(is_deleted=False)
        ).order_by('event_startdate')
        return Response(
            EventSerializer(events, many=True).data,
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = EventSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        event = serializer.save()
        return Response(
            EventSerializer(event).data,
            status=status.HTTP_201_CREATED,
        )


class EventDetailView(APIView):
    """Retrieve, update, or soft-delete an active event."""

    def get_permissions(self):
        if self.request.method in ('PUT', 'DELETE'):
            return [IsAuthenticated(), IsAdminRole()]
        return [IsAuthenticated()]

    def get(self, request, event_id):
        event = get_object_or_404(
            Event.objects.select_related('category_id'),
            pk=event_id,
            is_deleted=False,
        )
        return Response(EventSerializer(event).data, status=status.HTTP_200_OK)

    def put(self, request, event_id):
        event = get_object_or_404(
            Event.objects.select_related('category_id'),
            pk=event_id,
            is_deleted=False,
        )
        serializer = EventSerializer(event, data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()
        return Response(EventSerializer(updated).data, status=status.HTTP_200_OK)

    def delete(self, request, event_id):
        event = get_object_or_404(Event, pk=event_id, is_deleted=False)
        event.is_deleted = True
        event.save(update_fields=['is_deleted', 'updated_at'])
        return Response(
            {'detail': f'Event "{event.event_name}" deleted.'},
            status=status.HTTP_200_OK,
        )


class EventSearchView(APIView):
    """Search non-deleted events by name, venue, category, date range, or price range."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        params = request.query_params
        events = Event.objects.select_related('category_id').filter(is_deleted=False)

        name = params.get('name', '').strip()
        if name:
            events = events.filter(event_name__icontains=name)

        venue = params.get('venue', '').strip()
        if venue:
            events = events.filter(event_venue__icontains=venue)

        category = params.get('category', '').strip()
        if category:
            if category.isdigit():
                events = events.filter(category_id_id=int(category))
            else:
                events = events.filter(category_id__category_name__icontains=category)

        start_raw = (params.get('start_date') or params.get('date_from') or '').strip()
        end_raw = (params.get('end_date') or params.get('date_to') or '').strip()
        if start_raw:
            events = _apply_date_filter(events, start_raw, 'start_date', 'gte')
        elif params.get('include_past') != 'true':
            events = _filter_upcoming_or_today(events)

        if end_raw:
            events = _apply_date_filter(events, end_raw, 'end_date', 'lte')

        min_price_raw = params.get('min_price', '').strip()
        if min_price_raw:
            events = events.filter(
                event_ticket_price__gte=_parse_decimal_param(min_price_raw, 'min_price')
            )

        max_price_raw = params.get('max_price', '').strip()
        if max_price_raw:
            events = events.filter(
                event_ticket_price__lte=_parse_decimal_param(max_price_raw, 'max_price')
            )

        events = events.order_by('event_startdate')
        return Response(
            EventSerializer(events, many=True).data,
            status=status.HTTP_200_OK,
        )


class BookEventView(APIView):
    """Book tickets for an upcoming active event atomically."""

    permission_classes = [IsAuthenticated]

    def post(self, request, event_id):
        tickets = parse_positive_whole_int(request.data.get('tickets'), 'tickets')

        with transaction.atomic():
            event = get_object_or_404(
                Event.objects.select_for_update(),
                pk=event_id,
                is_deleted=False,
            )
            if event.event_startdate <= timezone.now():
                raise ValidationError(
                    {'detail': 'Cannot book tickets for a past or already started event.'}
                )
            if tickets > event.event_seats_available:
                raise ValidationError(
                    {
                        'tickets': (
                            f'Only {event.event_seats_available} seats available '
                            f'for "{event.event_name}".'
                        )
                    }
                )

            event.event_seats_available -= tickets
            event.save(update_fields=['event_seats_available', 'updated_at'])

            booking = Booking.objects.create(
                event_id=event,
                booking_seats=tickets,
                user=request.user,
                total_price=event.event_ticket_price * tickets,
                status='confirmed',
            )

        return Response(BookingSerializer(booking).data, status=status.HTTP_201_CREATED)


class AddEventSeatsView(APIView):
    """Add seats to an active event (Admin only)."""

    permission_classes = [IsAuthenticated, IsAdminRole]

    def post(self, request, event_id):
        seats = parse_positive_whole_int(request.data.get('seats'), 'seats')

        with transaction.atomic():
            event = get_object_or_404(
                Event.objects.select_for_update().select_related('category_id'),
                pk=event_id,
                is_deleted=False,
            )
            event.event_seats_available += seats
            event.save(update_fields=['event_seats_available', 'updated_at'])

        return Response(EventSerializer(event).data, status=status.HTTP_200_OK)


class MyBookingsView(APIView):
    """List bookings belonging to the authenticated user."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        bookings = (
            Booking.objects.select_related('event_id', 'event_id__category_id')
            .filter(user=request.user, is_deleted=False)
            .order_by('-created_at')
        )
        return Response(
            BookingSerializer(bookings, many=True).data,
            status=status.HTTP_200_OK,
        )


class CancelBookingView(APIView):
    """Cancel an authenticated user's confirmed booking before the event starts."""

    permission_classes = [IsAuthenticated]

    def post(self, request, booking_id):
        with transaction.atomic():
            booking = get_object_or_404(
                Booking.objects.select_for_update().select_related('event_id'),
                pk=booking_id,
                is_deleted=False,
            )
            if booking.user_id != request.user.id:
                return Response(
                    {'detail': 'You do not have permission to cancel this booking.'},
                    status=status.HTTP_403_FORBIDDEN,
                )
            if booking.status == 'cancelled':
                raise ValidationError({'detail': 'Booking is already cancelled.'})

            event = Event.objects.select_for_update().get(pk=booking.event_id_id)
            if event.event_startdate <= timezone.now():
                raise ValidationError(
                    {'detail': 'Cannot cancel a booking after the event has started.'}
                )

            booking.status = 'cancelled'
            booking.save(update_fields=['status', 'updated_at'])

            event.event_seats_available += booking.booking_seats
            event.save(update_fields=['event_seats_available', 'updated_at'])

        return Response(BookingSerializer(booking).data, status=status.HTTP_200_OK)
