from django.http import HttpResponse
from django.views.decorators.http import require_safe
from .models import *
from django.shortcuts import render,redirect


@require_safe
def home(request):
    """Return the starter welcome response for safe HTTP requests."""
    return HttpResponse('Hello, welcome to the Event Ticketing System!')


def categoryAddPage(request):
    if request.method == 'POST':
        if request.user.role != 'admin':
            return HttpResponse('You do not have permission to add categories.')
        
        category_name = request.POST.get('category_name')
        category = Category.objects.create(category_name=category_name)
        category.save()
        return HttpResponse(f'Category "{category_name}" has been added successfully.')

def categoryEditPage(request, category_id):
    if request.user.role != 'admin':
        return HttpResponse('You do not have permission to edit categories.')

    category = Category.objects.get(category_id=category_id)
    if request.method == 'POST':
        category.category_name = request.POST.get('category_name')
        category.save()
        return HttpResponse(f'Category "{category.category_name}" has been updated successfully.')
    else:
        context = {
            'category': category
        }
        return render(request, 'category_edit.html', context)

def categoryDeletePage(request, category_id):
    if request.user.role != 'admin':
        return HttpResponse('You do not have permission to delete categories.')

    category = Category.objects.get(category_id=category_id)
    category.delete()
    return HttpResponse(f'Category "{category.category_name}" has been deleted successfully.')


def eventsAddPage(request):
    if request.method == 'POST':
        if request.user.role != 'admin':
            return HttpResponse('You do not have permission to add events.')
        
        event_code = request.POST.get('event_code')
        event_name = request.POST.get('event_name')
        event_venue = request.POST.get('event_venue')
        category_id = request.POST.get('category_id')
        event_startdate = request.POST.get('event_startdate')
        event_date = request.POST.get('event_date')
        event_ticket_price = request.POST.get('event_ticket_price')
        event_seats_available = request.POST.get('event_seats_available')
        event = Event.objects.create(event_code=event_code, event_name=event_name, event_venue=event_venue, category_id=category_id, event_startdate=event_startdate, event_enddate=event_date, event_ticket_price=event_ticket_price, event_seats_available=event_seats_available)
        event.save()
        return HttpResponse(f'Event "{event_name}" has been added successfully.')


def eventsListPage(request):
    event = Event.objects.all().order_by('-created_at')
    context = {
        'event': event
    }
    return render(request, 'events_list.html', context)


def eventSearchPage(request):
    if request.method == 'POST':
        search_query = request.POST.get('search_query')
        events = Event.objects.filter(event_name__icontains=search_query)
        context = {
            'events': events,
            'search_query': search_query
        }
        return render(request, 'event_search.html', context)
    else:
        return render(request, 'event_search.html')

def eventEditPage(request, event_id):
    if request.user.role != 'admin':
        return HttpResponse('You do not have permission to edit events.')

    event = Event.objects.get(event_id=event_id)
    if request.method == 'POST':
        event.event_code = request.POST.get('event_code')
        event.event_name = request.POST.get('event_name')
        event.event_venue = request.POST.get('event_venue')
        event.category_id = request.POST.get('category_id')
        event.event_startdate = request.POST.get('event_startdate')
        event.event_enddate = request.POST.get('event_enddate')
        event.event_ticket_price = request.POST.get('event_ticket_price')
        event.event_seats_available = request.POST.get('event_seats_available')
        event.save()
        return HttpResponse(f'Event "{event.event_name}" has been updated successfully.')
    else:
        context = {
            'event': event
        }
        return render(request, 'event_edit.html', context)


def eventDeletePage(request, event_id):
    if request.user.role != 'admin':
        return HttpResponse('You do not have permission to delete events.')

    event = Event.objects.get(event_id=event_id)
    event.is_deleted = True
    event.save()
    return HttpResponse(f'Event "{event.event_name}" has been deleted successfully.')



def eventBookingPage(request, event_id):
    event = Event.objects.get(event_id=event_id)
    if request.method == 'POST':
        booking_seats = int(request.POST.get('booking_seats'))
        if booking_seats > event.event_seats_available:
            return HttpResponse('Not enough seats available for this event.')
        total_price = booking_seats * event.event_ticket_price
        booking = Booking.objects.create(event_id=event, booking_seats=booking_seats, user_id=request.user.id, total_price=total_price)
        booking.save()
        event.event_seats_available -= booking_seats
        event.save()
        return HttpResponse(f'Booking for "{event.event_name}" has been confirmed. Total price: {total_price}.')
    else:
        context = {
            'event': event
        }
        return render(request, 'event_booking.html', context)


def addEventSeats(request, event_id):
    if request.user.role != 'admin':
        return HttpResponse('You do not have permission to add seats to events.')

    event = Event.objects.get(event_id=event_id)
    if request.method == 'POST':
        additional_seats = int(request.POST.get('additional_seats'))
        event.event_seats_available += additional_seats
        event.save()
        return HttpResponse(f'Added {additional_seats} seats to event "{event.event_name}". Total available seats: {event.event_seats_available}.')
    else:
        context = {
            'event': event
        }
        return render(request, 'add_event_seats.html', context)

def viewBookings(request):
    bookings = Booking.objects.filter(user_id=request.user.id).order_by('-created_at')
    context = {
        'bookings': bookings
    }
    return render(request, 'view_bookings.html', context)

def cancelBooking(request, booking_id):
    booking = Booking.objects.get(booking_id=booking_id)
    if booking.user_id != request.user.id:
        return HttpResponse('You do not have permission to cancel this booking.')
    if booking.status == 'cancelled':
        return HttpResponse('This booking has already been cancelled.')
    booking.status = 'cancelled'
    booking.save()
    event = booking.event_id
    event.event_seats_available += booking.booking_seats
    event.save()
    return HttpResponse(f'Booking for "{event.event_name}" has been cancelled. Seats have been released back to the event.')