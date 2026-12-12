from django.conf import settings
from django.db import models


class Category(models.Model):
      category_id = models.BigAutoField(primary_key=True)
      category_name = models.CharField(max_length=100, null=False)
      is_deleted = models.BooleanField(default=False)
      created_at = models.DateTimeField(auto_now_add=True)
      updated_at = models.DateTimeField(auto_now=True)
      class Meta:
        db_table = 'category'

class Event(models.Model):
      event_id = models.BigAutoField(primary_key=True)
      event_code = models.CharField(max_length=50,unique=True, null=False)
      event_name = models.CharField(max_length=100, null=False)
      event_venue = models.CharField(max_length=100, null=False)
      category_id = models.ForeignKey(Category, on_delete=models.PROTECT)
      event_startdate = models.DateTimeField(null=False)
      event_enddate = models.DateTimeField(null=False)
      event_ticket_price = models.DecimalField(max_digits=10, decimal_places=2, null=False)
      event_seats_available = models.IntegerField(null=False)
      is_deleted = models.BooleanField(default=False)
      created_at = models.DateTimeField(auto_now_add=True)
      updated_at = models.DateTimeField(auto_now=True)
      class Meta:
        db_table = 'event'


class Booking(models.Model):
      booking_id = models.BigAutoField(primary_key=True)
      event_id = models.ForeignKey(Event, on_delete=models.PROTECT)
      booking_seats = models.IntegerField(null=False, default=0)
      user = models.ForeignKey(
          settings.AUTH_USER_MODEL,
          on_delete=models.PROTECT,
          related_name='bookings',
          db_column='user_id',
      )
      total_price = models.DecimalField(max_digits=10,decimal_places=2)
      status = models.CharField(max_length=20,default='confirmed')
      is_deleted = models.BooleanField(default=False)
      created_at = models.DateTimeField(auto_now_add=True)
      updated_at = models.DateTimeField(auto_now=True)
      class Meta:
        db_table = 'booking'